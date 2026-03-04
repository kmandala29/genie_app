import os
import time
import pandas as pd
import streamlit as st
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.dashboards import MessageStatus

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Genie Chat",
    page_icon="🧞",
    layout="wide",
)

SPACE_ID = os.getenv("GENIE_SPACE_ID", "01f117d03c381198b5fec36486ecb948")

# ── Databricks client (uses env/token automatically inside Databricks Apps) ────
@st.cache_resource
def get_client() -> WorkspaceClient:
    return WorkspaceClient()

# ── Session state ──────────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []          # [{role, content, sql, results_df}]
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None

# ── Header ─────────────────────────────────────────────────────────────────────
st.title("🧞 Genie Chat")
st.caption(f"Space ID: `{SPACE_ID}`")

if st.button("🗑️ New conversation", key="reset"):
    st.session_state.messages = []
    st.session_state.conversation_id = None
    st.rerun()

st.divider()

# ── Render chat history ────────────────────────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sql"):
            with st.expander("📄 Generated SQL"):
                st.code(msg["sql"], language="sql")
        if msg.get("results_df") is not None:
            st.dataframe(msg["results_df"], use_container_width=True)

# ── Chat input ─────────────────────────────────────────────────────────────────
user_input = st.chat_input("Ask a question about your data…")

if user_input:
    # Show user message immediately
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # Call Genie API
    with st.chat_message("assistant"):
        with st.spinner("Genie is thinking…"):
            try:
                w = get_client()

                if st.session_state.conversation_id is None:
                    # Start a brand-new conversation
                    response = w.genie.start_conversation_and_wait(
                        space_id=SPACE_ID,
                        content=user_input,
                    )
                    st.session_state.conversation_id = response.conversation_id
                else:
                    # Continue existing conversation
                    response = w.genie.create_message_and_wait(
                        space_id=SPACE_ID,
                        conversation_id=st.session_state.conversation_id,
                        content=user_input,
                    )

                # ── Parse attachments ──────────────────────────────────────────
                answer_text = ""
                sql_query   = None
                results_df  = None

                for attachment in (response.attachments or []):
                    # Natural language answer
                    if attachment.text and attachment.text.content:
                        answer_text += attachment.text.content + "\n\n"

                    # SQL query
                    if attachment.query and attachment.query.query:
                        sql_query = attachment.query.query

                    # Query results — fetch via attachment_id
                    if attachment.query and attachment.attachment_id:
                        try:
                            result = w.genie.get_message_query_result(
                                space_id=SPACE_ID,
                                conversation_id=response.conversation_id,
                                message_id=response.id,
                                attachment_id=attachment.attachment_id,
                            )
                            schema = result.statement_response.result.data_typed_array
                            cols   = [c.name for c in result.statement_response.manifest.schema.columns]
                            rows   = [[str(v.str if v.str else "") for v in row.values] for row in (schema or [])]
                            if rows:
                                results_df = pd.DataFrame(rows, columns=cols)
                        except Exception:
                            pass   # results unavailable — still show answer + SQL

                if not answer_text:
                    answer_text = "_Genie returned no text response._"

                # Display
                st.markdown(answer_text)
                if sql_query:
                    with st.expander("📄 Generated SQL"):
                        st.code(sql_query, language="sql")
                if results_df is not None:
                    st.dataframe(results_df, use_container_width=True)

                # Persist to history
                st.session_state.messages.append({
                    "role":       "assistant",
                    "content":    answer_text,
                    "sql":        sql_query,
                    "results_df": results_df,
                })

            except Exception as e:
                err = f"❌ Error calling Genie API: {e}"
                st.error(err)
                st.session_state.messages.append({"role": "assistant", "content": err})

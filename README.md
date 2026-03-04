# Genie Chat — Databricks App

A Streamlit chat app that connects to a Databricks AI/BI **Genie space** and lets
users ask natural language questions against their data.

## Features
- Multi-turn chat (follow-up questions maintain conversation context)
- Shows Genie's natural language answer
- Expands to reveal the generated SQL
- Renders query results as an interactive table
- "New conversation" button to reset

## Stack
- **Streamlit** — UI
- **Databricks SDK** (`w.genie`) — Genie Conversation API
- **Databricks Apps** — hosting

## Project Structure
```
genie_app/
├── app.py            # Streamlit app
├── app.yaml          # Databricks Apps config
├── requirements.txt
└── README.md
```

## Deployment to Databricks Apps

### 1. Push to Databricks Repos
Push this repo to GitHub, then add it as a Databricks Repo.

### 2. Create the App
In your Databricks workspace:
1. Go to **Compute → Apps → Create App**
2. Set source to this repo
3. Click **+ Add resource → Genie space**
4. Select your Genie space (`01f117d03c381198b5fec36486ecb948`)
5. Set permission to **Can use**
6. Deploy

The `GENIE_SPACE_ID` env var is injected automatically via `app.yaml`.

### 3. Permissions
The app's service principal must have:
- **Can use** on the Genie space
- **Can use** on the SQL warehouse attached to the space

## Running Locally (dev)

```bash
pip install -r requirements.txt

export DATABRICKS_HOST=https://adb-984752964297111.11.azuredatabricks.net
export DATABRICKS_TOKEN=<your-pat>
export GENIE_SPACE_ID=01f117d03c381198b5fec36486ecb948

streamlit run app.py
```

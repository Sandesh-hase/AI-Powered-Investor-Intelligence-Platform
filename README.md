# AI-Powered Investor Intelligence Platform

<img width="1906" height="945" alt="RAGproject" src="https://github.com/user-attachments/assets/5024af81-e07e-47ed-a4ab-a40c439522f2" />

This repository contains the Python backend for an AI-powered Investor Intelligence Platform, including document ingestion, semantic search, KPI extraction, Azure AI Search integration, OpenAI integration, and PostgreSQL-based KPI storage.

## Prerequisites

* Python 3.12+
* UV Package Manager
* An OpenAI API key with API billing enabled and access to chat and embedding models
* Azure AI Search and a PostgreSQL server reachable from the application

## Setup

### 1. Install UV

#### Windows

```bash
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

#### macOS/Linux

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Verify installation:

```bash
uv --version
```

---

### 2. Create Virtual Environment

```bash
uv venv
```

---

### 3. Activate Virtual Environment

#### Windows

```bash
.venv\Scripts\activate
```

#### macOS/Linux

```bash
source .venv/bin/activate
```

---

### 4. Install Dependencies

```bash
uv pip install -r requirements.txt
```

---

### 5. Configure Environment Variables

Create a `.env` file in the project root (do not commit it):

```dotenv
OPENAI_API_KEY=your-openai-api-key
# Optional; these are the defaults.
OPENAI_CHAT_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

AZURE_SEARCH_ENDPOINT=https://your-search-service.search.windows.net
AZURE_SEARCH_API_KEY=your-search-admin-key
AZURE_SEARCH_INDEX_NAME=investor-intelligence-openai

POSTGRES_HOST=your-postgres-host
POSTGRES_PORT=5432
POSTGRES_DATABASE=investor_intelligence
POSTGRES_USER=your-postgres-user
POSTGRES_PASSWORD=your-postgres-password
```

The application reads environment variables, not the example in
`config/settings.yaml`.

The PostgreSQL connection requires SSL. On startup, the application connects to
the `postgres` database, creates the target database if necessary, and creates
its table; the user needs the corresponding permissions. The Azure AI Search
key must allow index creation and document uploads.

The search index uses 1,536-dimensional embeddings. If changing the embedding
model, use one that produces 1,536 dimensions. When switching from an existing
Azure OpenAI embedding model, use a new index name and re-upload the reports;
do not mix embeddings from different models in the same index.

---

### 6. Run the Application

```bash
python app.py
```

Open `http://localhost:8000` and upload a report. Use a filename such as
`2024_Apple.pdf` so the application can identify the company and year.
The health endpoint is `http://localhost:8000/health`.

To run the standalone semantic chunker example, from the project root run
`python -m ingestion.semantic_chunker`. This sends the sample report to OpenAI
for embeddings and may incur API charges.

For AKS deployment, configure the GitHub Actions secret `OPENAI_API_KEY` in
addition to the Azure Search and PostgreSQL secrets used by the workflow.

---

## Project Features

* Annual Report Upload & Processing
* KPI Extraction using OpenAI
* Azure AI Search Integration
* Semantic Search & Retrieval
* RAG-based Chatbot
* PostgreSQL KPI Storage
* Investor Insights Dashboard
* Production-Grade Modular Architecture

---

## Technology Stack

### Backend

* FastAPI
* Python 3.12

### AI Services

* OpenAI API
* Azure AI Search

### Database

* Azure PostgreSQL

### Deployment

* Docker
* Azure Container Registry (ACR)
* Azure Kubernetes Service (AKS)

### Package Management

* UV

---

## Notes

* Ensure Azure AI Search and PostgreSQL are configured before running the application.
* Verify that PostgreSQL firewall rules allow access from the application.
* Store secrets in environment variables and never commit `.env` files to source control.
* For production deployments, use Azure Key Vault or Kubernetes Secrets for secret management.

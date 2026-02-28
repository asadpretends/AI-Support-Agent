# AI Support Agent

A customer support chatbot that combines **Retrieval-Augmented Generation (RAG)** and **AI function calling** to answer both policy questions and live order lookups — all through a streaming chat UI.

## Architecture

| Layer | Technology |
|---|---|
| Backend | FastAPI (Python) |
| LLM | Google Gemini 2.5 Flash |
| Orchestration | LangChain |
| Embeddings | HuggingFace `all-MiniLM-L6-v2` (local, no API key) |
| Vector Store | FAISS (in-memory) |
| Database | SQLite |
| Frontend | Vanilla HTML/JS/CSS (Server-Sent Events) |

### How it works

1. **On startup**, the server reads `data/faq.txt`, chunks it, generates local embeddings, and loads them into a FAISS index in memory. It also seeds the SQLite database with sample orders.
2. **On each message**, Gemini decides which tool to use:
   - Policy questions → `search_faq` (searches the FAISS vector store)
   - Order questions → `get_order_status` (runs a SQL query against `orders.db`)
3. The response is **streamed token-by-token** back to the browser using Server-Sent Events.
4. **Conversation memory** is maintained per browser session, so the AI can resolve follow-up questions like *"When will it arrive?"*

---

## Setup

### Prerequisites
- Python 3.11+
- A [Google AI Studio](https://aistudio.google.com/) API key (free)
- Docker (optional, for containerized run)

### 1. Clone and configure

```bash
git clone <your-repo-url>
cd ai-support-agent
```

Copy the example env file and add your key:
```bash
cp .env.example .env
```

Edit `.env`:
```
GOOGLE_API_KEY=your_key_here
```

### 2. Run with Docker (recommended)

```bash
docker-compose up --build
```

Open [http://localhost:8000](http://localhost:8000).

### 3. Run locally (Python)

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open [http://localhost:8000](http://localhost:8000).

---

## Test Prompts

| What to test | Example prompt |
|---|---|
| Policy / RAG | `What is your return policy?` |
| Order lookup | `What is the status of order 123?` |
| Memory | *(follow-up)* `When will it arrive?` |
| Unknown order | `Check order 000` |

### Sample orders in the database
| Order ID | Status |
|---|---|
| 123 | Shipped |
| 456 | Processing |
| 789 | Delivered |
| 999 | Cancelled |

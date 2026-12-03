APP_NAME="RAG Chunking Lab API"
PORT=8000
DB_URL=postgresql://rag:rag@127.0.0.1:5434/rag_chunking
DATASETS_DIR=../datasets
CORS_ORIGINS=["http://localhost:3100","http://127.0.0.1:3100"]
LOG_LEVEL=INFO
# LLM for proposition/contextual chunking: credentials come from ANTHROPIC_API_KEY
# or an `ant auth login` profile, never from this file.
LLM_MODEL=claude-opus-5-5

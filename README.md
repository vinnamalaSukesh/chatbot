# School Chatbot API

A RAG-based chatbot API built with FastAPI, LangChain, and Groq LLM for school website.

## Features

- RAG (Retrieval Augmented Generation) using FAISS vector store
- FastAPI REST API endpoints
- Groq LLM integration (Llama 3.3 70B)
- PDF document processing
- CORS enabled for web integration

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create `.env` file:
```bash
cp .env.example .env
```

3. Add your Groq API key to `.env`:
```
GROQ_API_KEY=your_actual_key_here
```

4. Make sure you have the FAISS index created (run notebook/data.ipynb first if not done)

## Running the Server

```bash
python main.py
```

Or with uvicorn directly:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at: `http://localhost:8000`

## API Endpoints

### 1. Health Check
```bash
GET /
GET /health
```

### 2. Chat Endpoint
```bash
POST /chat
```

**Request Body:**
```json
{
  "question": "What is the admission process?",
  "temperature": 0
}
```

**Response:**
```json
{
  "answer": "According to the school documents...",
  "timestamp": "2026-05-04T10:30:00"
}
```

## Testing the API

Using curl:
```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the school timings?"}'
```

Using Python:
```python
import requests

response = requests.post(
    "http://localhost:8000/chat",
    json={"question": "What are the school timings?"}
)
print(response.json())
```

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Project Structure

```
chatbot/
├── main.py                 # FastAPI application
├── notebook/
│   ├── data.ipynb         # Jupyter notebook for data processing
│   └── faiss_index/       # Vector store
├── files/                 # PDF documents directory
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (not in git)
└── README.md             # This file
```

## Next Steps

- [ ] Add MongoDB for chat history
- [ ] Implement user authentication
- [ ] Add rate limiting
- [ ] Deploy to production
- [ ] Add monitoring and logging
- [ ] Implement agentic RAG features

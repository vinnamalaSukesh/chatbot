from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from dotenv import load_dotenv
from contextlib import asynccontextmanager
import os
from typing import Optional
from datetime import datetime

# Load environment variables
load_dotenv()

# Global variables for vector store and chain
db = None
qa_chain = None


# Helper function to format documents
def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler for startup and shutdown"""
    global db, qa_chain
    
    # Startup
    print("Loading FAISS index...")
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    db = FAISS.load_local("notebook/faiss_index", embeddings, allow_dangerous_deserialization=True)
    
    print("Initializing Groq LLM...")
    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0,
        groq_api_key=os.getenv("GROQ_API_KEY")
    )
    
    # Create prompt template
    prompt_template = """You are a helpful school assistant. Use the following context to answer the question accurately.
If the answer is not in the context, say "I don't have that information in the school documents." Don't make up answers.

Context:
{context}

Question: {question}

Answer:"""

    prompt = PromptTemplate(
        template=prompt_template,
        input_variables=["context", "question"]
    )
    
    # Set up retriever
    retriever = db.as_retriever(search_kwargs={"k": 3})
    
    # Create the chain
    qa_chain = (
        {
            "context": retriever | format_docs,
            "question": RunnablePassthrough()
        }
        | prompt
        | llm
        | StrOutputParser()
    )
    
    print("Chatbot initialized successfully!")
    
    yield
    
    # Shutdown
    print("Shutting down chatbot...")


# Initialize FastAPI app with lifespan
app = FastAPI(title="School Chatbot API", version="1.0.0", lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
class ChatRequest(BaseModel):
    question: str
    temperature: Optional[float] = 0
    
class ChatResponse(BaseModel):
    answer: str
    timestamp: str


@app.get("/")
async def root():
    """Health check endpoint"""
    return {"status": "ok", "message": "School Chatbot API is running"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint to receive user questions and return answers
    """
    if qa_chain is None:
        raise HTTPException(status_code=503, detail="Chatbot not initialized")
    
    try:
        # Get answer from the RAG chain
        answer = qa_chain.invoke(request.question)
        
        return ChatResponse(
            answer=answer,
            timestamp=datetime.utcnow().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing question: {str(e)}")


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "vector_store_loaded": db is not None,
        "qa_chain_ready": qa_chain is not None
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

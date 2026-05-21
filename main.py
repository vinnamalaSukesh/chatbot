from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables.history import RunnableWithMessageHistory
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import SystemMessage
from dotenv import load_dotenv
from contextlib import asynccontextmanager
from langchain_openai import ChatOpenAI
import os
from langchain_community.tools.tavily_search import TavilySearchResults
from langgraph.checkpoint.memory import MemorySaver
from tools import search_vector_db, query_relational_db, search_web
import tools as tools_module
load_dotenv()
from apis import router

tavily_search = None

# Helper function to format documents
def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

tools = [search_vector_db, query_relational_db, search_web]

from langchain_core.chat_history import InMemoryChatMessageHistory

# 1. Create a global store to hold history objects by session_id
chat_histories = {}

def get_session_history(session_id: str):
    if session_id not in chat_histories:
        chat_histories[session_id] = InMemoryChatMessageHistory()
    return chat_histories[session_id]

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler for startup and shutdown"""
    global tavily_search
    tavily_search = TavilySearchResults(max_results=3, tavily_api_key=os.getenv("TAVILY_API_KEY"))
    tools_module.tavily_search = tavily_search
    
    print("Loading FAISS index...")
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    db = FAISS.load_local("notebook/faiss_index", embeddings, allow_dangerous_deserialization=True)
    tools_module.db = db
    
    print("Initializing OpenRouter Baidu free model...")
    API_KEY = os.getenv("OPENROUTER_API_KEY")
    llm = ChatOpenAI(
        model="baidu/cobuddy:free",
        temperature=0,
        api_key=API_KEY,
        base_url="https://openrouter.ai/api/v1"
    )
    
    # Create prompt template for simple RAG
    prompt_template = """You are a helpful restaurant assistant. Use the following context to answer the question accurately.
    If the answer is not in the context, say "I don't have that information in the restaurant documents." Don't make up answers.

    Context:
    {context}

    Question: {question}

    Answer:"""

    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a helpful restaurant assistant. Use the following context to answer the question accurately.\nIf the answer is not in the context, say 'I don't have that information in the restaurant documents.' Don't make up answers.\n\nContext:\n{context}"),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{question}")
    ])
    
    retriever = db.as_retriever(search_kwargs={"k": 5})
    
    # ---- Simple RAG Chain ----
    base_rag_chain = (
        {
            "context": lambda x: retriever | format_docs,
            "question": lambda x: x["question"]
        }
        | prompt
        | llm
        | StrOutputParser()
    )
    qa_chain = RunnableWithMessageHistory(
        base_rag_chain,
        get_session_history,
        input_messages_key="question",
        history_messages_key="chat_history" 
    )
    
    # ---- Multi-Tool Agent ----
    sys_msg = SystemMessage(content=(
        "You are an expert restaurant assistant. Use the provided tools to answer the user's queries. "
        "Use 'query_relational_db' for structured data (users, menu, orders). "
        "Use 'search_vector_db' for policies and unstructured info. "
        "Use 'search_web' for current events or external knowledge."
    ))
    memory = MemorySaver()
    
    tool_agent = create_react_agent(llm, tools, prompt=sys_msg, checkpointer=memory)

    app.state.db = db
    app.state.qa_chain = qa_chain
    app.state.tool_agent = tool_agent
    print("Multi-Tool Agent compiled with explicit tool binding!")
    
    print("Chatbot initialized successfully!")
    yield
    print("Shutting down chatbot...")

app = FastAPI(title="School Chatbot API", version="1.0.0", lifespan=lifespan)
app.include_router(router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
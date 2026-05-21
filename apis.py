from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Request
from typing import Optional
from datetime import datetime
from langchain_core.messages import HumanMessage
router = APIRouter()

class ChatRequest(BaseModel):
    question: str
    thread_id: str = "test"
    temperature: Optional[float] = 0
    
class ChatResponse(BaseModel):
    answer: str
    timestamp: str

class ToolAgentResponse(BaseModel):
    answer: str
    timestamp: str

@router.get("/")
async def root():
    """Health check endpoint"""
    return {"status": "ok", "message": "School Chatbot API is running"}


@router.post("/simple-rag", response_model=ChatResponse)
async def chat(request: ChatRequest, req: Request):
    """Simple RAG endpoint targeting the Vector DB context exclusively."""
    qa_chain = getattr(req.app.state, "qa_chain", None)
    if qa_chain is None:
        raise HTTPException(status_code=503, detail="Chatbot not initialized")
    
    try:
        answer = qa_chain.invoke(
            request.question,
            config={"configurable": {"session_id": request.thread_id}}
        )
        return ChatResponse(
            answer=answer,
            timestamp=datetime.utcnow().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing question: {str(e)}")


@router.post('/agentic-rag', response_model=ToolAgentResponse)
async def tool_agent_endpoint(request: ChatRequest, req: Request):
    """Multi-tool Agentic RAG endpoint routing via a ReAct structural loop."""
    tool_agent = getattr(req.app.state, "tool_agent", None)
    if tool_agent is None:
        raise HTTPException(status_code=503, detail="Tool agent not initialized")

    last_error = None
    question = request.question

    try:
        config = {"configurable": {"thread_id": request.thread_id}}
        result = tool_agent.invoke({"messages": [HumanMessage(content=question)]}, config=config)
        raw_content = result["messages"][-1].content
        
        if isinstance(raw_content, list):
            text_blocks = []
            for block in raw_content:
                if isinstance(block, dict) and block.get("type") == "text":
                    text_blocks.append(block.get("text", ""))
                elif isinstance(block, str):
                    text_blocks.append(block)
            answer = "".join(text_blocks)
        else:
            answer = str(raw_content)
        return ToolAgentResponse(
            answer=answer,
            timestamp=datetime.utcnow().isoformat(),
        )
    except Exception as e:
        last_error = e
        print(f"[Agent] failed: {str(e)}")
        question += " "
            
    raise HTTPException(status_code=500, detail=f"Error processing question: {str(last_error)}")


@router.get("/health")
async def health(req: Request):
    """System health validation summary."""
    db = getattr(req.app.state, "db", None)
    qa_chain = getattr(req.app.state, "qa_chain", None)
    tool_agent = getattr(req.app.state, "tool_agent", None)
    return {
        "status": "healthy",
        "vector_store_loaded": db is not None,
        "qa_chain_ready": qa_chain is not None,
        "tool_agent_ready": tool_agent is not None,
    }

from pydantic import BaseModel, Field
import sqlite3
from langchain_core.tools import tool
import os

db = None
tavily_search = None

class VectorSearchInput(BaseModel):
    query: str = Field(description="The search query to look up in the vector database.")

@tool(args_schema=VectorSearchInput)
def search_vector_db(query: str) -> str:
    """Search the restaurant documents vector database for unstructured information, policies, and FAQs."""
    global db
    if db is None:
        return "Vector database is not initialized."
    docs = db.similarity_search(query, k=3)
    return "\n\n".join([f"Source: {doc.page_content}" for doc in docs])

class SQLQueryInput(BaseModel):
    sql_query: str = Field(description="A valid raw SQLite query to execute.")

@tool(args_schema=SQLQueryInput)
def query_relational_db(sql_query: str) -> str:
    """Execute a raw SQL query on the restaurant SQLite database to get structured data about users, menu items, and orders.
    Tables available: 
    - users (id, name, email, phone)
    - menu (id, item_name, description, price, category)
    - orders (id, user_id, menu_id, quantity, status, order_date)
    """
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "restaurant.db")
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(sql_query)
        results = cursor.fetchall()
        conn.close()
        return str(results)
    except Exception as e:
        return f"Error executing query: {e}"

class WebSearchInput(BaseModel):
    query: str = Field(description="The exact search keywords to look up on the web for real-time or external facts.")

@tool(args_schema=WebSearchInput)
def search_web(query: str) -> str:
    """Search the web for current information, external knowledge, or things not in the local databases."""
    global tavily_search
    if tavily_search is None:
        return "Web search tool is not initialized."
        
    try:
        raw_results = tavily_search.invoke({"query": query})
        
        formatted_results = []
        for i, result in enumerate(raw_results):
            title = result.get("title", "No Title")
            url = result.get("url", "")
            content = result.get("content", "")
            formatted_results.append(f"Result {i+1}:\nTitle: {title}\nContent: {content}\nLink: {url}")
            
        return "\n\n".join(formatted_results)
        
    except Exception as e:
        return f"Web search tool encountered an error: {str(e)}"

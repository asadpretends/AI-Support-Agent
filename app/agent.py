from langchain_core.tools import tool
from langchain.tools.retriever import create_retriever_tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate
import sqlite3
import os

DB_PATH = "orders.db"

@tool
def get_order_status(order_id: str) -> str:
    """Query the database to get the status of an order given its order ID."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM orders WHERE order_id = ?", (order_id,))
        result = cursor.fetchone()
        conn.close()
        if result:
            return f"The status for order {order_id} is '{result[0]}'."
        else:
            return f"Sorry, I couldn't find an order with the ID {order_id}."
    except Exception as e:
        return f"Database error: {str(e)}"

def get_agent_executor(vectorstore):
    retriever = vectorstore.as_retriever(search_kwargs={"k": 2})
    faq_tool = create_retriever_tool(
        retriever,
        "search_faq",
        "Search this tool to answer customer questions about returns, shipping, warranties, or policies."
    )

    tools = [get_order_status, faq_tool]

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.0-flash",
        google_api_key=os.getenv("GOOGLE_API_KEY"),
        temperature=0.1,
    )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a helpful customer support agent for an e-commerce store. "
            "Use the search_faq tool to answer policy questions. "
            "Use the get_order_status tool if the customer asks about an order. "
            "Always answer concisely and friendly."
        ),
        ("placeholder", "{chat_history}"),
        ("human", "{input}"),
        ("placeholder", "{agent_scratchpad}"),
    ])

    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools, verbose=True)
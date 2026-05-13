from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_community.tools import DuckDuckGoSearchResults
from langchain_core.tools import tool
from dotenv import load_dotenv
import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()

#Create LLM
llm = ChatOpenAI(model="gpt-4.1-mini")

client = MultiServerMCPClient(
    {
        "arith": {
            "transport": "stdio",
            "command": "D:/Langgraph_chatbot/myenv/Scripts/python.exe",
            "args": ["C:/Users/maithili/OneDrive/Desktop/math_server_mcp/main.py"],
        },
        "weather": {
            "url": "https://cuddly-white-firefly.fastmcp.app/mcp",
            "transport": "streamable_http",
            "headers": {
                "Authorization": "Bearer 0cfa96a2d6ef7b3d9fc92f1659e408dfb8da5201e0f0e96fd45f27ce3611d88a"
            }
        }
    }
)

#State
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    
    
async def build_graph():
    
    tools = await client.get_tools()
    
    print(tools)
    
    llm_with_tools = llm.bind_tools(tools)
    
#Nodes
    async def chat_node(state: ChatState):
        messages = state['messages']
        response = await llm_with_tools.ainvoke(messages)
        return {"messages": [response]}
    
    tool_node = ToolNode(tools)
    
    graph = StateGraph(ChatState)
    
    graph.add_node("chat_node", chat_node)
    graph.add_node("tools", tool_node)

    graph.add_edge(START, "chat_node")

    graph.add_conditional_edges("chat_node", tools_condition)
    graph.add_edge('tools', 'chat_node')
    
    chatbot = graph.compile()
    
    return chatbot

async def main():
    chatbot = await build_graph()
    result = await chatbot.ainvoke(
        {
            "messages": [
                HumanMessage(
                    content="Add an expense - Rs. 5000 - for an udemy course on 10th Nov"
                )
            ]
        }
    )
    
    print(result['messages'][-1].content)
    
if __name__ == '__main__':
    asyncio.run(main())
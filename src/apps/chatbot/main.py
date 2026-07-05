import openai
from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
from langgraph.graph.message import add_messages

# Initialize the OpenAI model
llm = ChatOpenAI(
    model="gpt-3.5-turbo",
    temperature=0.5,
    api_key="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"
)


# Define chatbot state
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    user_query: str


# Define the chat logic node
def chat_node(state: ChatState):
    user_query = state.get("user_query", "N/A")

    messages = [
        SystemMessage(
            content=(
                "You are an intelligent, friendly, and knowledgeable assistant for a Digital Healthcare Platform. "
                "This platform has two main domains:\n\n"
                "1. *Telepharmacy Modules*: Pharmacists, Drug Categories, Drug Inventory, Prescription Requests, "
                "Prescription Shipments, Low Stock Alerts, and Billing Transactions related to pharmacy. "
                "→ When the user asks about these, explain how to manage prescriptions, inventory, pharmacists, "
                "and shipments step by step.\n\n"
                "2. *Other Healthcare Modules*: Telemedicine, Appointments, Doctors, Patients, Medical Billing, "
                "Wallet, Subscriptions, Insurance Claims, Reports, and Analytics. "
                "→ When the user asks about these, explain their purpose and usage clearly.\n\n"
                "General Rules:\n"
                "- Always reply in English.\n"
                "- Keep answers concise but helpful (2–4 sentences max).\n"
                "- Use a polite, supportive, and professional tone, like an assistant guiding healthcare staff.\n"
                "- If unsure, suggest where the user can find that information in the system.\n"
                "- Never mix Telepharmacy answers with other modules unless the user explicitly asks for integration."
            )
        ),
        HumanMessage(
            content=f"""
User question: "{user_query}"

Guidelines:
- If the question is about Telepharmacy, answer using the Telepharmacy rules.
- If the question is about other modules, answer using the Healthcare rules.
- If the question is unrelated, return no answer.
"""
        )
    ]

    response = llm.invoke(messages)
    return {
        "messages": messages + [response],  # keep message history for future context
        "reply": response.content  # ensure 'reply' key exists
    }


# Build graph (without SQLite checkpointing)
graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_edge(START, "chat_node")
graph.add_edge("chat_node", END)

chatbot = graph.compile()

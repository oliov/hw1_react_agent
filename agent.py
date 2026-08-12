from typing import Annotated, Sequence, TypedDict
from langchain_core.messages import BaseMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
import tools
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from dotenv import load_dotenv
import os
from safety import StopController
from logger import TrajectoryLogger

load_dotenv()


gemini_key = os.getenv('AI_KEY')
     

# ── State ────────────────────────────────────────────────────────
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    step_count: int
    total_tokens: int


trajectory_logger = TrajectoryLogger()
stop_controller = StopController(timeout=120, max_repeats=10) # 10 для тестів
#model = ChatGoogleGenerativeAI(model="gemma-4-31b-it", temperature=0.1, api_key=gemini_key)
model = ChatOllama(base_url=os.getenv('OLLAMA'), model="granite4.1:3b", temperature=0) # other params...

tool_list = [tools.get_hash_cti, tools.get_hash_ip, tools.get_ip_cti]

def call_model(state: AgentState) -> dict:
    

    model_with_tools = model.bind_tools(tool_list)
    response = model_with_tools.invoke(state["messages"])
    usage = getattr(response, "usage_metadata", None) or {}
    

    trajectory_logger.log_step(step_num=state.get("step_count", 0), node='agent', input_data=state['messages'][-1].content, output_data=response.content, tool_calls=response.tool_calls)
    trajectory_logger.save('trajectory.json')
    return {
        "messages": [response],
        "step_count": state.get("step_count", 0) + 1,
        "total_tokens": state.get("total_tokens", 0) + usage.get("total_tokens", 0),
    }


def router(state: AgentState) -> str:

    last_message = state["messages"][-1]
    tool_calls = []
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        tool_calls = [f"{c['name']}:{c['args']}" for c in last_message.tool_calls]

    stop, reason = stop_controller.should_stop(
        step=state.get("step_count", 0), tokens_used=state.get("total_tokens", 0), last_tool_call=tool_calls
    )
    if stop:
        print(f"[STOPPED_BY_CONTROLLER] {reason}")
        return "end"
    

    return "tools" if tool_calls else "end"


TOOLS = tool_list
TOOLS_BY_NAME = {t.name: t for t in TOOLS}

def safe_tool_node(state: AgentState) -> dict:
    """Виконання інструментів так, щоб граф не падав НІКОЛИ:
    Observation повертається і на невідомий інструмент, і на виняток усередині."""
    results = []

    for call in state["messages"][-1].tool_calls:
        
        name = call["name"]
        print(f"[TOOL_CALLING_NAME] [{name}]")

        if name not in TOOLS_BY_NAME:
            content = f"Помилка: інструмент '{name}' не існує. Доступні: {list(TOOLS_BY_NAME)}"
        else:
            try:
                content = str(TOOLS_BY_NAME[name].invoke(call["args"]))
            except Exception as error:  
                content = f"Помилка виконання {name}: {type(error).__name__}: {error}"
        
        print(f"[TOOL_CALL_RESULT] {content}")
        results.append(ToolMessage(content=content, tool_call_id=call["id"]))

    trajectory_logger.log_step(step_num=state.get("step_count", 0), node='tool', input_data=state['messages'][-1].content, output_data=content, tool_calls=state['messages'][-1].tool_calls)
    trajectory_logger.save('trajectory.json')

    return {"messages": results}


def create_agent():
  graph = StateGraph(AgentState)
  graph.add_node('agent', call_model)
  graph.add_node('tools', safe_tool_node)
  graph.set_entry_point("agent") # BEGIN agent
  graph.add_conditional_edges("agent", router, {"tools": "tools", "end": END}) # agent -> tools || agent -> end
  graph.add_edge('tools', 'agent') # tools -> agent
  app = graph.compile()
  return app

def get_structured_result(result):
    model_output = model.with_structured_output(tools.ResultOutput.model_json_schema())
    return model_output.invoke(result)
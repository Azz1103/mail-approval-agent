from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class MiniState(TypedDict, total=False):
    case_id: str
    status: str


def prepare(state: MiniState) -> dict:
    if not state.get("case_id"):
        return {"status": "needs_info"}
    return {"status": "ready"}


builder = StateGraph(MiniState)
builder.add_node("prepare", prepare)
builder.add_edge(START, "prepare")
builder.add_edge("prepare", END)
graph = builder.compile()

print("没有编号：", graph.invoke({"case_id": ""}))
print("已有编号：", graph.invoke({"case_id": "HP-1042"}))

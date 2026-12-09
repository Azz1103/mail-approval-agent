from typing import Callable, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from .models import IncomingMail, MailFields, Review
from .processing import build_draft, extract_with_retry, make_lookup_tool
from .storage import Storage


class TaskState(TypedDict, total=False):
    task_id: str
    mail: dict
    fields: dict
    draft: str
    status: str
    attempts: int
    decision: str


def build_workflow(storage: Storage, checkpointer, extractor: Callable[[IncomingMail], MailFields]):
    lookup_tool = make_lookup_tool(storage)

    def prepare(state: TaskState) -> dict:
        mail = IncomingMail.model_validate(state["mail"])
        fields, attempts = extract_with_retry(mail, extractor)
        if fields is None:
            return {"status": "failed", "attempts": attempts}
        if not fields.case_id or not fields.missing_items:
            return {"status": "needs_info", "fields": fields.model_dump(), "attempts": attempts}
        materials = lookup_tool.invoke({"case_id": fields.case_id})
        return {
            "fields": fields.model_dump(),
            "draft": build_draft(fields, materials),
            "status": "waiting_review",
            "attempts": attempts,
        }

    def after_prepare(state: TaskState) -> str:
        return state["status"]

    def review(state: TaskState) -> dict:
        answer = interrupt({"task_id": state["task_id"], "draft": state["draft"]})
        result = Review.model_validate(answer)
        return {"decision": result.decision, "draft": result.edited_draft or state["draft"]}

    def after_review(state: TaskState) -> str:
        return state["decision"]

    def send(state: TaskState) -> dict:
        storage.record_send(state["task_id"], state["mail"]["message_id"], state["draft"])
        return {"status": "sent"}

    def reject(state: TaskState) -> dict:
        return {"status": "rejected"}

    graph = StateGraph(TaskState)
    graph.add_node("prepare", prepare)
    graph.add_node("review", review)
    graph.add_node("send", send)
    graph.add_node("reject", reject)
    graph.add_edge(START, "prepare")
    graph.add_conditional_edges("prepare", after_prepare, {
        "waiting_review": "review", "needs_info": END, "failed": END,
    })
    graph.add_conditional_edges("review", after_review, {"approve": "send", "reject": "reject"})
    graph.add_edge("send", END)
    graph.add_edge("reject", END)
    return graph.compile(checkpointer=checkpointer)

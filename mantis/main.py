import hashlib
from pathlib import Path
from threading import RLock

from fastapi import FastAPI, HTTPException
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from .models import IncomingMail, Review
from .processing import select_extractor
from .storage import Storage
from .workflow import build_workflow


def create_app(data_dir: Path = Path("data")) -> FastAPI:
    data_dir.mkdir(parents=True, exist_ok=True)
    storage = Storage(data_dir / "business.sqlite3")
    checkpoint_path = data_dir / "checkpoints.sqlite3"
    extractor = select_extractor()
    lock = RLock()
    app = FastAPI(title="Mantis Lab 补件 Agent")

    def config_for(task_id: str) -> dict:
        return {"configurable": {"thread_id": task_id}}

    def payload(snapshot) -> dict:
        if not snapshot.values:
            raise HTTPException(status_code=404, detail="任务不存在")
        values = snapshot.values
        return {
            "task_id": values["task_id"],
            "status": values.get("status", "processing"),
            "fields": values.get("fields"),
            "draft": values.get("draft"),
            "attempts": values.get("attempts", 0),
            "send_count": storage.count_sends(values["task_id"]),
        }

    @app.post("/tasks")
    def submit(mail: IncomingMail) -> dict:
        task_id = hashlib.sha256(mail.message_id.encode("utf-8")).hexdigest()[:24]
        config = config_for(task_id)
        with lock, SqliteSaver.from_conn_string(str(checkpoint_path)) as saver:
            graph = build_workflow(storage, saver, extractor)
            snapshot = graph.get_state(config)
            if not snapshot.values:
                graph.invoke({"task_id": task_id, "mail": mail.model_dump()}, config)
            return payload(graph.get_state(config))

    @app.get("/tasks/{task_id}")
    def get_task(task_id: str) -> dict:
        with lock, SqliteSaver.from_conn_string(str(checkpoint_path)) as saver:
            graph = build_workflow(storage, saver, extractor)
            return payload(graph.get_state(config_for(task_id)))

    @app.post("/tasks/{task_id}/review")
    def submit_review(task_id: str, review: Review) -> dict:
        config = config_for(task_id)
        with lock, SqliteSaver.from_conn_string(str(checkpoint_path)) as saver:
            graph = build_workflow(storage, saver, extractor)
            snapshot = graph.get_state(config)
            current = payload(snapshot)
            if current["status"] != "waiting_review":
                return current
            if any(task.interrupts for task in snapshot.tasks):
                graph.invoke(Command(resume=review.model_dump()), config)
            elif snapshot.next:
                graph.invoke(None, config)
            return payload(graph.get_state(config))

    return app

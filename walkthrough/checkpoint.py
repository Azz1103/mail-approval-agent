from pathlib import Path
import sys

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from mantis.models import IncomingMail
from mantis.processing import extract_fields
from mantis.storage import Storage
from mantis.workflow import build_workflow


if len(sys.argv) != 3 or sys.argv[1] not in ("start", "resume"):
    raise SystemExit("用法：python -m walkthrough.checkpoint start 或 resume，再跟一个任务编号")

action, task_id = sys.argv[1], sys.argv[2]
directory = Path("data/checkpoint-lab")
directory.mkdir(parents=True, exist_ok=True)
storage = Storage(directory / "business.sqlite3")
config = {"configurable": {"thread_id": task_id}}

with SqliteSaver.from_conn_string(str(directory / "checkpoints.sqlite3")) as saver:
    graph = build_workflow(storage, saver, extract_fields)
    snapshot = graph.get_state(config)
    if action == "start" and not snapshot.values:
        raw_text = Path("fixtures/email.json").read_text(encoding="utf-8")
        mail = IncomingMail.model_validate_json(raw_text)
        graph.invoke({"task_id": task_id, "mail": mail.model_dump()}, config)
    if action == "resume" and not snapshot.values:
        raise SystemExit("找不到任务。先运行 start，并沿用同一个任务编号。")
    if action == "resume" and any(task.interrupts for task in snapshot.tasks):
        graph.invoke(Command(resume={"decision": "approve"}), config)
    state = graph.get_state(config).values
    print("任务：", task_id, "状态：", state["status"], "发送记录：", storage.count_sends(task_id))

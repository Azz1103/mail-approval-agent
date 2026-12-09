from pathlib import Path
from tempfile import TemporaryDirectory

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from mantis.models import IncomingMail
from mantis.processing import extract_fields
from mantis.storage import Storage
from mantis.workflow import build_workflow


raw_text = Path("fixtures/email.json").read_text(encoding="utf-8")
mail = IncomingMail.model_validate_json(raw_text)
thread = {"configurable": {"thread_id": "local-demo"}}

with TemporaryDirectory() as directory:
    storage = Storage(Path(directory) / "business.sqlite3")
    graph = build_workflow(storage, InMemorySaver(), extract_fields)

    graph.invoke({"task_id": "local-demo", "mail": mail.model_dump()}, thread)
    waiting = graph.get_state(thread)
    print("审批前：", waiting.values["status"], storage.count_sends("local-demo"))

    graph.invoke(Command(resume={"decision": "approve"}), thread)
    finished = graph.get_state(thread)
    print("审批后：", finished.values["status"], storage.count_sends("local-demo"))

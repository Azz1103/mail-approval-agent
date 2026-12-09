from pathlib import Path
from tempfile import TemporaryDirectory

from mantis.processing import make_lookup_tool
from mantis.storage import Storage


with TemporaryDirectory() as directory:
    storage = Storage(Path(directory) / "business.sqlite3")
    lookup = make_lookup_tool(storage)

    print("直接查询：", storage.find_materials("HP-1042"))
    print("工具名：", lookup.name)
    print("工具查询：", lookup.invoke({"case_id": "HP-1042"}))
    print("未知编号：", lookup.invoke({"case_id": "HP-9999"}))

# Mantis Lab 补件邮件 Agent

这是 Mantis Lab 从空目录搭建的课程练习版。默认使用固定格式的样例邮件、SQLite 与模拟发信。工作流使用 LangGraph，接口使用 FastAPI。参考项目是 [Nesta AgentMantis](https://github.com/nestauk/email-agent-framework)。

## 启动

在解压后的根目录打开 PowerShell。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn mantis.main:create_app --factory --host 127.0.0.1 --port 8000
```

如果激活脚本受限，把后续命令开头的 `python` 换成 `.\.venv\Scripts\python.exe`。

访问 `http://127.0.0.1:8000/docs`，用 `fixtures/email.json` 提交 `POST /tasks`。复制响应中的 `task_id`，先用 `GET /tasks/{task_id}` 查询，再用 `POST /tasks/{task_id}/review` 提交 `{"decision":"approve"}` 或 `{"decision":"reject"}`。拒绝任务的 `send_count` 是 0，批准后应是 1。每开始一次新演示，修改样例的 `message_id`。

## 文件怎么分工

- `mantis/models.py` 定义输入模型、提取结果和审批结果。
- `mantis/processing.py` 提取字段、重试超时、创建查询工具并生成草稿。
- `mantis/storage.py` 存放已有材料和模拟发送记录，按任务编号防重。
- `mantis/workflow.py` 定义 LangGraph 流转、暂停及继续。
- `mantis/main.py` 构建 FastAPI 接口和持久化检查点。
- `basics.py` 是最早的 Python 小练习。`walkthrough/` 里的脚本按课程各自运行，从项目根目录用 `python -m walkthrough.模块名` 启动。
- `tests/test_tasks.py` 包含六条自动化业务用例。

用户提供兼容模型凭据时可以给 `MANTIS_MODEL` 填模型名，`OPENAI_API_KEY` 填于当前终端会话。兼容服务可能需要 `OPENAI_BASE_URL`，以供应商配置为准。项目默认围绕单进程、本地练习和模拟发信设计。生产部署需要另外考虑用户隔离、并发和外部发信结果对账。

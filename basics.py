mail = {"message_id": "demo-001", "subject": "HP-1042 补件请求"}
items = ["设备型号", "安装日期"]


def describe(subject: str, values: list[str]) -> str:
    return f"{subject}，共 {len(values)} 项"


print(describe(mail["subject"], items))

from pathlib import Path

from mantis.models import IncomingMail


path = Path("fixtures/email.json")
raw_text = path.read_text(encoding="utf-8")
mail = IncomingMail.model_validate_json(raw_text)

print("邮件编号：", mail.message_id)
print("邮件标题：", mail.subject)
print("转回字典：", mail.model_dump())

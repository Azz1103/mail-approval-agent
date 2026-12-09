from pathlib import Path

from mantis.models import IncomingMail
from mantis.processing import extract_fields


raw_text = Path("fixtures/email.json").read_text(encoding="utf-8")
mail = IncomingMail.model_validate_json(raw_text)
fields = extract_fields(mail)

print("申请编号：", fields.case_id)
print("缺失材料：", fields.missing_items)

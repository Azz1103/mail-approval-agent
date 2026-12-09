from pathlib import Path

from mantis.models import IncomingMail, MailFields
from mantis.processing import extract_fields, extract_with_retry


def always_timeout(mail: IncomingMail) -> MailFields:
    raise TimeoutError(f"课堂模拟：{mail.message_id} 的提取一直超时")


raw_text = Path("fixtures/email.json").read_text(encoding="utf-8")
mail = IncomingMail.model_validate_json(raw_text)
first_failure = mail.model_copy(update={"fail_once": True})

fields, attempts = extract_with_retry(first_failure, extract_fields)
print("中途恢复：", fields.case_id if fields else None, attempts)

fields, attempts = extract_with_retry(mail, always_timeout)
print("耗尽次数：", fields, attempts)

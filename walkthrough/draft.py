from mantis.models import MailFields
from mantis.processing import build_draft


request = MailFields(
    case_id="HP-1042",
    missing_items=["设备型号", "安装日期"],
)
available = ["设备型号"]

print(build_draft(request, available))

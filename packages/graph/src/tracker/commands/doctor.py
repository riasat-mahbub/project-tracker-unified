from tracker._utils import find_tracker_root
from tracker.services.doctor import Doctor


def cmd_doctor(args) -> None:
    root = find_tracker_root()
    report = Doctor(root).run()
    print(f"Rebuilt graph.json for {report['total_entries']} entries.")
    for w in report.get("warnings", []):
        print(f"  WARN   {w.get('path', '?')}  {w['field']}: {w['issue']}")
    for e in report.get("errors", []):
        print(f"  ERROR  {e.get('path', '?')}  {e['field']}: {e['issue']}")
    if report.get("unfixable"):
        for u in report["unfixable"]:
            print(f"  UNFIXABLE {u}")

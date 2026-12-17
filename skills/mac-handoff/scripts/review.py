"""Categorical local signals only. No transcript or project file access."""
import json, sys, re
from collections import Counter
from datetime import date, timedelta
from state import HOME, atomic, digest, lock, record

CODES={"save","offer","claim","cancel","stale","ownership","missing-proof","version-drift",
       "duplicate","wrong-terminal","mac-unreachable","resumed","blocked","false-prompt"}

def compact(e):
    if (e.get("hook_event_name")!="PostCompact" or e.get("trigger")!="auto"
            or e.get("agent_id") or e.get("agent_transcript_path") or not e.get("session_id")):
        return {}
    p=HOME/"counts"/digest(e["session_id"].encode())
    with lock(p.with_suffix(".lock")):
        count=int(p.read_text() if p.exists() else 0)+1
        atomic(p,str(count).encode())
    if count%3==0:
        skill = "windows-handoff" if sys.platform == "win32" else "mac-handoff"
        return {"systemMessage":f"本会话已观察到 {count} 次自动压缩。用 $context-check 核对目标和现有证据。同一问题留在本会话，需要保存时用 ${skill}。"}
    return {}

def report():
    done=set((HOME/"reviewed").read_text().splitlines()) if (HOME/"reviewed").exists() else set()
    items={}
    for i in range(28):
        for f in (HOME/"events"/str(date.today()-timedelta(days=i))).glob("*.txt"):
            if not re.fullmatch("[a-f0-9]{32}",f.stem) or f.is_symlink():
                continue
            val=f.read_text(encoding="utf8")
            if val in CODES:
                items[f.stem]=val
    fresh={k:v for k,v in items.items() if k not in done}
    return dict(window28=dict(Counter(items.values())),new=dict(Counter(fresh.values())),
                batch=digest(json.dumps(sorted(items.items())).encode())),items

def main(args):
    if args==["hook"]:
        try:
            print(json.dumps(compact(json.load(sys.stdin))))
        except Exception:
            print("{}")
        return
    if len(args)==2 and args[0]=="event" and args[1] in CODES:
        record(args[1])
        return
    r,items=report()
    if args==["pending"]:
        sys.exit(0 if r["new"] else 1)
    if args==["report"]:
        print(json.dumps(r))
    elif args==["ack",r["batch"]]:
        atomic(HOME/"reviewed","\n".join(sorted(items)).encode())
    else:
        sys.exit("use report, pending, ack <current batch>, event <code>, or hook")

if __name__=="__main__":
    main(sys.argv[1:])

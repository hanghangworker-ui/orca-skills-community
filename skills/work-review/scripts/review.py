"""Merge explicit delivery snapshots without reading project folders."""
import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys

ZONE = timezone(timedelta(hours=8))
STATES = {
    "blocked": "阻塞", "unknown": "待补证", "reported": "自报完成",
    "generated": "已生成", "tested": "同版已测", "sent": "已派出",
    "running": "进行中", "paused": "已暂停", "confirmed": "本人已确认",
}


def moment(value):
    if not isinstance(value, str):
        raise ValueError("时间须为带时区的 ISO 日期时间")
    result = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    if result.utcoffset() is None:
        raise ValueError("时间缺少时区")
    return result


def clean(value):
    if not isinstance(value, str):
        raise ValueError("文字字段须为字符串")
    return " ".join(value.split())


def display(value):
    value = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\\[\]\x60*_!|~])", r"\\\1", value)


def snapshot(row):
    if not isinstance(row, dict):
        raise ValueError("每条回执须为对象")
    data = {k: clean(row.get(k, "")) for k in
            ("project", "goal", "version", "state", "evidence", "look", "next", "decision")}
    if not data["project"] or not data["goal"] or data["state"] not in STATES:
        raise ValueError("缺少项目、目标或有效状态")
    rev, priority = row.get("rev"), row.get("priority", 2)
    if type(rev) is not int or rev < 0 or type(priority) is not int or priority not in (1, 2, 3):
        raise ValueError("rev 应为非负整数，priority 取 1 至 3")
    data.update(at=moment(row.get("at")), rev=rev, priority=priority)
    data["version"] = data["version"] or (f"v{rev}" if rev else "版本待核")
    if not rev or (not data["evidence"] and data["state"] in ("confirmed", "tested", "generated")):
        if data["state"] not in ("blocked", "paused"):
            data["state"] = "unknown"
    return data


def current(rows):
    at = max(r["at"] for r in rows)
    fresh = [r for r in rows if r["at"] == at]
    item = dict(fresh[0])
    for k in ("evidence", "look", "next", "decision"):
        item[k] = " / ".join(sorted({r[k] for r in fresh if r[k]}))
    item["priority"] = min(r["priority"] for r in fresh)
    versions = sorted({r["version"] for r in rows})
    if len(versions) != 1 or len({r["state"] for r in fresh}) != 1:
        item.update(state="unknown", version=" / ".join(versions), decision="",
                    next="同一版的标识或状态有冲突，先核对版本链和原回执")
    if item["state"] in ("paused", "confirmed"):
        item["decision"] = ""
    return item


def review(data, now, hours=48):
    if not isinstance(data, dict) or not isinstance(data.get("rows"), list):
        raise ValueError("须提供 rows 数组")
    if now.utcoffset() is None or type(hours) is not int or not 1 <= hours <= 24 * 366:
        raise ValueError("请核对时区和回看小时数")
    start = now - timedelta(hours=hours)
    by_goal = defaultdict(lambda: defaultdict(list))
    gaps = data.get("unavailable", [])
    if not isinstance(gaps, list):
        raise ValueError("unavailable 须为数组")
    gaps = {clean(x) for x in gaps if clean(x)}
    for row in data["rows"]:
        r = snapshot(row)
        goal = (r["project"], r["goal"])
        if r["at"] > now:
            gaps.add(" / ".join(goal) + " 的未来时间记录未纳入")
            continue
        by_goal[goal][r["rev"]].append(r)
    tasks = []
    for goal, revisions in by_goal.items():
        chain = [current(revisions[i]) for i in sorted(revisions, reverse=True)]
        latest = chain[0]
        if not any(r["at"] >= start or r["state"] == "blocked" for r in chain):
            continue
        latest["previous"] = next((r for r in chain[1:] if r["state"] == "confirmed"), None)
        latest["blocks"] = [r for r in chain[1:] if r["state"] == "blocked"]
        if 0 in revisions and len(chain) > 1:
            latest.update(state="unknown", decision="", next="存在未归版回执，先核对适用版本")
        tasks.append(latest)
    tasks.sort(key=lambda r: (not bool(r["decision"]), r["priority"],
                              r["state"] != "blocked", r["at"], r["project"], r["goal"]))
    return dict(start=start, now=now, tasks=tasks, gaps=sorted(gaps))


def render(report):
    tasks = report["tasks"]
    choices = [r for r in tasks if r["decision"]]
    lines = ["# 收工验收", "",
             f'{report["start"]:%Y-%m-%d %H:%M} 至 {report["now"]:%Y-%m-%d %H:%M %z}'
             f"  ·  {len(tasks)} 项  ·  含更早未解阻塞", "", "## 需要本人决定", ""]
    if not choices:
        lines.append("所给材料中没有已明确需要本人决定的事项。")
    for r in choices[:3]:
        lines.append("- [ ] **" + display(r["project"] + " / " + r["goal"]) + "**  " +
                     display(r["version"] + " · " + r["decision"]))
        lines.append("  - " + display("看 " + (r["look"] or "待补检查点") + " · " +
                                     (r["evidence"] or "证据待补") + " · " + (r["next"] or "下一步待定")))
    if len(choices) > 3:
        lines.append(f"\n另有 {len(choices)-3} 项见明细。")
    if report["gaps"]:
        lines.extend(["", "未覆盖  ·  " + "、".join(map(display, report["gaps"]))])
    lines.extend(["", "## 按目标核对", ""])
    if not tasks:
        lines.append("没有符合时间范围的已知交付或阻塞，无法据此推断其他项目的状态。")
    for i, r in enumerate(tasks):
        title = f'{r["project"]} / {r["goal"]} · {r["version"]} · {STATES[r["state"]]}'
        lines.extend(["### " + display(title), "",
                      "- " + display("依据  " + (r["evidence"] or "待补证据")),
                      "- " + display("检查  " + (r["look"] or "待补检查点"))])
        if r["previous"]:
            old = r["previous"]
            lines.append("- " + display(f'上次本人确认  {old["version"]} · {old["evidence"]}'))
        for b in r["blocks"]:
            lines.append("- " + display(f'遗留阻塞  {b["version"]} · {b["evidence"] or "待补证据"} · {b["next"]}'))
        if i >= 3 and r["decision"]:
            lines.append("- " + display("待决定  " + r["decision"]))
        lines.extend(["- " + display("下一步  " + (r["next"] or "待定")), ""])
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="UTF-8 JSON file, or - for standard input")
    parser.add_argument("--as-of", type=moment, default=datetime.now(ZONE))
    parser.add_argument("--hours", type=int, default=48)
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        sys.stdout.write(render(review(json.loads(raw), args.as_of, args.hours)))
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))

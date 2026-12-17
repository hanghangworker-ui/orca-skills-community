"""Screen an explicit per-event manifest. Emit identifiers only, never material."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys


def tag(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", value):
        raise ValueError("使用简短的匿名 ASCII 编号")
    return value


def classify(manifest):
    if not isinstance(manifest, dict) or not isinstance(manifest.get("items"), list):
        raise ValueError("请提供 event、channel 和 items")
    event, channel = tag(manifest.get("event")), tag(manifest.get("channel"))
    grouped = defaultdict(list)
    for item in manifest["items"]:
        if not isinstance(item, dict):
            raise ValueError("每个素材条目必须为对象")
        grouped[tag(item.get("id"))].append(item)
    approved, withheld = [], {}
    for key, copies in grouped.items():
        reasons = set()
        if len({(x.get("kind"), x.get("slot")) for x in copies
                if isinstance(x.get("kind"), str) and isinstance(x.get("slot"), str)}) > 1:
            reasons.add("归属冲突")
        for x in copies:
            if x.get("event") != event:
                reasons.add("非本场或场次不明")
            if x.get("channel") != channel or x.get("rights") != "approved":
                reasons.add("渠道或授权待核")
            kind = x.get("kind")
            if kind not in ("fact", "quote", "photo", "video", "work"):
                reasons.add("内部或类型待核")
            if x.get("verified") is not True or not isinstance(x.get("source"), str) or not x["source"].strip():
                reasons.add("缺少核对依据")
            if not isinstance(x.get("slot"), str) or not x["slot"].strip():
                reasons.add("位置待定")
            if kind in ("photo", "video", "work"):
                if x.get("selected") is not True:
                    reasons.add("尚未选定")
                if x.get("faces") not in ("none", "cleared"):
                    reasons.add("出镜范围待核")
        if reasons:
            withheld[key] = sorted(reasons)
        else:
            approved.append(key)
    return {"shortlist": approved, "internal_only": withheld}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="UTF-8 JSON file or -")
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        print(json.dumps(classify(json.loads(raw)), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))

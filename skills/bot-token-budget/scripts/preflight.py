#!/usr/bin/env python3
"""Offline preview for one routing event. Reads metadata only, never delivers."""
import json
import sys

CHOICES = {
    "platform": ("ds-bot", "hermes"),
    "kind": ("idle", "local", "ask", "task", "notice", "result"),
    "to": ("direct", "member", "admin", "room", "all"),
    "state": ("new", "duplicate", "repeated", "pending", "unknown",
              "timeout", "cycle", "stalled"),
}
LIMITS = (("hop", "max_hops", 4), ("round", "max_rounds", 3),
          ("message", "max_messages", 10))
COUNTERS = {name for key, cap, _ in LIMITS for name in (key, cap)}


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def preview(event):
    if not isinstance(event, dict):
        raise ValueError
    for key, value in event.items():
        if key in CHOICES:
            if value not in CHOICES[key]:
                raise ValueError
        elif key in ("zero_wake", "quiet_verified"):
            if type(value) is not bool:
                raise ValueError
        elif key not in COUNTERS or type(value) is not int or value < (0 if key == "hop" else 1):
            raise ValueError

    kind, state = event.get("kind"), event.get("state")
    if state in ("pending", "unknown", "timeout"):
        return "HOLD CHECK_RECEIPT"
    if state in ("cycle", "stalled"):
        return "HOLD " + state.upper()
    if state in ("duplicate", "repeated") or kind in ("idle", "local"):
        return ""
    if state != "new" or not kind:
        raise ValueError

    platform, target = event.get("platform"), event.get("to")
    if not platform or not target:
        raise ValueError
    if target == "all" or (target == "room" and kind != "notice"):
        return "HOLD TARGET_ONE"
    group = target != "direct"
    if not group and event.keys() & {"round", "max_rounds", "message", "max_messages"}:
        raise ValueError

    for key, cap, default in LIMITS:
        if key != "hop" and not group:
            continue
        if key == "hop" and platform == "ds-bot" and key not in event and cap not in event:
            continue
        # Only Hermes has supplied defaults. Local policy can tighten them.
        limit = event.get(cap)
        if platform == "hermes":
            limit = min(default, limit) if limit is not None else default
        if limit is None or key not in event:
            return "HOLD MISSING_" + key.upper()
        if event[key] > limit:
            return "HOLD " + key.upper() + "_LIMIT"
        if key == "message" and event[key] == limit and kind in ("ask", "task"):
            return "HOLD NO_REPLY_SLOT"

    if kind == "notice" and target in ("member", "admin"):
        return "HOLD AVOID_MENTION"
    if event.get("zero_wake"):
        if kind in ("task", "ask"):
            return "HOLD ACTION_NEEDS_WORKER"
        if not event.get("quiet_verified"):
            return "HOLD VERIFY_NO_WAKE"
    if kind == "notice":
        if platform == "hermes":
            return "DRAFT NO_REPLY"
        return "DRAFT ROOM_NOTICE" if group else "DRAFT NOTE_BOT"
    return {"result": "DRAFT RETURN_RESULT", "ask": "DRAFT ASK_ONE",
            "task": "DRAFT TASK_ONE"}[kind]


def main():
    try:
        data = sys.stdin.buffer.read(16385)
        if len(data) > 16384:
            raise ValueError
        raw = data.decode("utf-8-sig").strip()
        if not raw:
            return 0
        result = preview(json.loads(raw, object_pairs_hook=unique_fields))
    except (ValueError, RecursionError):
        print("E_INPUT", file=sys.stderr)
        return 2
    if result:
        print(result)
    return 3 if result.startswith("HOLD ") else 0


if __name__ == "__main__":
    sys.exit(main())

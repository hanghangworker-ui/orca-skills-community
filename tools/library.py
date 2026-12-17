"""Inspect a local community catalog and copy one selected folder. No network calls."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml", ".py", ".ps1", ".sh", ".html"}


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def linked(p):
    if p.is_symlink():
        return True
    return p.exists() and bool(getattr(p.lstat(), "st_file_attributes", 0) & 1024)


def inventory(base):
    ensure(not linked(base) and base.is_dir(), "无可用目录 " + base.name)
    for p in sorted(base.iterdir()):
        ensure(not linked(p), "拒绝链接或重解析点 " + p.name)
        if p.name == "__pycache__" and p.is_dir():
            continue
        ensure(not p.name.startswith(".") and not p.name.endswith((" ", ".")), "请检查隐藏文件或路径 " + p.name)
        if p.is_dir():
            yield from inventory(p)
        else:
            ensure(stat.S_ISREG(p.stat().st_mode), "仅支持普通文件")
            ensure(p.suffix.lower() in ALLOWED or p.name == "LICENSE", "请检查文件类型 " + p.name)
            ensure(p.stat().st_size <= 1024 * 1024, "文件过大 " + p.name)
            yield p


def describe(folder):
    entry = folder / "SKILL.md"
    ensure(not linked(folder) and not linked(entry) and entry.is_file(), "缺少技能入口 " + folder.name)
    text = entry.read_text(encoding="utf8")
    header, marker, body = text.partition("\n---\n")
    ensure(header.startswith("---\n") and marker and body.strip(), "缺少元数据或正文 " + folder.name)
    fields = {}
    for field in ("name", "description"):
        rows = re.findall("^" + field + r":[ \t]*(.+)$", header, re.M)
        ensure(len(rows) == 1, "名称或说明应各占一行 " + folder.name)
        value = rows[0].strip()
        fields[field] = json.loads(value) if value.startswith('"') else value
    name, desc = fields["name"], fields["description"]
    ensure(name == folder.name and SLUG.fullmatch(name) and len(name) <= 64, "名称与目录不匹配 " + folder.name)
    ensure(isinstance(desc, str) and 1 <= len(desc.strip()) <= 1024, "说明长度异常 " + folder.name)
    return name, desc


def entries():
    base = ROOT / "skills"
    ensure(not linked(base), "拒绝链接目录")
    for folder in sorted(base.iterdir()):
        ensure(not linked(folder) and folder.is_dir(), "skills 下只放技能目录")
        yield describe(folder)


def validate():
    names = {name for name, _ in entries()}
    catalog = (ROOT / "CATALOG.md").read_text(encoding="utf8")
    links = re.findall(r"\]\(skills/([\w-]+)/SKILL\.md\)", catalog)
    ensure(names and set(links) == names and len(links) == len(names),
           "目录缺失、重复或多余 " + ", ".join(sorted(names ^ set(links))))
    files = list(inventory(ROOT / "skills"))
    for f in files:
        t = f.read_text(encoding="utf8")
        if f.suffix == ".json":
            json.loads(t)
        if f.suffix == ".py":
            ast.parse(t, filename=str(f))
    for f in [*files, *ROOT.glob("*.md"), *(ROOT / "examples").glob("*.md")]:
        if f.name == "PROJECT_STATE.md" or f.suffix != ".md":
            continue
        text = f.read_text(encoding="utf8")
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if target.startswith(("https://", "http://", "#")):
                continue
            path = (f.parent / target.split("#")[0]).resolve()
            ensure(ROOT in path.parents and path.is_file(), "检查本地链接 " + str(f.relative_to(ROOT)) + " " + target)
    print(f"核对通过，{len(names)} 个技能，{len(files)} 个技能文件。未运行技能脚本。")


def copy_one(name, dest, apply=False):
    ensure(SLUG.fullmatch(name) and len(name) <= 64, "技能名无效")
    folder = ROOT / "skills" / name
    ensure(not linked(folder.parent), "拒绝链接目录")
    describe(folder)
    directory = Path(dest).expanduser().absolute()
    for p in [directory, *directory.parents]:
        ensure(not linked(p), "目标路径包含链接")
    target = directory.resolve() / name
    ensure(ROOT not in target.parents, "请选择仓库以外的试用目录")
    ensure(not target.exists() and not linked(target), "已有同名项，保留原文件")
    planned = [(f.relative_to(folder), f.read_bytes()) for f in inventory(folder)]
    ensure(sum(len(data) for _, data in planned) <= 8 * 1024 * 1024, "目录超出试用复制上限")
    print(f"{name} · {len(planned)} 个文件 → {target}")
    if not apply:
        print("仅预览。确认内容后加 --apply 创建新目录。")
        return
    target.mkdir(parents=True, exist_ok=False)
    for rel, data in planned:
        out = target / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("xb") as f:
            f.write(data)
        ensure(hashlib.sha256(out.read_bytes()).digest() == hashlib.sha256(data).digest(), "复制核验失败 " + str(rel))
    print("已复制并回读核对。未运行技能。")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    sub.add_parser("check")
    sub.add_parser("list").add_argument("filter", nargs="?", default="")
    cmd = sub.add_parser("copy")
    cmd.add_argument("name")
    cmd.add_argument("--to", type=Path, required=True)
    cmd.add_argument("--apply", action="store_true")
    args = cli.parse_args()
    if args.action == "check":
        validate()
    elif args.action == "list":
        for name, desc in entries():
            if args.filter.casefold() in (name + " " + desc).casefold():
                print(f"{name}  {desc}")
    else:
        copy_one(args.name, args.to, args.apply)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, SyntaxError) as exc:
        sys.exit(str(exc))

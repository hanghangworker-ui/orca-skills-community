"""Cooperative handoff of one task section. Python 3.9+, local filesystem."""
import argparse, hashlib, json, os, re, subprocess, sys, tempfile, uuid
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone

HOME = Path(os.getenv("CODEX_HOME") or Path.home()/".codex")/"state"/"handoff"
FIELDS = dict(goal="目标", scope="范围与限制", decisions="决定及来源", failed="已否决路线与原因",
              progress="实际进度", proof="版本与验证证据", jobs="后台任务及归属", next="下一步", accept="验收")
def digest(b):
    return hashlib.sha256(b).hexdigest()

@contextmanager
def lock(file):
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("a+b") as f:
        if os.name == "nt":
            import msvcrt
            if f.tell()==0:
                f.write(b"0")
                f.flush()
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        yield  # OS releases on close

def atomic(path, data, expected=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    try:
        if expected is not None and read(path)!=expected:
            raise ValueError("changed during edit")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)

def read(path):
    return path.read_bytes() if path.exists() else b""

def record(kind):
    try:
        day=datetime.now().date().isoformat()
        atomic(HOME/"events"/day/(uuid.uuid4().hex+".txt"),kind.encode("ascii"))
    except OSError:
        print("Local metric unavailable",file=sys.stderr)

def baseline(root):
    def git(*args):
        r=subprocess.run(["git","-C",str(root),*args], capture_output=True, timeout=10)
        return r.stdout.decode("utf8",errors="replace").strip() if not r.returncode else None
    try:
        head=git("rev-parse","HEAD")
        if head:
            dirty=git("--no-optional-locks","status","--porcelain","--untracked-files=normal")
            return dict(head=head,branch=git("branch","--show-current"),dirty=None if dirty is None else bool(dirty))
    except (OSError,subprocess.TimeoutExpired):
        pass
    return None

def token(s):
    if not re.fullmatch(r"[\w.:@+-]{1,128}",s or "") or "--" in s:
        raise ValueError("use a simple task or actor ID")
    return s

def run(a):
    root=Path(a.root).resolve(strict=True)
    path=root/"PROJECT_STATE.md"
    if not root.is_dir() or path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("unsafe project or state path")
    key=token(a.task)
    if a.action=="show":
        return change(a,path,key)
    if root in (Path.home().resolve(),Path(root.anchor)):
        raise ValueError("specify project folder")
    with lock(HOME/"locks"/digest(os.path.normcase(str(path)).encode())):
        return change(a,path,key)

def evidence(root, names):
    out={}
    for name in names:
        if not isinstance(name,str) or Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("choose relative evidence files within this project")
        f=(root/name).resolve(strict=True)
        if not f.is_relative_to(root) or not f.is_file() or f.name.lower()=="project_state.md":
            raise ValueError("choose a project file other than the state")
        h=hashlib.sha256()
        with f.open("rb") as src:
            for buf in iter(lambda:src.read(1048576),b""):
                h.update(buf)
        out[f.relative_to(root).as_posix()]=h.hexdigest()
    return out

def change(a,path,key):
    raw=read(path)
    text=raw.decode("utf8")
    start,end=f"<!-- WH {key} -->",f"<!-- /WH {key} -->"
    if text.count(start)!=text.count(end) or text.count(start)>1:
        raise ValueError("broken or duplicate task markers")
    before,found,tail=text.partition(start)
    block,closed,after=tail.partition(end)
    if found and (not closed or "<!-- WH " in block or "<!-- /WH " in block):
        raise ValueError("invalid section")
    rev=digest(raw)
    old=json.loads(block.strip().splitlines()[0].removeprefix("<!-- ").removesuffix(" -->")) if found else {}
    if found and (not isinstance(old,dict) or not old.get("owner")
                  or not isinstance(old.get("files",{}),dict)):
        raise ValueError("invalid handoff metadata")
    legacy=not found and bool(re.search(r"(?im)^\ufeff?#{1,6}[ \t]+"+re.escape(key)+r"[ \t]*\r?$",text))
    if a.action=="show":
        return dict(path=str(path),rev=rev,meta=old,legacy=legacy,body="\n".join(block.strip().splitlines()[1:]),current=baseline(path.parent))
    if legacy:
        raise ValueError("existing unmarked section, merge by hand")
    if a.rev!=rev:
        record("stale")
        raise ValueError("stale revision, show and reconcile")
    actor=token(os.getenv("CODEX_THREAD_ID") or os.getenv("CODEX_SESSION_ID") or a.actor)
    owner=old.get("owner",actor)
    pending=old.get("pending")
    if a.action!="save" and not found:
        raise ValueError("missing task")
    if a.action in ("offer","claim"):
        base=old.get("base") or {}
        now=baseline(path.parent) or {}
        try:
            unchanged=evidence(path.parent,old.get("files",{}))==old.get("files",{})
        except FileNotFoundError:
            unchanged=False
        if not unchanged or any(base.get(k)!=now.get(k) for k in ("head","branch")):
            record("version-drift")
            raise ValueError("baseline or evidence changed, reconcile before transfer")
    if a.action=="claim":
        if not pending or actor==owner or (pending!="*" and pending!=actor):
            record("ownership")
            raise ValueError("no offer for this actor")
        old.update(owner=actor,pending=None)
    else:
        if owner!=actor:
            record("ownership")
            raise ValueError("other owner")
        if a.action=="cancel":
            if not pending:
                raise ValueError("nothing pending")
            old["pending"]=None
        elif pending:
            raise ValueError("pending, check receiver first")
        elif a.action=="offer":
            target=token(a.to) if a.to else "*"
            if target==actor:
                raise ValueError("same receiver")
            old["pending"]=target
        else:
            values={k:getattr(a,k) for k in FIELDS}
            if not all(v and v.strip() and "<!--" not in v for v in values.values()):
                raise ValueError("provide all fields without HTML comments")
            names=[] if getattr(a,"clear_files",False) else getattr(a,"file",None) or old.get("files",{})
            old.update(owner=actor,pending=None,base=baseline(path.parent),
                       files=evidence(path.parent,names))
            block="\n## "+key+"\n"+"\n".join(f"- {FIELDS[k]}　{v}" for k,v in values.items())
    old["updated"]=datetime.now(timezone.utc).isoformat(timespec="seconds")
    info=json.dumps(old,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e")
    body=block.strip() if a.action=="save" else block.strip().split("\n",1)[1]
    new=f"{start}\n<!-- {info} -->\n{body}\n{end}"
    output=(before+new+after if found else text+("\n\n" if text else "")+new+"\n").encode()
    atomic(path,output,raw)
    if read(path)!=output:
        raise ValueError("readback mismatch")
    record(a.action)
    return dict(path=str(path),rev=digest(output),meta=old)

def main():
    p=argparse.ArgumentParser()
    files=p.add_mutually_exclusive_group()
    files.add_argument("--file",action="append",help="relative evidence file, repeat as needed")
    files.add_argument("--clear-files",action="store_true",help="save without previously listed files")
    p.add_argument("action",choices=["show","save","offer","claim","cancel"])
    for k in ["root","task","actor","rev","to",*FIELDS]:
        p.add_argument("--"+k,required=k in ("root","task"))
    try:
        print(json.dumps(run(p.parse_args()),ensure_ascii=False))
    except (ValueError,OSError,IndexError,TypeError) as e:
        sys.exit(str(e))

if __name__=="__main__":
    main()

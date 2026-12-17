"""Verify and repackage selected public snapshots, without running their code."""
from pathlib import Path, PurePosixPath
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.error import HTTPError, URLError
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import hashlib
import json
import re
import stat
import shutil
import tempfile

from records import load_json, path_key, path_ok, require


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(url, target, limit):
    """No credentials, no mirrors. Caller constructs URLs from validated identifiers."""
    req = Request(url, headers={"User-Agent":"github-product-scout/1","Accept":"*/*"})
    try:
        with build_opener(NoRedirect).open(req, timeout=65) as response:
            size = 0
            while block := response.read(512 * 1024):
                size += len(block)
                require(size <= limit, "下载超过本次容量上限，检查大小或调整 --limit-mib")
                target.write(block)
    except HTTPError as exc:
        if exc.code in (403,429) and exc.headers.get("X-RateLimit-Remaining")=="0":
            raise ValueError("GitHub 公开接口已限流。可用已核文件树配合 --inventory 和 --fetch，或用已有原包离线复验") from exc
        raise ValueError(f"GitHub HTTP {exc.code}，检查版本、公开状态和限额，可改用离线清单和原包") from exc
    except URLError as exc:
        raise ValueError("GitHub 连接失败，可改用离线清单和原包") from exc


def git_json(endpoint):
    from io import BytesIO
    b = BytesIO()
    fetch("https://api.github.com/repos/"+endpoint, b, 32*1024*1024)
    return json.loads(b.getvalue())


def collect(p):
    repo, rev = p["repo"], p["rev"]
    commit = git_json(f"{repo}/commits/{rev}")
    require(commit["sha"] == rev, "GitHub 提交不匹配")
    tree_id = commit["commit"]["tree"]["sha"]
    require(re.fullmatch("[0-9a-f]{40}", tree_id), "缺少有效的文件树版本")
    tree = git_json(f"{repo}/git/trees/{tree_id}?recursive=1")
    require(tree.get("sha") == tree_id and tree.get("truncated") is False,
            "GitHub 文件树被截断或版本不符，请逐层核实后再打包")
    items = []
    for x in tree["tree"]:
        if x["type"] == "tree" and x["mode"] == "040000":
            continue
        require(x["type"] == "blob" and x["mode"] in ("100644","100755"),
                f"含子模块、链接或特殊条目，需单独核验 {x['path']}")
        items.append([x["path"], x["size"], x["sha"]])
    return {"repo":repo, "rev":rev, "no":p["no"], "truncated":False, "items":items}


def inventories(path):
    if not path:
        return {}
    rows = load_json(path)
    require(isinstance(rows, list) and rows, "需要完整的逐仓库文件树数组")
    result = {}
    for row in rows:
        require(row.get("truncated", False) is False, "文件树被截断")
        pair = (row["repo"].casefold(), row["rev"])
        require(pair not in result, "核对基准出现重复仓库版本")
        result[pair] = row
    return result


def tree_files(p, row, limit):
    require(row["repo"].casefold() == p["repo"].casefold() and row["rev"] == p["rev"],
            "文件树基准未对应选中版本")
    files, keys, parents = {},set(),set()
    for rel, size, sha in row["items"]:
        key = path_key(path_ok(rel))
        prefix = {k.as_posix() for k in PurePosixPath(key).parents}
        require(key not in keys and key not in parents and not (prefix & keys),
                f"路径重复或在 Windows 上发生冲突 {rel}")
        keys.add(key)
        parents.update(prefix)
        require(type(size) is int and size >= 0 and re.fullmatch("[0-9a-f]{40}",sha),
                f"缺少有效的文件大小或 Git 哈希 {rel}")
        files[rel] = (size,sha)
    require(files and sum(n for n,_ in files.values()) <= limit, "文件树为空或超过容量上限")
    for path in p["files"] + [x[1] for x in p["licenses"]]:
        require(path in files, f"清单中引用的文件不存在 {path}")
    return files


def source(p, folder, tmp, limit):
    repo, rev, no = p["repo"],p["rev"],p["no"]
    name = repo.split("/")[1]
    if folder:
        candidates = [folder/f"{no}-{name}-{rev[:8]}.zip",folder/f"{name}-{rev}.zip",
                      folder/f"{no}.zip"]
        found = [a for a in candidates if a.is_file() and not a.is_symlink()
                 and a.resolve().parent == folder.resolve()]
        require(len(found)==1, f"{no} 需要唯一匹配的原包，可命名为 {no}.zip")
        require(found[0].stat().st_size <= limit, "原包超过本次容量上限")
        return found[0]
    target = tmp/f"{no}-{name}-{rev[:8]}.zip"
    with target.open("xb") as out:
        fetch(f"https://codeload.github.com/{repo}/zip/{rev}", out, limit)
    return target


def checked_files(z, p, files):
    rev = p["rev"]
    entries, roots = {},set()
    if z.comment:
        require(z.comment == rev.encode("ascii"), "ZIP 注释与提交版本不符")
    for item in z.infolist():
        raw = item.orig_filename
        require(raw == item.filename and not item.flag_bits & 1, "压缩包含加密或特殊文件名")
        path_ok(raw.removesuffix("/"))
        mode = (item.external_attr >> 16) & 0xffff
        require(stat.S_IFMT(mode) in (0,stat.S_IFDIR if item.is_dir() else stat.S_IFREG),
                f"拒绝链接或特殊条目 {raw}")
        root, _, rel = raw.partition("/")
        roots.add(root)
        require(root.endswith("-"+rev), "原包目录没有对应的完整提交号")
        if item.is_dir():
            continue
        require(rel and rel in files and rel not in entries, f"多余、重复或路径不符 {rel!r}")
        require(item.file_size == files[rel][0], f"字节数不符 {rel}")
        entries[rel] = item
    require(len(roots)==1, "需单一快照根目录")
    omitted = sorted(files.keys()-entries.keys())
    require(not omitted, f"原包缺 {len(omitted)} 项 {omitted[:3]}，需查导出排除规则或文件树")
    return entries


def stream_verify(reader, size, expected, path, writer=None):
    git = hashlib.sha1(f"blob {size}\0".encode("ascii"))
    total = 0
    while block := reader.read(512*1024):
        if total == 0 and block.startswith(b"version https://git-lfs.github.com/spec/v1"):
            raise ValueError(f"仅有 Git LFS 指针，需另取实物文件 {path}")
        total += len(block)
        require(total <= size, f"文件超出声明长度 {path}")
        git.update(block)
        if writer:
            writer.write(block)
    require(total == size and git.hexdigest() == expected, f"Git 文件哈希不符 {path}")


def zipinfo(path, mode=0o644):
    info = ZipInfo(path, date_time=(1980,1,1,0,0,0))
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | mode) << 16
    info.compress_type = ZIP_DEFLATED
    return info


def checksum(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(1024*1024):
            h.update(block)
    return h.hexdigest()


def pack(doc, archive, annex, work, inventory=None, folder=None, limit_mib=512):
    expected, snapshots, totals = {},[],[]
    limit = limit_mib * 1024**2
    by_repo = inventories(inventory)
    files_total = 0
    top = "项目资料/"
    with ZipFile(archive,"x",compression=ZIP_DEFLATED,compresslevel=6) as out:
        for name, data in annex.items():
            out.writestr(zipinfo(top+path_ok(name)),data)
        for project in doc["projects"]:
            no = project["no"]
            try:
                row = by_repo.get((project["repo"].casefold(),project["rev"])) if inventory else collect(project)
                require(row is not None, f"{no} 没有该版本的核对基准")
                files = tree_files(project,row,limit)
                files_total += sum(n for n,_ in files.values())
                require(files_total <= limit, "累计文件超过 --limit-mib，请核实容量或分批")
                src = source(project,folder,work,limit)
                with ZipFile(src) as z:
                    items = checked_files(z,project,files)
                    for rel, (size,sha) in sorted(files.items()):
                        dest = top+project["folder"]+"/"+rel
                        mode = 0o755 if (items[rel].external_attr >> 16) & 0o111 else 0o644
                        with z.open(items[rel]) as incoming, out.open(zipinfo(dest, mode),"w") as target:
                            stream_verify(incoming,size,sha,rel,target)
                        expected[dest] = (size,sha)
                totals.append({"no":no, "repo":project["repo"], "rev":project["rev"],
                               "files":len(items), "upstream_zip_sha256":checksum(src)})
                snapshots.append({k:row[k] for k in ("repo","rev","items")})
                print(f"{no}  已核对 {len(files)} 个仓库文件",flush=True)
            except (ValueError,KeyError,OSError) as exc:
                raise ValueError(f"{no} {project['repo']} 核对未通过。{exc}") from exc
    # Verify every compressed stream again and check files on the destination filesystem.
    with ZipFile(archive) as z, tempfile.TemporaryDirectory(dir=work) as tmp:
        entries = z.namelist()
        require(len(set(entries)) == len(entries) and set(entries) == set(expected)|{top+n for n in annex},
                "成包后文件清单不一致")
        for member in entries:
            dst = Path(tmp)/member
            require(dst.resolve().is_relative_to(Path(tmp).resolve()), "解压路径越界")
            dst.parent.mkdir(parents=True,exist_ok=True)
            with z.open(member) as source_stream, dst.open("xb") as written:
                shutil.copyfileobj(source_stream,written,512*1024)
            if member in expected:
                with dst.open("rb") as reader:
                    stream_verify(reader,*expected[member],member)
            else:
                require(dst.read_bytes()==annex[member[len(top):]],"附页校验失败")
    def log(name,value):
        (work/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    log("核对基准.json",snapshots)
    log("试解压记录.json",{"projects":totals,"files":len(expected),"annex":list(annex),
                            "bytes":archive.stat().st_size,"sha256":checksum(archive)})
    return len(expected)

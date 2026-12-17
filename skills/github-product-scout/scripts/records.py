"""Data shared by the review, package index and budget (Python 3.10+)."""
import json
import re
import unicodedata
from datetime import date
from decimal import Decimal, ROUND_FLOOR, ROUND_CEILING
from urllib.parse import quote


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique_keys(entries):
    obj = {}
    for key, value in entries:
        require(key not in obj, f"JSON 字段重复 {key}")
        obj[key] = value
    return obj


def load_json(file):
    return json.loads(file.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys,
                      parse_float=Decimal, parse_constant=lambda v: Decimal(v))


def label(s, field, maxlen=300):
    require(isinstance(s, str) and 0 < len(s.strip()) <= maxlen
            and not re.search(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]", s),
            f"{field} 需为单行文本，最长 {maxlen} 字符")
    return s.strip()


def path_ok(s):
    require(isinstance(s, str) and s and not re.search(
        r'[\x00-\x1f\x7f\\:*?"<>|\u202a-\u202e\u2066-\u2069]', s), "文件路径不适合解压")
    for part in s.split("/"):
        require(part and not part.endswith((" ", ".")) and len(part) <= 240
                and not re.fullmatch(r"(CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³]) *(?:\..*)?", part, re.I),
                f"不支持的文件名 {part!r}")
    return s


def path_key(s):
    return unicodedata.normalize("NFC", s).casefold()


def amount(n, tag):
    require(type(n) in (int, Decimal) and Decimal(n).is_finite() and 0 <= n <= 10**10
            and Decimal(n).as_tuple().exponent >= -6, f"{tag} 应为非负金额或数量，最多六位小数")
    return Decimal(n)


def money(pair):
    if pair is None:
        return "待核"
    def part(n):
        return format(n, "f").rstrip("0").rstrip(".") if n % 1 else str(int(n))
    low, high = map(part, pair)
    return (low if low == high else f"{low}-{high}") + " 元"


def price(p):
    pair, bom = p.get("cost"), p.get("bom")
    require(not (pair is not None and bom is not None), "请用 cost 或 bom 二选一，避免重复计费")
    if pair is None and bom is None:
        return None
    if pair is not None:
        require(isinstance(pair, list) and len(pair) == 2, "cost 应为 [下限, 上限]")
        bom = [["单套合计", 1, *pair]]
    require(isinstance(bom, list) and bom, "bom 需要逐行输入")
    low = high = Decimal(0)
    unknown = False
    for line in bom:
        require(isinstance(line, list) and len(line) == 4, "bom 行应为 [项目, 单套用量, 单价下限, 单价上限]")
        name, qty, lo, hi = line
        label(name, "物料", 60)
        qty = amount(qty, name)
        require(qty > 0, "实际用量需大于零")
        if lo is None or hi is None:
            unknown = True
            continue
        lo, hi = amount(lo, name), amount(hi, name)
        require(lo <= hi, f"{name} 下限大于上限")
        low += qty * lo
        high += qty * hi
    if unknown:
        return None
    return (low.quantize(Decimal(".01"), rounding=ROUND_FLOOR),
            high.quantize(Decimal(".01"), rounding=ROUND_CEILING))


def budget(projects):
    rows = [p for p in projects if p["units"]]
    if not rows:
        return "未指定制作套数，候选项目不合计。"
    if any(p["price"] is None for p in rows):
        return "计入的作品存在缺价项，合计待核。"
    totals = tuple(sum(p["price"][k] * p["units"] for p in rows) for k in (0, 1))
    return f"按 {len(rows)} 款、{sum(p['units'] for p in rows)} 套测算，材料合计 {money(totals)}。"


def read_manifest(path, only=None):
    obj = load_json(path)
    require(isinstance(obj, dict) and isinstance(obj.get("projects"), list) and obj["projects"],
            "清单需要非空 projects 列表")
    require(set(obj) <= {"title","as_of","basis","projects","intro"}, "清单顶层有未识别的字段")
    label(obj["title"], "标题", 56)
    label(obj["basis"], "估算口径", 320)
    if "intro" in obj:
        label(obj["intro"], "建议", 300)
    date.fromisoformat(label(obj["as_of"], "核对日期", 10))
    seen, repos = set(), set()
    for p in obj["projects"]:
        require(isinstance(p, dict), "每项需为 JSON 对象")
        allowed = {"no","name","repo","rev","licenses","files","controller","source","rights",
                   "test","activity","cost","bom","units","basis","evidence"}
        require(set(p) <= allowed, f"项目有未识别的字段 {sorted(set(p)-allowed)}")
        key = label(p["no"], "编号", 5)
        require(re.fullmatch(r"[0-9]{1,5}", p["no"]) and int(key) not in seen,
                f"编号应为唯一数字字符串 {key}")
        seen.add(int(key))
        require(label(p["name"], key, 46) == p["name"] and "/" not in p["name"], "名称不能用作路径")
        p["folder"] = path_ok(key + "-" + p["name"])
        repo = label(p["repo"], key, 150)
        require(re.fullmatch(r"[a-zA-Z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}", p["repo"])
                and repo.split("/")[1] not in (".",".."), f"{key} 只填写 owner/repo")
        rev = p["rev"]
        require(isinstance(rev, str) and re.fullmatch(r"[a-f0-9]{40}", rev), f"{key} 需固定 40 位提交")
        require((repo.lower(), rev) not in repos, f"{key} 重复仓库及版本")
        repos.add((repo.lower(), rev))
        p["url"] = "https://github.com/" + repo
        p["commit"] = p["url"] + "/tree/" + rev
        p["blob"] = p["url"] + "/blob/" + rev + "/"
        p.setdefault("licenses", [])
        p.setdefault("files", [])
        p.setdefault("evidence", [])
        for name in ("licenses","files","evidence"):
            require(isinstance(p[name], list), f"{key} 的 {name} 必须是列表")
        for item in p["licenses"]:
            require(isinstance(item, list) and len(item) == 2, f"{key} 许可项应为 [名称和范围, 路径]")
            label(item[0], key, 55)
            path_ok(item[1])
        for file in p["files"]:
            path_ok(file)
        for entry in p["evidence"]:
            require(isinstance(entry, list) and len(entry) == 2, "依据应为 [说明, 公开网址]")
            label(entry[0], "依据", 80)
            require(re.fullmatch(r"https://[A-Za-z0-9.-]+(?:/[^\s\\]*)?",label(entry[1], "网址", 1000)),
                    "只接受无凭据的公开 HTTPS 网址")
        for field in ("controller","source","rights","test","activity","basis"):
            if field in p:
                label(p[field], field, 60 if field=="controller" else 370)
        p.setdefault("controller","待核")
        p.setdefault("source","可编辑设计待核。")
        p.setdefault("rights","许可适用范围待核。")
        p.setdefault("test","尚未验证首样。")
        p.setdefault("units",0)
        require(type(p["units"]) is int and 0 <= p["units"] <= 1_000_000,
                f"{key} 套数需要非负整数")
        p["price"] = price(p)
    if only is not None:
        keys = only.split(",")
        index = {p["no"]: p for p in obj["projects"]}
        require(len(set(keys)) == len(keys) and all(k in index for k in keys),
                "选读编号重复或不在原清单，请保留原编号")
        obj["projects"] = [index[k] for k in keys]
        obj.pop("intro", None)
    return obj


def links(p):
    return [(title,p["blob"]+quote(file,safe="/")) for title,file in p["licenses"]]


def index_text(obj, packed=False):
    lines = [obj["title"], "资料核对日  "+obj["as_of"], "",
             ("解压后按编号打开相应目录。各项仅含指定提交的仓库快照，不含提交历史。" if packed else
              "本文件为评审索引，请用各项链接查看指定版本。未随附仓库原件。"),
             "未运行仓库中的程序或机器指令。打印需按设备重新切片，实物表现以试做为准。",
             "许可说明用于初筛。分发及改编请核对原始许可、署名、第三方材料和修改标记。",
             "", obj["basis"], budget(obj["projects"])]
    if obj.get("intro"):
        lines.append(obj["intro"])
    for p in obj["projects"]:
        lines.extend(["", "─"*32, p["no"]+"   "+p["name"], p["url"], p["commit"],
                      f"主控    {p['controller']}     每套材料    {money(p['price'])}     计入 {p['units']} 套",
                      "设计    "+p["source"], "许可    "+p["rights"], "试做    "+p["test"]])
        for title, url in links(p)+[tuple(e) for e in p["evidence"]]:
            lines.append("    "+title+"    "+url)
        for k, name in [("basis","单套依据"),("activity","建议玩法")]:
            if p.get(k):
                lines.append(name+"    "+p[k])
        lines.extend("    "+f for f in p["files"])
    return ("\r\n".join(lines)+"\r\n").encode("utf-8-sig")

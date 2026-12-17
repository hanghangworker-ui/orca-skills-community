"""Build a local review index, optional PDF and verified snapshots. No repository code is run."""
from pathlib import Path
from argparse import ArgumentParser
import sys
import tempfile
from zipfile import BadZipFile

from records import budget, read_manifest, index_text, require
from snapshots import pack


def publish(a):
    require(not (a.fetch or a.archives or a.inventory) or a.pack,
            "下载或指定原包时需明确使用 --pack")
    require(not a.pack or a.fetch or (a.archives and a.inventory),
            "打包需本地 --archives 和 --inventory，或者显式选择 --fetch")
    require(a.limit_mib > 0,"容量应为正整数")
    doc = read_manifest(a.manifest, a.only)
    out = a.out.absolute()
    require(bool(out.name) and not out.exists() and not out.is_symlink(), "输出目录已存在，请另取新名")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".scout-",dir=out.parent) as staging:
        root = Path(staging)/"review"
        share = root/"交付"
        share.mkdir(parents=True)
        brief = index_text(doc, a.pack)
        (share/"00-先读我.txt").write_bytes(brief)
        annex = {"00-先读我.txt":brief}
        if a.pdf:
            from brief import render
            pdf = share/"项目评审.pdf"
            render(doc,pdf,a.font,a.bold_font)
            annex["00-项目评审.pdf"] = pdf.read_bytes()
        if a.pack:
            proof = root/"核验"
            proof.mkdir()
            counts = pack(doc,share/"项目源码与模型.zip",annex,proof,
                          inventory=a.inventory,folder=a.archives,limit_mib=a.limit_mib)
        require(not out.exists() and not out.is_symlink(),"输出位置已发生变化")
        root.rename(out)
    print(f"已生成 {len(doc['projects'])} 款的中文索引。{budget(doc['projects'])}")
    if a.pack:
        print(f"已试解压，核对 {counts} 个原文件，另含 {len(annex)} 份说明。")
    else:
        print("按清单生成，未校验仓库原包。")
    print(out/"交付")


def parser():
    ap = ArgumentParser(description="从审核过的清单生成评审资料。默认离线，不下载或运行仓库代码。")
    ap.add_argument("manifest",type=Path,help="UTF-8 JSON 项目清单")
    ap.add_argument("--out",type=Path,required=True,help="尚不存在的本机成果目录")
    ap.add_argument("--only",help="原始编号，以英文逗号分隔，如 04,05,06,10")
    ap.add_argument("--pdf",action="store_true",help="另做含仓库和证据链接的中文评审 PDF")
    ap.add_argument("--font",type=Path,help="中文 TrueType 字体文件路径")
    ap.add_argument("--bold-font",type=Path,help="中文粗体文件路径")
    ap.add_argument("--pack",action="store_true",help="校验原包，写出源码 ZIP 并回读试解压")
    sources = ap.add_mutually_exclusive_group()
    sources.add_argument("--archives",type=Path,help="已有固定版本的 GitHub ZIP 所在目录")
    sources.add_argument("--fetch",action="store_true",help="从 GitHub 获取公开原包，无凭据")
    ap.add_argument("--inventory",type=Path,help="完整 Git 文件树核对基准。离线打包时必需")
    ap.add_argument("--limit-mib",type=int,default=512,help="单包及总原文件的 MiB 上限，默认 512")
    return ap


if __name__=="__main__":
    try:
        publish(parser().parse_args())
    except (ValueError,KeyError,TypeError,OSError,ImportError,BadZipFile,ArithmeticError) as exc:
        print(f"未发布本次结果。{exc}",file=sys.stderr)
        sys.exit(2)

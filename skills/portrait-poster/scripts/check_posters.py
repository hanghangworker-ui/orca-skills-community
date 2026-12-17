"""Read-only checks for a directory of final stills and an optional image-only ZIP."""

import argparse
from collections import Counter
from pathlib import Path
import re
import sys
from zipfile import BadZipFile, ZipFile
from zlib import error as DeflateError

from PIL import Image


FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}


def pair(value, separator):
    match = re.fullmatch(rf"([1-9][0-9]*){separator}([1-9][0-9]*)", value)
    if not match:
        raise argparse.ArgumentTypeError("尺寸用 1920x1080，比例用 16:9，数值必须是正整数")
    return tuple(map(int, match.groups()))


def image_size(path):
    with Image.open(path) as image:
        if image.format != FORMATS[path.suffix.lower()]:
            raise ValueError(f"文件扩展名与内容格式 {image.format} 不符")
        image.verify()
    # Reopen after verify() to check that all pixels decode, including JPEG data.
    with Image.open(path) as image:
        image.load()
        if getattr(image, "is_animated", False):
            raise ValueError("含多帧，请检查是否为预期的静态成品")
        width, height = image.size
        if image.getexif().get(274) in {5, 6, 7, 8}:
            return height, width
        return width, height


def check_zip(archive, paths):
    with ZipFile(archive) as bundle:
        files = [info for info in bundle.infolist() if not info.is_dir()]
        present = Counter(info.filename for info in files)
        expected = Counter(path.name for path in paths)
        if present != expected:
            raise ValueError(f"缺少 {list(expected - present)}，多余或重复 {list(present - expected)}")
        for path in paths:
            info = bundle.getinfo(path.name)
            if info.file_size != path.stat().st_size:
                raise ValueError(f"{path.name} 的文件大小与成品不同")
            with path.open("rb") as original, bundle.open(info) as packed:
                while data := original.read(1024 * 1024):
                    if packed.read(len(data)) != data:
                        raise ValueError(f"{path.name} 的文件内容与成品不同")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="成品目录，仅检查顶层图片")
    parser.add_argument("--count", type=int, help="预期张数")
    spec = parser.add_mutually_exclusive_group()
    spec.add_argument("--size", type=lambda s: pair(s, "[xX×]"), metavar="1920x1080")
    spec.add_argument("--ratio", type=lambda s: pair(s, "[:：∶]"), metavar="16:9")
    parser.add_argument("--zip", type=Path, help="仅含成品图片的平铺 ZIP")
    args = parser.parse_args()
    if args.count is not None and args.count < 1:
        parser.error("--count 应为正整数")
    if not args.folder.is_dir():
        parser.error("成品目录不存在")
    paths = sorted(p for p in args.folder.iterdir()
                   if p.is_file() and p.suffix.lower() in FORMATS)
    if not paths:
        parser.error("未找到 PNG、JPEG 或 WebP 文件")

    errors = []
    if args.count is not None and len(paths) != args.count:
        errors.append(f"实际 {len(paths)} 张，要求 {args.count} 张")
    for path in paths:
        try:
            width, height = image_size(path)
            print(f"{path.name}  {width}×{height}")
            if args.size and (width, height) != args.size:
                errors.append(f"{path.name} 要求 {args.size[0]}×{args.size[1]}")
            if args.ratio and width * args.ratio[1] != height * args.ratio[0]:
                errors.append(f"{path.name} 要求比例 {args.ratio[0]}:{args.ratio[1]}")
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
            errors.append(f"{path.name} 无法验证，{exc}")
    if args.zip:
        try:
            check_zip(args.zip, paths)
            print(f"{args.zip.name} 与目录中的 {len(paths)} 张图片逐字节一致")
        except (OSError, ValueError, RuntimeError, BadZipFile, EOFError, DeflateError) as exc:
            errors.append(f"压缩包核对失败，{exc}")
    for error in errors:
        print(f"未通过  {error}", file=sys.stderr)
    if not errors:
        print(f"通过文件检查，共 {len(paths)} 张。人物和文字仍需看图复核。")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())

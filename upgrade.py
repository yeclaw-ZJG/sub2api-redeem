#!/usr/bin/env python3
"""Verify an old source tree and install the updated extension in a separate tree."""

import argparse
import hashlib
from pathlib import Path
import os
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASELINES = {
    "29dd65efb9a98afadd00b5d062da1597119f796ac3ff68430b5217e22c5ea18d": "v0.1.0",
    "6855146ec7afe984f372321b0203677694e4ebf33f9c02717ea77b7618732619": "v0.2.32",
    "aadf87e26070f2e0f490ed3c2b8cc734f3eef705c2443bef1fa114719c668e81": "v0.2.33",
}
FRESH = "6e68a0a0f6d147f87be623e785f5d144b2624a16c273088601658ac143bbfaac"
INSTALLED = "c59f2e725d2ab77f52680aa2f87fdcda9cbbf5493a0b9f509123d2f2de1312fd"
IGNORED = {".git", "frontend/node_modules", "backend/internal/web/dist"}


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def check_path(path, directory):
    info = path.lstat()
    valid = stat.S_ISDIR if directory else stat.S_ISREG
    require(
        valid(info.st_mode)
        and not getattr(info, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400),
        f"拒绝链接或异常路径 {path}",
    )


def signature(tree):
    entries = {}

    def fail(error):
        raise error

    for folder, dirs, files in os.walk(tree, onerror=fail):
        folder = Path(folder)
        for name in list(dirs):
            path = folder / name
            if path.relative_to(tree).as_posix() in IGNORED:
                dirs.remove(name)
            else:
                check_path(path, True)
        for name in files:
            path = folder / name
            key = path.relative_to(tree).as_posix()
            if key == ".git":
                continue
            check_path(path, False)
            entries[key] = hashlib.sha256(path.read_bytes()).hexdigest()
    result = hashlib.sha256()
    for key in sorted(entries):
        result.update((key + "\0" + entries[key] + "\n").encode("utf-8"))
    return result.hexdigest()


def main():
    parser = argparse.ArgumentParser(
        description="校验 v0.2.30、v0.2.32 或 v0.2.33 的旧扩展并在独立的 v0.2.34 源码副本上安装"
    )
    parser.add_argument("action", choices=("check", "apply"))
    parser.add_argument(
        "--old-source",
        type=Path,
        required=True,
        help="使用 LF 换行的完整旧源码副本，只读",
    )
    parser.add_argument(
        "--source", type=Path, required=True, help="独立的官方 v0.2.34 源码副本"
    )
    args = parser.parse_args()
    for path in (args.source, args.old_source):
        check_path(path, True)
    previous = args.old_source.resolve(strict=True)
    target = args.source.resolve(strict=True)
    for a, b in ((previous, target), (previous, HERE), (target, HERE)):
        require(
            a != b and a not in b.parents and b not in a.parents,
            "请使用互相独立的三个目录",
        )
    release = BASELINES.get(signature(previous))
    require(
        release,
        "旧源码与已发布版本不符。请核对 LF 换行、本地新增文件和其他二开，在独立分支合并。",
    )
    require(
        signature(target) in (FRESH, INSTALLED),
        "新目录须为官方 v0.2.34 原始源码或本版完整安装结果。请核对文件和换行。",
    )
    print(f"旧版 {release} 已核对。旧目录保持只读。", flush=True)
    command = [sys.executable, str(HERE / "install.py")]

    def invoke(action):
        subprocess.run([*command, action, "--source", str(target)], check=True)

    invoke("check")
    if args.action == "apply":
        invoke("apply")
        invoke("verify")
        require(
            signature(target) == INSTALLED, "新源码合并后有额外变动，请停止构建并复核。"
        )
        print("新源码全树校验通过。数据库、配置、运行实例和流量均未改动。")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from None

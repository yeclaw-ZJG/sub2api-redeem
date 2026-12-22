#!/usr/bin/env python3
"""Apply an exact Sub2API redeem delta. Python 3.9+, standard library."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

HERE = Path(__file__).resolve().parent
MANIFEST_SHA = "d49bbdd92126331ccfa956f3c7e9928814865d1a5e36e1bd86567f2159849216"
PACKAGE = "yeclaw-redeem-0.2.32-r1"

class Stop(Exception):
    pass

def require(ok, msg):
    if not ok:
        raise Stop(msg)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def lf(data):
    return data.replace(b"\r\n", b"\n")

def normalized(data):
    return sha(lf(data)) if data is not None else None

def regular(path, directory=False, missing=False):
    try:
        st = path.lstat()
    except FileNotFoundError:
        if missing:
            return False
        raise Stop(f"缺少路径 {path}")
    ok = stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode)
    require(ok and not stat.S_ISLNK(st.st_mode) and not
            (getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)),
            f"路径类型异常或经过链接，已拒绝 {path}")
    return True

def target(root, name, mkdir=False):
    require(re.fullmatch(r"(?:frontend|backend)/[A-Za-z0-9_./-]+", name), "文件名格式不受支持")
    parts = name.split("/")
    require(not set(parts).intersection({"", ".", ".."}), "文件名越界")
    parent = root
    for part in parts[:-1]:
        parent = parent / part
        if mkdir:
            parent.mkdir(exist_ok=True, mode=0o700)
        regular(parent, directory=True)
    file = parent / parts[-1]
    regular(file, missing=True)
    return file

def read_if_present(path):
    return path.read_bytes() if regular(path, missing=True) else None

def package():
    raw = (HERE / "manifest.json").read_bytes()
    require(sha(raw) == MANIFEST_SHA, "清单校验失败，请重新解压原始包")
    meta = json.loads(raw)
    patch = (HERE / "redeem.patch").read_bytes()
    require(meta["id"] == PACKAGE and
            sha(patch) == meta["patch_sha256"], "增量补丁不完整或已被改动")
    pieces = patch.split(b"diff --git ")
    require(pieces.pop(0) == b"" and len(pieces) == len(meta["files"]), "补丁文件数量不匹配")
    changes = {}
    for block in pieces:
        lines = block.splitlines(keepends=True)
        match = re.fullmatch(rb"a/(\S+) b/\1\n", lines.pop(0))
        require(match, "补丁头无效")
        name = match[1].decode("ascii")
        require(name in meta["files"] and name not in changes, f"补丁路径重复或多余 {name}")
        added = meta["files"][name]["before"] is None
        header = (["new file mode 100644\n", "--- /dev/null\n"] if added else [f"--- a/{name}\n"])
        header.append(f"+++ b/{name}\n")
        require(lines[:len(header)] == [v.encode() for v in header], f"文件头不匹配 {name}")
        changes[name] = lines[len(header):]
    return meta, changes

def render(name, old, delta):
    """Apply only the exact unified hunks in this package. Never search for approximate matches."""
    src = lf(old or b"").splitlines(keepends=True)
    out = []
    pos = i = 0
    while i < len(delta):
        match = re.fullmatch(rb"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n", delta[i])
        require(match, f"补丁行头错误 {name}")
        i += 1
        left, nleft, right, nright = (int(x or 1) for x in match.groups())
        start = left - (nleft > 0)
        require(pos <= start <= len(src), f"补丁行号错位 {name}")
        out.extend(src[pos:start])
        pos = start
        prior = len(out)
        require(prior == right - (nright > 0), f"输出位置不符 {name}")
        while i < len(delta) and not delta[i].startswith(b"@@ "):
            op, data = delta[i][:1], delta[i][1:]
            i += 1
            require(op in (b"+", b"-", b" "), f"未知补丁操作 {name}")
            if op != b"+":
                require(pos < len(src) and src[pos] == data, f"补丁上下文不匹配 {name}")
                pos += 1
            if op != b"-":
                out.append(data)
        require(pos - start == nleft and len(out) - prior == nright, f"补丁行数异常 {name}")
    out.extend(src[pos:])
    result = b"".join(out)
    if old and b"\r\n" in old and b"\n" not in old.replace(b"\r\n", b""):
        result = result.replace(b"\n", b"\r\n")
    return result

def inspect_tree(root, meta, undo):
    errors = []
    for name, digest in meta["guards"].items():
        if undo and name != "backend/cmd/server/VERSION":
            continue
        if normalized(read_if_present(target(root, name))) != digest:
            errors.append(f"版本或依赖文件不符  {name}")
    state, data = {}, {}
    for name, hashes in meta["files"].items():
        current = data[name] = read_if_present(target(root, name))
        actual = normalized(current)
        if actual == hashes["before"]:
            state[name] = "base"
        elif actual == hashes["after"]:
            state[name] = "installed"
        else:
            errors.append(f"本地改动、文件缺失或新增文件重名  {name}")
    require(not errors, "预检未通过，未写源码\n" + "\n".join(errors))
    return state, data

def put(path, data, mode):
    if data is None:
        path.unlink()
        return
    fd, tmp = tempfile.mkstemp(prefix=".redeem-new-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmp)

def backup_data(folder, meta, current=None):
    if not regular(folder, directory=True, missing=True):
        require(current is not None, "未找到本安装器的原始备份，禁止自动回退")
        # Stage outside the build context. A crash here leaves the source unchanged.
        scratch = Path(tempfile.mkdtemp(prefix=".redeem-backup-", dir=str(folder.parent)))
        for name, value in current.items():
            if value is None:
                continue
            path = target(scratch, name, mkdir=True)
            with path.open("xb") as out:
                out.write(value)
        (scratch / "manifest.sha256").write_text(MANIFEST_SHA + "\n", encoding="ascii")
        scratch.rename(folder)
    marker = folder / "manifest.sha256"
    regular(marker)
    require(marker.read_text(encoding="ascii").strip() == MANIFEST_SHA, "备份对应其他补丁，已停止")
    originals = {}
    for name, hashes in meta["files"].items():
        value = None if hashes["before"] is None else read_if_present(target(folder, name))
        require(normalized(value) == hashes["before"], f"原始备份校验失败 {name}")
        if current is not None:
            require(value == current[name], f"已有备份与当前原始文件不一致，请使用新的干净源码目录 {name}")
        originals[name] = value
    return originals

def transact(root, current, goal):
    written = []
    try:
        for name, value in goal.items():
            if current[name] == value:
                continue
            path = target(root, name)
            require(read_if_present(path) == current[name], f"文件被其他程序改动 {name}")
            mode = (stat.S_IMODE(path.stat().st_mode) & 0o777) if current[name] is not None else 0o644
            written.append((name, mode))
            put(path, value, mode)
        for name, value in goal.items():
            require(read_if_present(target(root, name)) == value, f"落盘校验失败 {name}")
    except BaseException as err:
        pending = []
        for name, mode in reversed(written):
            try:
                path = target(root, name)
                value = read_if_present(path)
                if value == current[name]:
                    continue
                require(value == goal[name], "写入期间发生冲突")
                put(path, current[name], mode)
                require(read_if_present(path) == current[name], "恢复校验失败")
            except (OSError, Stop):
                pending.append(name)
        if pending:
            raise Stop("写入中断，保留外部修改。请结合备份人工检查\n" + "\n".join(pending)) from err
        raise Stop(f"写入中断，已还原本次写入。原因 {err}") from err
    return len(written)

@contextlib.contextmanager
def exclusive(root, write):
    if not write:
        yield
        return
    lock = root.parent / ("." + root.name + ".redeem.lock")
    try:
        fd = os.open(lock, os.O_WRONLY | os.O_EXCL | os.O_CREAT, 0o600)
    except FileExistsError:
        raise Stop(f"发现安装锁，先确认是否有其他操作尚未结束 {lock}")
    try:
        with os.fdopen(fd, "w", encoding="ascii") as out:
            out.write(str(os.getpid()) + "\n")
        yield
    finally:
        lock.unlink()

def main():
    parser = argparse.ArgumentParser(description="Sub2API v0.2.32 共享兑换码增量工具")
    parser.add_argument("action", choices=("check", "apply", "verify", "rollback"))
    parser.add_argument("--source", type=Path, required=True, help="包含 backend 和 frontend 的源码根目录")
    args = parser.parse_args()
    require(sys.version_info >= (3, 9), "请使用 Python 3.9 或更高版本")
    regular(args.source, directory=True)
    root = args.source.resolve(strict=True)
    require(root != root.parent and root != HERE and root not in HERE.parents, "请在源码树外解压安装包，并指定源码根目录")
    backup = root.parent / ("." + root.name + "." + PACKAGE + ".backup")
    meta, changes = package()
    undo = args.action == "rollback"
    with exclusive(root, args.action in ("apply", "rollback")):
        states, current = inspect_tree(root, meta, undo)
        installed = sum(value == "installed" for value in states.values())
        total = len(states)
        print(f"Sub2API {meta['version']}   增量匹配 {installed}/{total}   上游原件 {total-installed}/{total}")
        if undo:
            if not installed:
                print("已是原始源码，无需回退。")
                return
            originals = backup_data(backup, meta)
            for name, state in states.items():
                if state == "base":
                    require(current[name] == originals[name], f"原始文件换行已改变，请人工检查 {name}")
            n = transact(root, current, originals)
            print(f"已恢复 {n} 个源码文件。运行中的服务、账单与数据库未改动。")
            return
        if installed == total:
            print("已安装，目标文件全部校验通过。未重复写入。")
            return
        require(installed == 0, "源码仅包含部分补丁，请人工核对。若由本工具中断，可先执行 rollback。")
        require(args.action != "verify", "尚未安装增量")
        planned = {}
        for name, delta in changes.items():
            result = render(name, current[name], delta)
            require(normalized(result) == meta["files"][name]["after"], f"生成文件校验失败 {name}")
            planned[name] = result
        if args.action == "check":
            print(f"预检通过，已在内存验证 {total} 个目标文件。未写入。")
            return
        backup_data(backup, meta, current)
        n = transact(root, current, planned)
        print(f"已应用并逐文件校验 {n} 个变更。\n备份目录 {backup}")
        print("本工具只改源码。请按 README 构建、备份数据库并上线。")

if __name__ == "__main__":
    try:
        main()
    except (Stop, OSError, ValueError) as exc:
        sys.exit(f"已停止，{exc}")

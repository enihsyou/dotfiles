#!/usr/bin/env python3
"""关闭所有工作区的右侧副侧栏与底部面板。

VSCode 把「副侧栏（Copilot 聊天）是否可见」「底部面板（终端）是否可见」
记在每个工作区各自的 state.vscdb 里。设置项
`workbench.secondarySideBar.defaultVisibility` 和
`terminal.integrated.hideOnStartup` 只影响新工作区，已经打开过的工作区
仍会恢复旧状态。本脚本把所有工作区的这两个键置为 true。

用法:
    python3 hide-workbench-panels.py              # 实际写入
    python3 hide-workbench-panels.py --dry-run    # 只报告要改什么
    python3 hide-workbench-panels.py --size 688   # 顺便改全局侧栏宽度(px)

改库前必须完全退出 VS Code，否则 SQLite 写入会失败或被 VS Code 覆盖。
"""

import argparse
import os
import sqlite3
import subprocess
import sys

HIDE_KEYS = ['workbench.panel.hidden', 'workbench.auxiliaryBar.hidden']
GLOBAL_SIZE_KEY = 'workbench.sideBar.size'


def user_dir():
    if os.name == 'nt':
        return os.path.join(os.environ['APPDATA'], 'Code', 'User')
    if sys.platform == 'darwin':
        return os.path.expanduser('~/Library/Application Support/Code/User')
    return os.path.expanduser('~/.config/Code/User')


def vscode_running():
    # tasklist 在中文 Windows 上按 GBK 输出，按字节比对，避免解码报错
    if os.name == 'nt':
        out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Code.exe'],
                             capture_output=True).stdout
        return b'Code.exe' in out
    out = subprocess.run(['pgrep', '-f', 'Visual Studio Code'],
                         capture_output=True).stdout
    return bool(out.strip())


def set_hidden(db_path, keys, dry_run):
    """把 keys 在 db_path 中的值改成 'true'，返回改动的键数。"""
    con = sqlite3.connect(db_path)
    try:
        changed = 0
        for key in keys:
            row = con.execute('SELECT value FROM ItemTable WHERE key = ?', (key,)).fetchone()
            if row is None:
                continue
            if str(row[0]).lower() == 'true':
                continue
            if not dry_run:
                con.execute('UPDATE ItemTable SET value = ? WHERE key = ?', ('true', key))
            changed += 1
        if not dry_run:
            con.commit()
        return changed
    finally:
        con.close()


def set_global_size(db_path, size, dry_run):
    con = sqlite3.connect(db_path)
    try:
        row = con.execute('SELECT value FROM ItemTable WHERE key = ?',
                          (GLOBAL_SIZE_KEY,)).fetchone()
        if row is None:
            return False
        if not dry_run:
            con.execute('UPDATE ItemTable SET value = ? WHERE key = ?',
                        (str(size), GLOBAL_SIZE_KEY))
            con.commit()
        return True
    finally:
        con.close()


def collect_dbs(base):
    dbs = []
    ws_root = os.path.join(base, 'workspaceStorage')
    if os.path.isdir(ws_root):
        for name in sorted(os.listdir(ws_root)):
            db = os.path.join(ws_root, name, 'state.vscdb')
            if os.path.isfile(db):
                dbs.append(db)
    profiles_root = os.path.join(base, 'profiles')
    if os.path.isdir(profiles_root):
        for name in sorted(os.listdir(profiles_root)):
            db = os.path.join(profiles_root, name, 'globalStorage', 'state.vscdb')
            if os.path.isfile(db):
                dbs.append(db)
    return dbs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true', help='只报告，不写入')
    parser.add_argument('--size', type=int, metavar='PX',
                        help='同时把全局侧栏宽度设为该像素值')
    parser.add_argument('--force', action='store_true',
                        help='即使检测到 VS Code 在运行也继续')
    parser.add_argument('--keys', default=','.join(HIDE_KEYS),
                        help='要置为 true 的键，逗号分隔')
    args = parser.parse_args()

    # 控制台可能是 GBK，输出里出现不可编码字符时替换而不是崩溃
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors='replace')
        except (AttributeError, ValueError):
            pass

    keys = [k.strip() for k in args.keys.split(',') if k.strip()]
    base = user_dir()
    if not os.path.isdir(base):
        sys.exit('找不到 VS Code 用户目录: %s' % base)

    print('用户目录: %s' % base)
    if vscode_running() and not args.dry_run and not args.force:
        sys.exit('检测到 VS Code 仍在运行，请完全退出后重试（或加 --force）')

    dbs = collect_dbs(base)
    print('找到 %d 个状态库' % len(dbs))
    if args.dry_run:
        print('--- 试运行，不会写入 ---')

    total = 0
    failures = []
    for db in dbs:
        try:
            changed = set_hidden(db, keys, args.dry_run)
        except sqlite3.Error as exc:
            failures.append((db, str(exc)))
            continue
        if changed:
            total += changed
            print('  改动 %d 项  %s' % (changed, os.path.basename(os.path.dirname(db))))

    if args.size is not None:
        global_db = os.path.join(base, 'globalStorage', 'state.vscdb')
        if os.path.isfile(global_db):
            ok = set_global_size(global_db, args.size, args.dry_run)
            print('%s 全局侧栏宽度 %s = %d'
                  % ('[试运行] ' if args.dry_run else '', GLOBAL_SIZE_KEY, args.size)
                  if ok else '全局状态库中找不到 %s' % GLOBAL_SIZE_KEY)

    print('共改动 %d 项' % total)
    if failures:
        print('失败 %d 个：' % len(failures))
        for db, err in failures:
            print('  %s: %s' % (db, err))
        sys.exit(1)


if __name__ == '__main__':
    main()

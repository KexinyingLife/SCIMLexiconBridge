from __future__ import annotations

import argparse
from pathlib import Path

from .config import AppConfig, load_config, save_config
from .converter import list_supported_formats, parse_ggpy_text, convert_to_ggpy
from .scim import backup_current_state, import_entries, list_backups, refresh_input_method, restore_backup


def cmd_import(args: argparse.Namespace) -> None:
    config = load_config()
    backup_dir = Path(args.backup_dir or config.backup_dir or "")
    if not backup_dir:
        raise SystemExit("请先通过 --backup-dir 指定备份目录，或先运行 config 命令保存默认备份目录")
    backup_path = backup_current_state(backup_dir)
    converted = convert_to_ggpy(args.input_format, [Path(p) for p in args.files])
    rows = parse_ggpy_text(converted)
    stats = import_entries(rows)
    refresh_input_method()
    print(f"已备份到: {backup_path}")
    print(f"转换得到 {len(rows)} 条，写入用户词库 {stats.added_user_rows} 条，写入运行时词库 {stats.added_lex_rows} 条")


def cmd_restore(args: argparse.Namespace) -> None:
    restore_backup(Path(args.backup))
    print(f"已恢复备份: {args.backup}")


def cmd_list_backups(args: argparse.Namespace) -> None:
    config = load_config()
    backup_dir = Path(args.backup_dir or config.backup_dir or "")
    if not backup_dir:
        raise SystemExit("尚未设置默认备份目录")
    for item in list_backups(backup_dir):
        print(item)


def cmd_config(args: argparse.Namespace) -> None:
    config = AppConfig(backup_dir=str(Path(args.backup_dir).expanduser()))
    save_config(config)
    print(f"已保存默认备份目录: {config.backup_dir}")


def cmd_list_formats(args: argparse.Namespace) -> None:
    print(list_supported_formats())


def prompt(text: str) -> str:
    return input(text).strip()


def menu_config_backup_dir() -> None:
    current = load_config().backup_dir
    if current:
        print(f"当前默认备份目录: {current}")
    backup_dir = prompt("请输入新的默认备份目录: ")
    if not backup_dir:
        print("未输入，已取消。")
        return
    cmd_config(argparse.Namespace(backup_dir=backup_dir))


def menu_import() -> None:
    config = load_config()
    if not config.backup_dir:
        print("尚未设置默认备份目录，请先设置。")
        return
    print(list_supported_formats())
    input_format = prompt("请输入输入格式代码: ")
    if not input_format:
        print("未输入格式，已取消。")
        return
    files_raw = prompt("请输入词库文件路径，可一次输入多个，使用英文分号 ; 分隔: ")
    files = [item.strip() for item in files_raw.split(";") if item.strip()]
    if not files:
        print("未输入文件路径，已取消。")
        return
    cmd_import(argparse.Namespace(input_format=input_format, backup_dir=None, files=files))


def menu_list_backups() -> None:
    cmd_list_backups(argparse.Namespace(backup_dir=None))


def menu_restore() -> None:
    config = load_config()
    if not config.backup_dir:
        print("尚未设置默认备份目录，请先设置。")
        return
    backups = list_backups(Path(config.backup_dir).expanduser())
    if not backups:
        print("当前没有可恢复的备份。")
        return
    print("可恢复备份:")
    for idx, item in enumerate(backups, start=1):
        print(f"{idx}. {item}")
    choice = prompt("请输入要恢复的编号: ")
    if not choice.isdigit():
        print("输入无效，已取消。")
        return
    index = int(choice) - 1
    if index < 0 or index >= len(backups):
        print("编号超出范围，已取消。")
        return
    confirm = prompt(f"确认恢复 {backups[index]} ? 输入 yes 确认: ")
    if confirm.lower() != "yes":
        print("已取消恢复。")
        return
    cmd_restore(argparse.Namespace(backup=str(backups[index])))


def run_menu() -> None:
    actions = {
        "1": ("设置默认备份目录", menu_config_backup_dir),
        "2": ("导入词库", menu_import),
        "3": ("列出备份", menu_list_backups),
        "4": ("恢复备份", menu_restore),
        "5": ("查看支持格式", lambda: print(list_supported_formats())),
        "0": ("退出", None),
    }
    while True:
        print("\nSCIMLexiconBridge")
        for key, (label, _) in actions.items():
            print(f"{key}. {label}")
        choice = prompt("请选择操作: ")
        if choice == "0":
            print("已退出。")
            return
        action = actions.get(choice)
        if not action:
            print("无效选项，请重试。")
            continue
        try:
            action[1]()
        except Exception as exc:
            print(f"操作失败: {exc}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="SCIMLexiconBridge CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    config_parser = sub.add_parser("config", help="设置默认备份目录")
    config_parser.add_argument("--backup-dir", required=True)
    config_parser.set_defaults(func=cmd_config)

    import_parser = sub.add_parser("import", help="导入外部词库到 macOS SCIM 动态词库")
    import_parser.add_argument("--input-format", required=True, help="imewlconverter 输入格式，如 scel/rime/qqpy/ggpy")
    import_parser.add_argument("--backup-dir", help="本次导入使用的备份目录")
    import_parser.add_argument("files", nargs="+")
    import_parser.set_defaults(func=cmd_import)

    backups_parser = sub.add_parser("list-backups", help="列出备份")
    backups_parser.add_argument("--backup-dir")
    backups_parser.set_defaults(func=cmd_list_backups)

    formats_parser = sub.add_parser("list-formats", help="列出 imewlconverter 支持的输入格式")
    formats_parser.set_defaults(func=cmd_list_formats)

    restore_parser = sub.add_parser("restore", help="从备份恢复")
    restore_parser.add_argument("--backup", required=True)
    restore_parser.set_defaults(func=cmd_restore)

    menu_parser = sub.add_parser("menu", help="启动交互式菜单")
    menu_parser.set_defaults(func=lambda args: run_menu())
    return parser


def main() -> None:
    parser = build_parser()
    import sys
    if len(sys.argv) == 1:
        run_menu()
        return
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

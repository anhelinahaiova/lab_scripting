"""Точка входу ЛР №2: команди demo та analyze."""

import argparse
import sys
from pathlib import Path

from labs.lab02 import task1, task2
from shared.student import GROUP_NAME, STUDENT_NAME, VARIANT_NUMBER

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


def build_parser() -> argparse.ArgumentParser:
    """Створює розбірник аргументів командного рядка."""
    parser = argparse.ArgumentParser(
        prog="python -m labs.lab02.main",
        description="ЛР №2: ООП-демонстрація та аудит правил фаєрвола.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("demo", help="демонстрація класів із завдання 1")

    analyze = commands.add_parser(
        "analyze", help="аудит правил фаєрвола (завдання 2, варіант 3)"
    )
    analyze.add_argument(
        "--rules-file",
        type=Path,
        default=task2.DEFAULT_RULES_FILE,
        help="JSON або CSV із правилами (за замовчуванням data_v03)",
    )
    analyze.add_argument(
        "--output",
        type=Path,
        default=task2.DEFAULT_OUTPUT,
        help="шлях до JSON-звіту",
    )
    analyze.add_argument(
        "--check-conflicts",
        action="store_true",
        help="шукати суперечливі правила ALLOW/DENY",
    )
    analyze.add_argument(
        "--log-level",
        type=str.upper,
        choices=LOG_LEVELS,
        default="INFO",
        help="рівень логування в консолі",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Запускає вибрану команду."""
    args = build_parser().parse_args(argv)
    print(f"{STUDENT_NAME}, група {GROUP_NAME}, варіант {VARIANT_NUMBER}")
    if args.command == "demo":
        task1.run_demo()
        return 0
    return task2.run_analysis(
        args.rules_file, args.output, args.check_conflicts, args.log_level
    )


if __name__ == "__main__":
    sys.exit(main())

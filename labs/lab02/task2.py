"""Завдання 2 (варіант 3): валідатор і аналізатор правил фаєрвола."""

import csv
import json
import logging
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

LOGGER = logging.getLogger("firewall_audit")

DATA_DIR = Path(__file__).parent / "data" / "data_v03"
DEFAULT_RULES_FILE = DATA_DIR / "firewall_rules.json"
DEFAULT_OUTPUT = DATA_DIR / "fw_audit_report.json"

OCTET = r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
IPV4 = rf"{OCTET}(?:\.{OCTET}){{3}}"
MASK = r"(?:3[0-2]|[12]?\d)"
ADDRESS_RE = re.compile(rf"{IPV4}(?:/{MASK})?")
PORT_RE = re.compile(r"\d{1,5}")

VALID_ACTIONS = ("ALLOW", "DENY")
ANY = "ANY"
OPEN_SOURCE = "0.0.0.0/0"
REQUIRED_FIELDS = ("source", "destination", "port", "action")


@dataclass(frozen=True)
class Rule:
    """Правило фаєрвола."""

    rule_id: int
    source: str
    destination: str
    port: str
    action: str

    def describe(self) -> str:
        """Короткий опис правила."""
        return f"{self.action} {self.source} -> {self.destination}:{self.port}"

    def to_dict(self) -> dict:
        """Словник у форматі вхідного файлу."""
        return {
            "id": self.rule_id,
            "source": self.source,
            "destination": self.destination,
            "port": self.port,
            "action": self.action,
        }


@dataclass
class AuditResult:
    """Результати аудиту."""

    total: int
    invalid_ip: list[tuple[Rule, str]]
    invalid_other: list[tuple[Rule, str]]
    duplicates: list[list[Rule]]
    conflicts: list[list[Rule]] | None
    high_risk: list[tuple[Rule, str]]
    cleaned: list[Rule]


def parse_rule(item: object, index: int) -> Rule:
    """Перетворює запис файлу на Rule."""
    if not isinstance(item, dict):
        raise TypeError(f"Запис №{index} не є об'єктом")
    missing = [name for name in REQUIRED_FIELDS if name not in item]
    if missing:
        raise ValueError(f"У записі №{index} немає полів: {missing}")
    try:
        rule_id = int(item.get("id", index))
    except (TypeError, ValueError) as error:
        raise ValueError(f"Некоректний id у записі №{index}") from error
    return Rule(
        rule_id=rule_id,
        source=str(item["source"]).strip(),
        destination=str(item["destination"]).strip(),
        port=str(item["port"]).strip(),
        action=str(item["action"]).strip().upper(),
    )


def load_rules(path: Path) -> list[Rule]:
    """Зчитує правила з JSON або CSV."""
    suffix = path.suffix.lower()
    if suffix == ".json":
        with path.open(encoding="utf-8") as file:
            raw = json.load(file)
    elif suffix == ".csv":
        with path.open(newline="", encoding="utf-8") as file:
            raw = list(csv.DictReader(file))
    else:
        raise ValueError(f"Непідтримуваний формат файлу: {suffix!r}")
    if not isinstance(raw, list):
        raise TypeError("Очікується список правил")
    return [parse_rule(item, number) for number, item in enumerate(raw, 1)]


def is_valid_address(value: str) -> bool:
    """IPv4-адреса, підмережа CIDR або ANY."""
    return value.upper() == ANY or ADDRESS_RE.fullmatch(value) is not None


def is_valid_port(value: str) -> bool:
    """Порт 1-65535 або ANY."""
    if value.upper() == ANY:
        return True
    return PORT_RE.fullmatch(value) is not None and 1 <= int(value) <= 65535


def validate_rule(rule: Rule) -> list[tuple[str, str]]:
    """Повертає список проблем (категорія, опис)."""
    problems = []
    if not is_valid_address(rule.source):
        problems.append(("ip", f"source {rule.source!r} is not valid"))
    if not is_valid_address(rule.destination):
        problems.append(("ip", f"destination {rule.destination!r} is not valid"))
    if not is_valid_port(rule.port):
        problems.append(("other", f"port {rule.port!r} is not valid"))
    if rule.action not in VALID_ACTIONS:
        problems.append(("other", f"action {rule.action!r} is not valid"))
    return problems


def _norm(value: str) -> str:
    return value.strip().upper()


def find_duplicates(rules: list[Rule]) -> list[list[Rule]]:
    """Групи правил із однаковими параметрами та дією."""
    groups: defaultdict[tuple, list[Rule]] = defaultdict(list)
    for rule in rules:
        key = tuple(
            _norm(part)
            for part in (rule.source, rule.destination, rule.port, rule.action)
        )
        groups[key].append(rule)
    return [group for group in groups.values() if len(group) > 1]


def find_conflicts(rules: list[Rule]) -> list[list[Rule]]:
    """Групи правил, де той самий трафік і дозволений, і заборонений."""
    groups: defaultdict[tuple, list[Rule]] = defaultdict(list)
    for rule in rules:
        key = tuple(_norm(part) for part in (rule.source, rule.destination, rule.port))
        groups[key].append(rule)
    return [
        group
        for group in groups.values()
        if {rule.action for rule in group} == set(VALID_ACTIONS)
    ]


def find_high_risk(rules: list[Rule]) -> list[tuple[Rule, str]]:
    """ALLOW для будь-якого порту або з будь-якого джерела."""
    found = []
    for rule in rules:
        if rule.action != "ALLOW":
            continue
        reasons = []
        if _norm(rule.port) == ANY:
            reasons.append("port ANY")
        if _norm(rule.source) in (OPEN_SOURCE, ANY):
            reasons.append(f"source {OPEN_SOURCE}")
        if reasons:
            found.append((rule, " and ".join(reasons)))
    return found


def remove_duplicates(rules: list[Rule]) -> list[Rule]:
    """Лишає перше правило з кожної групи дублікатів."""
    seen = set()
    cleaned = []
    for rule in rules:
        key = tuple(
            _norm(part)
            for part in (rule.source, rule.destination, rule.port, rule.action)
        )
        if key not in seen:
            seen.add(key)
            cleaned.append(rule)
    return cleaned


def analyze(rules: list[Rule], check_conflicts: bool) -> AuditResult:
    """Виконує повний аудит правил."""
    invalid_ip = []
    invalid_other = []
    valid = []
    for rule in rules:
        problems = validate_rule(rule)
        for kind, text in problems:
            target = invalid_ip if kind == "ip" else invalid_other
            target.append((rule, text))
        if not problems:
            valid.append(rule)
    return AuditResult(
        total=len(rules),
        invalid_ip=invalid_ip,
        invalid_other=invalid_other,
        duplicates=find_duplicates(valid),
        conflicts=find_conflicts(valid) if check_conflicts else None,
        high_risk=find_high_risk(valid),
        cleaned=remove_duplicates(valid),
    )


def _ids(rules: list[Rule]) -> str:
    return ", ".join(f"#{rule.rule_id}" for rule in rules)


def collect_findings(result: AuditResult) -> list[str]:
    """Текстові висновки аудиту."""
    lines = []
    for rule, text in result.invalid_ip + result.invalid_other:
        lines.append(f"[INVALID] Rule #{rule.rule_id}: {text}")
    for group in result.duplicates:
        first, others = group[0], group[1:]
        lines.append(
            f"[DUPLICATE] Rule {_ids(others)} duplicates Rule #{first.rule_id}"
            f" ({first.describe()})"
        )
    for group in result.conflicts or []:
        allowed = [rule for rule in group if rule.action == "ALLOW"]
        denied = [rule for rule in group if rule.action == "DENY"]
        lines.append(
            f"[CONFLICT] Rule {_ids(allowed)} ({allowed[0].describe()})"
            f" conflicts with Rule {_ids(denied)} ({denied[0].describe()})"
        )
    for rule, reason in result.high_risk:
        lines.append(f"[HIGH-RISK] Rule #{rule.rule_id}: {rule.describe()} ({reason})")
    return lines


def print_report(result: AuditResult) -> None:
    """Виводить звіт у консоль."""
    print("\n=== Firewall Configuration Audit Report ===")
    print(f"Total Rules        : {result.total}")
    print(f"Invalid IP Formats : {len(result.invalid_ip)}")
    print(f"Other Invalid Data : {len(result.invalid_other)}")
    if result.conflicts is None:
        print("Conflicting Rules  : not checked (use --check-conflicts)")
    else:
        print(f"Conflicting Rules  : {len(result.conflicts)} conflicts found")
    print(f"Duplicate Rules    : {len(result.duplicates)} duplicates found")
    print(f"High-Risk Rules    : {len(result.high_risk)} dangerous ALLOW rules")
    print("\n=== Critical Findings ===")
    findings = collect_findings(result)
    for line in findings or ["No findings."]:
        print(line)
    print(f"\nCleaned rule set   : {len(result.cleaned)} of {result.total}")


def build_report(result: AuditResult) -> dict:
    """Структура JSON-звіту."""
    return {
        "summary": {
            "total_rules": result.total,
            "invalid_ip_formats": len(result.invalid_ip),
            "other_invalid_data": len(result.invalid_other),
            "conflict_groups": (
                None if result.conflicts is None else len(result.conflicts)
            ),
            "duplicate_groups": len(result.duplicates),
            "high_risk_rules": len(result.high_risk),
            "cleaned_rules": len(result.cleaned),
        },
        "findings": collect_findings(result),
        "cleaned_rules": [rule.to_dict() for rule in result.cleaned],
    }


def setup_logging(level_name: str, log_file: Path | None) -> None:
    """Налаштовує консольний і файловий журнали."""
    LOGGER.handlers.clear()
    LOGGER.setLevel(logging.DEBUG)
    LOGGER.propagate = False

    console = logging.StreamHandler(sys.stdout)
    console.setLevel(getattr(logging, level_name))
    console.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
    console.addFilter(lambda record: not hasattr(record, "audit_only"))
    LOGGER.addHandler(console)

    if log_file is None:
        return
    try:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(log_file, encoding="utf-8")
    except OSError as error:
        LOGGER.warning("Журнал аудиту у файл вимкнено: %s", error)
        return
    handler.setLevel(logging.DEBUG)
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    LOGGER.addHandler(handler)


def run_analysis(
    rules_file: Path,
    output: Path,
    check_conflicts: bool,
    log_level: str,
) -> int:
    """Запускає аудит. Повертає код завершення."""
    setup_logging(log_level, output.with_name("firewall_audit.log"))
    LOGGER.info("Parsing firewall rules from %s...", rules_file)
    try:
        rules = load_rules(rules_file)
    except FileNotFoundError:
        LOGGER.error("Файл правил не знайдено: %s", rules_file)
        return 1
    except PermissionError:
        LOGGER.error("Немає прав на читання файлу: %s", rules_file)
        return 1
    except OSError as error:
        LOGGER.error("Помилка читання файлу: %s", error)
        return 1
    except (ValueError, TypeError) as error:
        LOGGER.error("Некоректний вміст файлу правил: %s", error)
        return 1

    LOGGER.info(
        "Total rules parsed: %d. Validating IP syntax and rule logic...",
        len(rules),
    )
    result = analyze(rules, check_conflicts)
    print_report(result)
    for line in collect_findings(result):
        LOGGER.warning(line, extra={"audit_only": True})

    cleaned_file = output.with_name(f"{output.stem}_cleaned.json")
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        report = build_report(result)
        with output.open("w", encoding="utf-8") as file:
            json.dump(report, file, ensure_ascii=False, indent=2)
        with cleaned_file.open("w", encoding="utf-8") as file:
            json.dump(report["cleaned_rules"], file, indent=2)
    except OSError as error:
        LOGGER.error("Не вдалося зберегти звіт: %s", error)
        return 1
    LOGGER.info("Security report successfully exported to %s", output)
    LOGGER.info("Cleaned rule list saved to %s", cleaned_file)
    return 0

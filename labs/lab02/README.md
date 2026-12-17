# Лабораторна робота №2: консольні утиліти для кібербезпеки

**Студентка:** Гайова Ангеліна Василівна, група КБ-22з
**Варіант 3:** Валідатор та аналізатор конфігурацій правил фаєрвола.

## Встановлення залежностей

З кореня репозиторію, в активованому середовищі `.venv`:

```
pip install -r requirements.txt
```

## Структура

```
labs/lab02/
├── __init__.py
├── main.py      # команди demo та analyze
├── task1.py     # класи User, Admin, Session, AuditLog, UserAccount
├── task2.py     # аудит правил фаєрвола
├── README.md
└── data/
    └── data_v03/
        └── firewall_rules.json   # вхідні дані з lab2_data.zip
```

## Вхідні дані

Файл `data/data_v03/firewall_rules.json` (14 правил). Кожне правило має
поля `id`, `source`, `destination`, `port`, `action`. Програма також
приймає `.csv` з такими самими назвами колонок.

## Запуск

Демонстрація Завдання 1:

```
python -m labs.lab02.main demo
```

Аудит правил фаєрвола (Завдання 2):

```
python -m labs.lab02.main analyze
python -m labs.lab02.main analyze --check-conflicts --log-level DEBUG
python -m labs.lab02.main analyze --rules-file labs/lab02/data/data_v03/firewall_rules.json --output labs/lab02/data/data_v03/fw_audit_report.json --check-conflicts
```

## Параметри `analyze`

| Параметр | Опис |
|----------|------|
| `--rules-file` | шлях до JSON/CSV із правилами (за замовчуванням файл з `data_v03`) |
| `--output` | шлях до JSON-звіту (за замовчуванням `fw_audit_report.json` у `data_v03`) |
| `--check-conflicts` | прапорець: шукати суперечливі правила ALLOW/DENY |
| `--log-level` | рівень логування в консолі: DEBUG, INFO, WARNING, ERROR, CRITICAL |

## Результати

- `--output`: JSON-звіт (підсумок, знахідки, очищений список);
- `<output>_cleaned.json`: очищений список правил (без некоректних
  правил і дублікатів; суперечливі та небезпечні правила лишаються,
  бо потребують рішення адміністратора);
- `firewall_audit.log` поруч зі звітом: повний журнал аудиту.

## Що перевіряє аудит

1. Коректність IPv4-адрес, масок CIDR (0-32), портів (1-65535 або ANY)
   і дії (ALLOW/DENY) за допомогою `re`.
2. Дублікати: однакові джерело, призначення, порт і дія.
3. Суперечності: однаковий трафік одночасно дозволений і заборонений
   (`collections.defaultdict`).
4. Небезпечні правила: ALLOW для порту ANY або джерела `0.0.0.0/0`.

## Поведінка при помилках

Утиліта не показує traceback користувачу. Вона пише повідомлення
`[ERROR]` і завершується з кодом 1, якщо файл не знайдено, немає прав,
JSON пошкоджений або в записі бракує полів. Некоректні аргументи
командного рядка (наприклад, невідомий `--log-level`) обробляє
`argparse` із кодом 2.
"""Завдання 2: багаторівнева система контролю доступу (варіант 3)."""

from shared.student import STUDENT_NAME, VARIANT_NUMBER

USERS = {
    "security_chief": {
        "role": "security_officer",
        "clearance": 4,
        "department": "Security",
        "active": True,
    },
    "network_admin": {
        "role": "network_admin",
        "clearance": 3,
        "department": "Network",
        "active": True,
    },
    "help_desk": {
        "role": "support",
        "clearance": 1,
        "department": "Support",
        "active": True,
    },
    "auditor_ext": {
        "role": "auditor",
        "clearance": 3,
        "department": "Audit",
        "active": True,
    },
    "temp_worker": {
        "role": "temporary",
        "clearance": 1,
        "department": "Temp",
        "active": False,
    },
}
RESOURCES = [
    ("incident_reports", 4),
    ("network_topology", 3),
    ("user_manual", 1),
    ("vulnerability_scans", 3),
    ("root_access", 4),
    ("help_tickets", 1),
    ("penetration_tests", 4),
    ("firewall_rules", 3),
    ("software_licenses", 2),
    ("faq_docs", 1),
]
SECURITY_LEVELS = ("Unrestricted", "Limited", "Sensitive", "Classified")
BLOCKED_USERS = {"temp_worker", "fired_employee", "compromised_acc"}

# Додаткові імена для демонстрації відмов (немає в словнику USERS).
EXTRA_USERS = ("fired_employee", "ghost_user")


def print_resources(resources, security_levels):
    """Виводить ресурси з текстовою назвою рівня безпеки."""
    print("Ресурси системи:")
    for name, level in resources:
        print(f"  {name:<22}{security_levels[level - 1]}")


def check_access(username, resource_level):
    """Повертає (дозволено, причина відмови)."""
    user = USERS.get(username)
    if user is None:
        return False, "User not found"
    if username in BLOCKED_USERS:
        return False, "User is blocked"
    if not user["active"]:
        return False, "Account inactive"
    if user["clearance"] >= resource_level:
        return True, ""
    return False, "Insufficient clearance"


def run():
    """Запускає завдання 2."""
    print(f"Завдання 2. {STUDENT_NAME}, варіант {VARIANT_NUMBER}")
    print_resources(RESOURCES, SECURITY_LEVELS)
    print()
    for username in list(USERS) + list(EXTRA_USERS):
        for resource_name, level in RESOURCES:
            allowed, reason = check_access(username, level)
            if allowed:
                verdict = "ALLOW"
            else:
                verdict = f"DENY ({reason})"
            print(f"user={username} resource={resource_name} -> {verdict}")


if __name__ == "__main__":
    run()

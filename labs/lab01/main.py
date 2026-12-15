from labs.lab01 import task1, task2, task3
from shared.student import GROUP_NAME, STUDENT_NAME, VARIANT_NUMBER


def main():
    """Послідовно запускає всі завдання."""
    print(f"{STUDENT_NAME}, група {GROUP_NAME}, варіант {VARIANT_NUMBER}")
    print("=" * 60)
    task1.run()
    print("=" * 60)
    task2.run()
    print("=" * 60)
    task3.main()


if __name__ == "__main__":
    main()

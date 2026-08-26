"""
Дымовой тест генератора: собирает все 3 детали и проверяет,
что каждая — валидное тело с положительным объёмом.

Запуск:
    python test_generate_tee.py
"""

from __future__ import annotations

import generate_tee as gt

PARTS = {
    "tee_lower_d32": gt.build_lower,
    "tee_upper_d63": gt.build_upper,
    "tee_branch_d20": gt.build_branch,
}


def main() -> None:
    for name, build in PARTS.items():
        print(f"Building {name}...")
        solid = build()
        assert solid is not None, f"{name}: build() returned None"
        assert solid.volume > 0, f"{name}: expected positive volume, got {solid.volume}"
        print(f"  OK, volume = {solid.volume:.1f} mm^3")
    print("All parts OK.")


if __name__ == "__main__":
    main()

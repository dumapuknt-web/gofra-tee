"""
Разборный тройник под гофру (гофра вставляется внутрь раструбов).

3 детали для FDM:
  1) tee_lower_d32  — низ Ø32 + конус + мужская гильза
  2) tee_upper_d63  — верх Ø63 + порт отвода + женская гильза
  3) tee_branch_d20 — боковой патрубок Ø20

Стыки: центрирующая гильза + фланец под винты M3.
"""

from __future__ import annotations

import math
from pathlib import Path

from build123d import (
    Align,
    Axis,
    BuildLine,
    BuildPart,
    BuildSketch,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Plane,
    PolarLocations,
    Polyline,
    Pos,
    Rot,
    export_step,
    export_stl,
    make_face,
    revolve,
)

# --- Габариты по эскизу (мм) ---
HEIGHT = 200.0
ID_TOP = 63.0
ID_BOT = 32.0
ID_SIDE = 20.0
BRANCH_LEN = 100.0  # от наружной стенки основного корпуса до торца отвода
WALL = 3.0

SOCKET_DEPTH = 30.0
STOP_INSET = 26.0
STOP_RADIAL = 2.0
GRIP_RIB_H = 1.0
GRIP_RIB_T = 1.2

SPLIT_Z = 100.0
JOINT_OVERLAP = 16.0
FIT_GAP = 0.35
FLANGE_EXTRA = 8.0
FLANGE_T = 3.0
BRANCH_Z = 155.0
BRANCH_JOINT = 14.0
BOSS_EXTRA = 6.0  # вылет бобышки от стенки корпуса; труба = BRANCH_LEN - BOSS_EXTRA

SCREW_CLEAR = 3.4
N_SCREWS_MAIN = 4
N_SCREWS_BRANCH = 3

OUT = Path(__file__).resolve().parent


def r_inner(z: float) -> float:
    r0, r1 = ID_BOT / 2.0, ID_TOP / 2.0
    if z <= 35.0:
        return r0
    if z >= 160.0:
        return r1
    if z <= 110.0:
        t = (z - 35.0) / 75.0
        return r0 + (28.0 - r0) * t
    t = (z - 110.0) / 50.0
    return 28.0 + (r1 - 28.0) * t


def r_outer(z: float) -> float:
    return r_inner(z) + WALL


def add_grip_rings(z_end: float, toward_positive_z: bool, id_nom: float) -> None:
    """Упор и два кольца-зацепа внутри раструба (вызов внутри BuildPart)."""
    sign = 1.0 if toward_positive_z else -1.0
    z_align = Align.MIN if toward_positive_z else Align.MAX
    for inset, depth, thick in (
        (STOP_INSET, STOP_RADIAL, GRIP_RIB_T),
        (10.0, GRIP_RIB_H, GRIP_RIB_T * 0.7),
        (18.0, GRIP_RIB_H, GRIP_RIB_T * 0.7),
    ):
        z = z_end + sign * inset
        with Locations((0, 0, z)):
            Cylinder(
                radius=id_nom / 2.0,
                height=thick,
                align=(Align.CENTER, Align.CENTER, z_align),
            )
            Cylinder(
                radius=id_nom / 2.0 - depth,
                height=thick + 0.05,
                align=(Align.CENTER, Align.CENTER, z_align),
                mode=Mode.SUBTRACT,
            )


def build_lower():
    z0 = 0.0
    z_top = SPLIT_Z + JOINT_OVERLAP
    r_male = r_outer(SPLIT_Z) - WALL * 0.55

    def ri(z: float) -> float:
        return r_inner(min(z, SPLIT_Z))

    def ro(z: float) -> float:
        return r_outer(z) if z <= SPLIT_Z else r_male

    with BuildPart() as part:
        with BuildSketch(Plane.XZ):
            zs = [z0 + (z_top - z0) * i / 48 for i in range(49)]
            outer = [(ro(z), z) for z in zs]
            inner = [(ri(z), z) for z in reversed(zs)]
            with BuildLine():
                Polyline(*(outer + inner + [outer[0]]))
            make_face()
        revolve(axis=Axis.Z)

        fl_r = r_outer(SPLIT_Z) + FLANGE_EXTRA
        with Locations((0, 0, SPLIT_Z - FLANGE_T)):
            Cylinder(radius=fl_r, height=FLANGE_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((0, 0, SPLIT_Z - FLANGE_T - 0.05)):
            Cylinder(
                radius=r_inner(SPLIT_Z),
                height=FLANGE_T + 0.2,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        bolt_r = (r_outer(SPLIT_Z) + fl_r) / 2.0
        with PolarLocations(radius=bolt_r, count=N_SCREWS_MAIN):
            with Locations((0, 0, SPLIT_Z - FLANGE_T - 0.05)):
                Cylinder(
                    radius=SCREW_CLEAR / 2.0,
                    height=FLANGE_T + 0.2,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

        add_grip_rings(0.0, toward_positive_z=True, id_nom=ID_BOT)

    return part.part


def build_upper():
    z0, z1 = SPLIT_Z, HEIGHT
    r_male = r_outer(SPLIT_Z) - WALL * 0.55
    r_female = r_male + FIT_GAP
    r_main = r_outer(BRANCH_Z)
    port_face_x = -(r_main + BOSS_EXTRA)
    boss_len = abs(port_face_x) + 1.0

    def ri(z: float) -> float:
        if z <= SPLIT_Z + JOINT_OVERLAP:
            return max(r_inner(SPLIT_Z), r_female)
        return r_inner(z)

    def ro(z: float) -> float:
        return max(r_outer(z), r_female + WALL * 0.9)

    with BuildPart() as part:
        with BuildSketch(Plane.XZ):
            zs = [z0 + (z1 - z0) * i / 48 for i in range(49)]
            outer = [(ro(z), z) for z in zs]
            inner = [(ri(z), z) for z in reversed(zs)]
            with BuildLine():
                Polyline(*(outer + inner + [outer[0]]))
            make_face()
        revolve(axis=Axis.Z)

        fl_r = r_outer(SPLIT_Z) + FLANGE_EXTRA
        with Locations((0, 0, SPLIT_Z)):
            Cylinder(radius=fl_r, height=FLANGE_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((0, 0, SPLIT_Z - 0.05)):
            Cylinder(
                radius=r_female,
                height=JOINT_OVERLAP + FLANGE_T + 0.2,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        bolt_r = (r_outer(SPLIT_Z) + fl_r) / 2.0
        with PolarLocations(radius=bolt_r, count=N_SCREWS_MAIN):
            with Locations((0, 0, SPLIT_Z - 0.05)):
                Cylinder(
                    radius=SCREW_CLEAR / 2.0,
                    height=FLANGE_T + 0.2,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

        # Бобышка порта отвода (−X)
        with Locations(Pos(0, 0, BRANCH_Z) * Rot(Y=-90)):
            Cylinder(
                radius=ID_SIDE / 2.0 + WALL + 2.5,
                height=boss_len,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
            Cylinder(
                radius=ID_SIDE / 2.0 + WALL + FIT_GAP,
                height=BRANCH_JOINT + 1.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
            Cylinder(
                radius=ID_SIDE / 2.0,
                height=boss_len + r_main + 4.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        screw_circle = ID_SIDE / 2.0 + WALL + 1.2
        for i in range(N_SCREWS_BRANCH):
            ang = math.radians(90.0 + i * (360.0 / N_SCREWS_BRANCH))
            yy = screw_circle * math.sin(ang)
            zz = BRANCH_Z + screw_circle * math.cos(ang)
            with Locations(Pos(port_face_x - 0.1, yy, zz) * Rot(Y=-90)):
                Cylinder(
                    radius=SCREW_CLEAR / 2.0,
                    height=8.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

        add_grip_rings(HEIGHT, toward_positive_z=False, id_nom=ID_TOP)

    return part.part


def build_branch():
    r_main = r_outer(BRANCH_Z)
    port_face_x = -(r_main + BOSS_EXTRA)
    tip_x = port_face_x + BRANCH_JOINT
    male_r = ID_SIDE / 2.0 + WALL
    tube_len = BRANCH_LEN - BOSS_EXTRA  # торец на расстоянии BRANCH_LEN от стенки корпуса
    if tube_len < FLANGE_T + 20.0:
        raise ValueError("BRANCH_LEN слишком мал относительно BOSS_EXTRA")

    with BuildPart() as part:
        # local +Z → world −X; local 0 = кончик шипа (глубже в корпус)
        with Locations(Pos(tip_x, 0, BRANCH_Z) * Rot(Y=-90)):
            Cylinder(
                radius=male_r,
                height=BRANCH_JOINT,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
            with Locations((0, 0, BRANCH_JOINT)):
                Cylinder(
                    radius=male_r + 4.0,
                    height=FLANGE_T,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )
            with Locations((0, 0, BRANCH_JOINT + FLANGE_T)):
                Cylinder(
                    radius=ID_SIDE / 2.0 + WALL,
                    height=tube_len - FLANGE_T,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )
            Cylinder(
                radius=ID_SIDE / 2.0,
                height=BRANCH_JOINT + tube_len + 0.2,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
            with Locations((0, 0, BRANCH_JOINT)):
                with PolarLocations(radius=ID_SIDE / 2.0 + WALL + 1.2, count=N_SCREWS_BRANCH):
                    Cylinder(
                        radius=SCREW_CLEAR / 2.0,
                        height=FLANGE_T + 0.2,
                        align=(Align.CENTER, Align.CENTER, Align.MIN),
                        mode=Mode.SUBTRACT,
                    )

            open_z = BRANCH_JOINT + tube_len
            for inset, depth, thick in (
                (STOP_INSET, STOP_RADIAL, GRIP_RIB_T),
                (10.0, GRIP_RIB_H, GRIP_RIB_T * 0.7),
                (18.0, GRIP_RIB_H, GRIP_RIB_T * 0.7),
            ):
                with Locations((0, 0, open_z - inset)):
                    Cylinder(
                        radius=ID_SIDE / 2.0,
                        height=thick,
                        align=(Align.CENTER, Align.CENTER, Align.MAX),
                    )
                    Cylinder(
                        radius=ID_SIDE / 2.0 - depth,
                        height=thick + 0.05,
                        align=(Align.CENTER, Align.CENTER, Align.MAX),
                        mode=Mode.SUBTRACT,
                    )

    return part.part


def main() -> None:
    stl_dir = OUT / "stl"
    step_dir = OUT / "step"
    stl_dir.mkdir(exist_ok=True)
    step_dir.mkdir(exist_ok=True)

    print("Building lower...")
    lower = build_lower()
    print("Building upper...")
    upper = build_upper()
    print("Building branch...")
    branch = build_branch()

    parts = {
        "tee_lower_d32": lower,
        "tee_upper_d63": upper,
        "tee_branch_d20": branch,
    }

    for name, solid in parts.items():
        print(f"  export {name}")
        export_stl(solid, str(stl_dir / f"{name}.stl"))
        export_step(solid, str(step_dir / f"{name}.step"))

    # Сборка после экспорта отдельных деталей (Compound не должен владеть ими раньше)
    assembly = Compound(children=[build_lower(), build_upper(), build_branch()])
    export_stl(assembly, str(stl_dir / "tee_assembly.stl"))
    export_step(assembly, str(step_dir / "tee_assembly.step"))
    print("Done.")
    print(f"STL:  {stl_dir}")
    print(f"STEP: {step_dir}")


if __name__ == "__main__":
    main()

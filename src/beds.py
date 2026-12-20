"""The hospital's bed list. Change numbers here if your hospital changes."""
from dataclasses import dataclass

NICU = "NICU"
PAEDS = "PAEDS WARD"
HDU = "HDU"
SURG_M = "SURGICAL WARD MALE"
SURG_F = "SURGICAL WARD FEMALE"
EXEC = "EXECUTIVE ROOMS"
PVT = "PRIVATE ROOMS"
SEMI = "SEMI-PRIVATE ROOMS"
GENERAL = "GENERAL WARD (RABIA BASRI)"

DEPARTMENTS = [NICU, PAEDS, HDU, SURG_M, SURG_F, EXEC, PVT, SEMI, GENERAL]


@dataclass(frozen=True)
class Bed:
    bed_id: str      # unique code, e.g. "SEMI-301"
    department: str
    label: str       # what staff say, e.g. "Room 301"


def build_inventory() -> list[Bed]:
    beds: list[Bed] = []
    for n in range(1, 15):
        beds.append(Bed(f"NICU-{n:02d}", NICU, f"Incubator {n}"))
    for n in range(1, 15):
        beds.append(Bed(f"PEDS-{n:02d}", PAEDS, f"Bed {n}"))
    for n in range(1, 7):
        beds.append(Bed(f"HDU-{n:02d}", HDU, f"Bed {n}"))
    for n in range(1, 7):
        beds.append(Bed(f"SURGM-{n:02d}", SURG_M, f"Male bed {n}"))
    for n in range(1, 7):
        beds.append(Bed(f"SURGF-{n:02d}", SURG_F, f"Female bed {n}"))
    for room in (215, 216, 217, 218):
        beds.append(Bed(f"EXEC-{room}", EXEC, f"Room {room}"))
    for room in (304, 308):
        beds.append(Bed(f"PVT-{room}", PVT, f"Room {room}"))
    for room in range(301, 311):
        if room not in (304, 308):        # these two are private rooms
            beds.append(Bed(f"SEMI-{room}", SEMI, f"Room {room}"))
    for room in range(201, 215):
        beds.append(Bed(f"GEN-{room}", GENERAL, f"Bed {room}"))
    return beds

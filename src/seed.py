"""Creates hospital_beds.xlsx with random patients. Run: python -m src.seed"""
import random

from src.beds import (EXEC, GENERAL, HDU, NICU, PAEDS, SURG_F, SURG_M, build_inventory)
from src.excel_store import OCCUPIED, RESERVED, ExcelStore
from src.settings import get_settings

VACANT_COUNT = 40                      # beds left empty
RESERVED_IDS = ["EXEC-217", "EXEC-218"]  # the 2 reserved rooms (change if you like)

MALE = ["Ahmed Khan", "Bilal Hussain", "Usman Ali", "Hamza Sheikh", "Imran Qureshi", "Faisal Mehmood",
        "Kamran Siddiqui", "Zain Abbas", "Salman Raza", "Asad Memon", "Owais Baloch", "Danish Rizvi"]
FEMALE = ["Ayesha Noor", "Fatima Zahra", "Sana Malik", "Hira Baig", "Mariam Javed", "Nimra Ansari",
          "Zainab Farooq", "Rabia Aslam", "Saima Khatoon", "Iqra Shah", "Maham Tariq", "Sidra Latif"]
FAMILY = ["Khan", "Ali", "Hussain", "Sheikh", "Memon", "Baloch", "Siddiqui", "Qureshi"]

DIAG = {
    NICU: ["Prematurity", "Neonatal jaundice", "Respiratory distress", "Neonatal sepsis"],
    PAEDS: ["Gastroenteritis", "Pneumonia", "Dengue fever", "Asthma attack", "Febrile seizure"],
    HDU: ["Post-op monitoring", "Diabetic ketoacidosis", "Severe pneumonia", "Cardiac monitoring"],
    SURG_M: ["Appendectomy (post-op)", "Hernia repair", "Cholecystectomy", "Fracture fixation"],
    SURG_F: ["Cholecystectomy", "C-section (post-op)", "Hysterectomy", "Thyroidectomy"],
    "other": ["Hypertension", "Typhoid fever", "UTI", "Chest infection", "Dehydration", "Kidney stones"],
}


def make_patient(dept: str) -> dict:
    gender = "Male" if dept == SURG_M else "Female" if dept == SURG_F else random.choice(["Male", "Female"])
    first = random.choice(MALE if gender == "Male" else FEMALE).split()[0]
    name = f"{first} {random.choice(FAMILY)}"
    if dept == NICU:
        name, age = f"Baby of {name}", 0
    elif dept in (PAEDS,):
        age = random.randint(1, 14)
    else:
        age = random.randint(18, 80)
    diag = random.choice(DIAG.get(dept, DIAG["other"]))
    days = random.randint(0, 6)
    admitted = f"2026-12-{20 - days:02d} {random.randint(8, 22):02d}:{random.choice(['00', '15', '30', '45'])}"
    return {"status": OCCUPIED, "patient": name, "age": age, "gender": gender,
            "diagnosis": diag, "admitted": admitted}


def main() -> None:
    random.seed()  # different names every run
    beds = build_inventory()
    rows: dict[str, dict] = {}
    for bid in RESERVED_IDS:
        rows[bid] = {"status": RESERVED, "note": "Reserved"}
    free = [b for b in beds if b.bed_id not in rows]
    vacant_ids = {b.bed_id for b in random.sample(free, VACANT_COUNT)}
    for b in free:
        if b.bed_id not in vacant_ids:
            rows[b.bed_id] = make_patient(b.department)
    ExcelStore(get_settings().excel_path).create(rows)
    occupied = sum(1 for r in rows.values() if r["status"] == OCCUPIED)
    print(f"Created {get_settings().excel_path}: {len(beds)} beds | "
          f"{occupied} occupied | {VACANT_COUNT} vacant | {len(RESERVED_IDS)} reserved")


if __name__ == "__main__":
    main()

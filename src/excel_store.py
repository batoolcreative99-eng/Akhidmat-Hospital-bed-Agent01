"""The Excel file IS the database. Every admit/discharge edits it and saves."""
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from src.beds import DEPARTMENTS, SURG_F, SURG_M, build_inventory

HEADERS = ["Bed ID", "Department", "Bed / Room", "Status", "Patient Name",
           "Age", "Gender", "Diagnosis", "Admitted At", "Note"]
LOG_HEADERS = ["Time", "Action", "Patient", "Bed ID", "Note"]
COL = {h: i + 1 for i, h in enumerate(HEADERS)}

VACANT, OCCUPIED, RESERVED = "Vacant", "Occupied", "Reserved"
FILLS = {
    VACANT: PatternFill("solid", fgColor="C6EFCE"),    # green
    OCCUPIED: PatternFill("solid", fgColor="FFC7CE"),  # red
    RESERVED: PatternFill("solid", fgColor="FFEB9C"),  # yellow
}


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


class ExcelStore:
    def __init__(self, path: str):
        self.path = Path(path)

    # ---------- creating the file ----------
    def create(self, rows: dict[str, dict]) -> None:
        """rows = {bed_id: {status, patient, age, gender, diagnosis, admitted, note}}"""
        wb = Workbook()
        ws = wb.active
        ws.title = "Beds"
        ws.append(HEADERS)
        for bed in build_inventory():
            r = rows.get(bed.bed_id, {})
            ws.append([bed.bed_id, bed.department, bed.label, r.get("status", VACANT),
                       r.get("patient", ""), r.get("age", ""), r.get("gender", ""),
                       r.get("diagnosis", ""), r.get("admitted", ""), r.get("note", "")])
        wb.create_sheet("Log").append(LOG_HEADERS)
        wb.create_sheet("Summary")
        self._style_beds(ws)
        self._write_summary(wb)
        for name in ("Log",):
            self._style_header(wb[name], len(LOG_HEADERS))
        wb.save(self.path)

    # ---------- reading ----------
    def _open(self):
        if not self.path.exists():
            raise FileNotFoundError(f"{self.path} not found. Run: python -m src.seed")
        return load_workbook(self.path)

    def _rows(self, ws):
        for row in ws.iter_rows(min_row=2):
            if row[0].value:
                yield row

    def _row_dict(self, row) -> dict:
        return {h: row[i].value or "" for i, h in enumerate(HEADERS)}

    def summary(self) -> dict[str, dict[str, int]]:
        wb = self._open()
        out = {d: {VACANT: 0, OCCUPIED: 0, RESERVED: 0} for d in DEPARTMENTS}
        for row in self._rows(wb["Beds"]):
            d = self._row_dict(row)
            out[d["Department"]][d["Status"]] += 1
        return out

    def vacant(self, department: str | None = None) -> list[dict]:
        wb = self._open()
        found = []
        for row in self._rows(wb["Beds"]):
            d = self._row_dict(row)
            if d["Status"] == VACANT and (not department or department.lower() in d["Department"].lower()):
                found.append(d)
        return found

    def all_beds(self) -> list[dict]:
        wb = self._open()
        return [self._row_dict(r) for r in self._rows(wb["Beds"])]

    def log(self) -> list[list]:
        wb = self._open()
        rows = [[c.value for c in r] for r in wb["Log"].iter_rows(min_row=2)]
        return list(reversed(rows))  # newest first

    def find_patient(self, name: str) -> list[dict]:
        wb = self._open()
        return [self._row_dict(r) for r in self._rows(wb["Beds"])
                if r[COL["Status"] - 1].value == OCCUPIED
                and name.lower() in str(r[COL["Patient Name"] - 1].value).lower()]

    # ---------- changing ----------
    def _save(self, wb, action, patient, bed_id, note="") -> None:
        wb["Log"].append([_now(), action, patient, bed_id, note])
        self._style_beds(wb["Beds"])
        self._style_header(wb["Log"], len(LOG_HEADERS))
        self._write_summary(wb)
        try:
            wb.save(self.path)
        except PermissionError:
            raise PermissionError("The Excel file is open in Excel. Close it and try again.")

    def _get_bed_row(self, wb, bed_id: str):
        for row in self._rows(wb["Beds"]):
            if str(row[0].value).lower() == bed_id.lower():
                return row
        return None

    def admit(self, bed_id: str, patient: str, age: int, gender: str, diagnosis: str) -> str:
        wb = self._open()
        row = self._get_bed_row(wb, bed_id)
        if row is None:
            return f"ERROR: no bed with id '{bed_id}'."
        d = self._row_dict(row)
        if d["Status"] != VACANT:
            return f"ERROR: {d['Bed ID']} is {d['Status']}, not vacant."
        if d["Department"] == SURG_M and gender.lower() != "male":
            return "ERROR: the male surgical ward only takes male patients."
        if d["Department"] == SURG_F and gender.lower() != "female":
            return "ERROR: the female surgical ward only takes female patients."
        values = {"Status": OCCUPIED, "Patient Name": patient, "Age": age, "Gender": gender,
                  "Diagnosis": diagnosis, "Admitted At": _now(), "Note": ""}
        for h, v in values.items():
            row[COL[h] - 1].value = v
        self._save(wb, "ADMIT", patient, d["Bed ID"], diagnosis)
        return f"OK: {patient} admitted to {d['Department']} {d['Bed / Room']} ({d['Bed ID']})."

    def discharge(self, bed_id: str) -> str:
        wb = self._open()
        row = self._get_bed_row(wb, bed_id)
        if row is None:
            return f"ERROR: no bed with id '{bed_id}'."
        d = self._row_dict(row)
        if d["Status"] != OCCUPIED:
            return f"ERROR: {d['Bed ID']} is {d['Status']}, nobody to discharge."
        for h in ("Patient Name", "Age", "Gender", "Diagnosis", "Admitted At", "Note"):
            row[COL[h] - 1].value = ""
        row[COL["Status"] - 1].value = VACANT
        self._save(wb, "DISCHARGE", d["Patient Name"], d["Bed ID"], "bed now vacant")
        return f"OK: {d['Patient Name']} discharged from {d['Bed ID']}. Bed is now vacant."

    def set_reserved(self, bed_id: str, reserve: bool, note: str = "") -> str:
        wb = self._open()
        row = self._get_bed_row(wb, bed_id)
        if row is None:
            return f"ERROR: no bed with id '{bed_id}'."
        d = self._row_dict(row)
        if reserve:
            if d["Status"] != VACANT:
                return f"ERROR: {d['Bed ID']} is {d['Status']}; only vacant beds can be reserved."
            row[COL["Status"] - 1].value = RESERVED
            row[COL["Note"] - 1].value = note
            self._save(wb, "RESERVE", "", d["Bed ID"], note)
            return f"OK: {d['Bed ID']} reserved."
        if d["Status"] != RESERVED:
            return f"ERROR: {d['Bed ID']} is not reserved."
        row[COL["Status"] - 1].value = VACANT
        row[COL["Note"] - 1].value = ""
        self._save(wb, "UNRESERVE", "", d["Bed ID"])
        return f"OK: reservation on {d['Bed ID']} removed; bed is vacant."

    # ---------- looks ----------
    def _style_header(self, ws, ncols):
        for c in range(1, ncols + 1):
            cell = ws.cell(row=1, column=c)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E78")
            ws.column_dimensions[get_column_letter(c)].width = 22
        ws.freeze_panes = "A2"

    def _style_beds(self, ws):
        self._style_header(ws, len(HEADERS))
        ws.column_dimensions["H"].width = 32
        for row in ws.iter_rows(min_row=2):
            fill = FILLS.get(row[COL["Status"] - 1].value)
            for cell in row:
                if fill:
                    cell.fill = fill
                cell.alignment = Alignment(vertical="center")
        ws.auto_filter.ref = ws.dimensions

    def _write_summary(self, wb):
        ws = wb["Summary"]
        ws.delete_rows(1, ws.max_row)
        ws.append(["Department", "Total", "Occupied", "Vacant", "Reserved"])
        for i, dept in enumerate(DEPARTMENTS, start=2):
            ws.append([dept,
                       f'=COUNTIF(Beds!B:B,A{i})',
                       f'=COUNTIFS(Beds!B:B,A{i},Beds!D:D,"{OCCUPIED}")',
                       f'=COUNTIFS(Beds!B:B,A{i},Beds!D:D,"{VACANT}")',
                       f'=COUNTIFS(Beds!B:B,A{i},Beds!D:D,"{RESERVED}")'])
        last = len(DEPARTMENTS) + 1
        ws.append(["TOTAL"] + [f"=SUM({c}2:{c}{last})" for c in "BCDE"])
        self._style_header(ws, 5)
        ws.cell(row=last + 1, column=1).font = Font(bold=True)

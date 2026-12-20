"""Web interface. Run: streamlit run src/app.py"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # so "src." imports work

import pandas as pd
import streamlit as st

from src.agent import Deps, create_agent
from src.beds import DEPARTMENTS
from src.excel_store import OCCUPIED, RESERVED, VACANT, ExcelStore
from src.settings import get_settings

st.set_page_config(page_title="Hospital Bed Manager", page_icon="🏥", layout="wide")

COLORS = {VACANT: "#C6EFCE", OCCUPIED: "#FFC7CE", RESERVED: "#FFEB9C"}


# ---------- setup ----------
@st.cache_resource
def get_store() -> ExcelStore:
    path = Path("hospital_beds.xlsx")
    try:
        path = Path(get_settings().excel_path)
    except Exception:
        pass
    return ExcelStore(str(path))


def get_agent():
    """Returns the AI agent, or None when no API key is configured."""
    if "agent" not in st.session_state:
        try:
            st.session_state.agent = create_agent(get_settings())
        except Exception:
            st.session_state.agent = None
    return st.session_state.agent


store = get_store()
if not store.path.exists():
    st.error("hospital_beds.xlsx not found. Run `python -m src.seed` in the terminal first.")
    st.stop()

try:
    beds = store.all_beds()
except PermissionError:
    st.error("The Excel file is open in Excel. Close it and refresh this page.")
    st.stop()

# ---------- header + metrics ----------
st.title("🏥 Hospital Bed Manager")
total = len(beds)
occ = sum(b["Status"] == OCCUPIED for b in beds)
vac = sum(b["Status"] == VACANT for b in beds)
res = sum(b["Status"] == RESERVED for b in beds)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total beds", total)
c2.metric("Occupied", occ)
c3.metric("Vacant", vac)
c4.metric("Reserved", res)
st.progress(occ / total, text=f"Occupancy {occ / total:.0%}")

tab_board, tab_manage, tab_ai, tab_log = st.tabs(
    ["🛏️ Bed board", "➕ Admit / Discharge", "🤖 AI assistant", "📜 Log"])

# ---------- tab 1: bed board ----------
with tab_board:
    st.caption("🟩 Vacant   🟥 Occupied   🟨 Reserved")
    for dept in DEPARTMENTS:
        dbeds = [b for b in beds if b["Department"] == dept]
        n_vac = sum(b["Status"] == VACANT for b in dbeds)
        st.subheader(f"{dept}  ·  {n_vac}/{len(dbeds)} vacant")
        cols = st.columns(7)
        for i, b in enumerate(dbeds):
            who = b["Patient Name"] or ("Reserved" if b["Status"] == RESERVED else "Vacant")
            sub = f"{b['Age']}y {b['Gender']}<br>{b['Diagnosis']}" if b["Status"] == OCCUPIED else "&nbsp;<br>&nbsp;"
            cols[i % 7].markdown(
                f"<div style='background:{COLORS[b['Status']]};color:#222;padding:8px;border-radius:8px;"
                f"margin-bottom:8px;font-size:12px;min-height:84px'>"
                f"<b>{b['Bed / Room']}</b><br>{who}<br><small>{sub}</small></div>",
                unsafe_allow_html=True)

# ---------- tab 2: forms ----------
with tab_manage:
    left, right = st.columns(2)
    with left:
        st.subheader("Admit a patient")
        dept = st.selectbox("Department", DEPARTMENTS, key="adm_dept")
        free = store.vacant(dept)
        if not free:
            st.warning("No vacant beds in this department.")
        else:
            with st.form("admit_form", clear_on_submit=True):
                bed = st.selectbox("Bed", [f"{b['Bed ID']} - {b['Bed / Room']}" for b in free])
                name = st.text_input("Patient name")
                age = st.number_input("Age", 0, 120, 30)
                gender = st.selectbox("Gender", ["Male", "Female"])
                diag = st.text_input("Diagnosis")
                if st.form_submit_button("Admit", type="primary"):
                    if not name.strip():
                        st.error("Enter the patient's name.")
                    else:
                        msg = store.admit(bed.split(" - ")[0], name.strip(), int(age), gender, diag.strip())
                        (st.success if msg.startswith("OK") else st.error)(msg)
    with right:
        st.subheader("Discharge a patient")
        occupied = [b for b in beds if b["Status"] == OCCUPIED]
        pick = st.selectbox("Patient", [f"{b['Patient Name']}  ({b['Bed ID']})" for b in occupied])
        if st.button("Discharge", type="primary"):
            bed_id = pick.rsplit("(", 1)[1].rstrip(")")
            msg = store.discharge(bed_id)
            (st.success if msg.startswith("OK") else st.error)(msg)
        st.subheader("Reserve / release a bed")
        rb = st.selectbox("Bed", [b["Bed ID"] for b in beds if b["Status"] in (VACANT, RESERVED)])
        note = st.text_input("Note (optional)")
        r1, r2 = st.columns(2)
        if r1.button("Reserve"):
            msg = store.set_reserved(rb, True, note)
            (st.success if msg.startswith("OK") else st.error)(msg)
        if r2.button("Release"):
            msg = store.set_reserved(rb, False)
            (st.success if msg.startswith("OK") else st.error)(msg)
    st.info("After a change, press **R** or the refresh button to update the Bed board.")
    st.button("🔄 Refresh")

# ---------- tab 3: AI chat ----------
with tab_ai:
    agent = get_agent()
    if agent is None:
        st.warning("AI is off: add your LLM_API_KEY to the .env file and restart. The other tabs still work.")
    else:
        st.session_state.setdefault("chat", [])
        st.session_state.setdefault("history", [])
        for role, text in st.session_state.chat:
            st.chat_message(role).write(text)
        if prompt := st.chat_input("e.g. Admit Sana Malik, 29, female, appendicitis, female surgical ward"):
            st.chat_message("user").write(prompt)
            with st.spinner("Thinking..."):
                try:
                    result = asyncio.run(agent.run(
                        prompt, deps=Deps(store=store), message_history=st.session_state.history))
                    st.session_state.history = result.all_messages()
                    answer = result.output
                except Exception as e:
                    answer = f"Error: {e}"
            st.session_state.chat += [("user", prompt), ("assistant", answer)]
            st.chat_message("assistant").write(answer)
            st.caption("Press R to refresh the Bed board.")
        if st.button("Clear chat"):
            st.session_state.chat, st.session_state.history = [], []
            st.rerun()

# ---------- tab 4: log + download ----------
with tab_log:
    log = store.log()
    st.dataframe(pd.DataFrame(log, columns=["Time", "Action", "Patient", "Bed ID", "Note"]),
                 width="stretch", hide_index=True)
    with open(store.path, "rb") as f:
        st.download_button("⬇️ Download Excel file", f.read(), file_name="hospital_beds.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

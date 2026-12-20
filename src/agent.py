"""The AI agent. The LLM reads the nurse's message and calls one of the tools below."""
from dataclasses import dataclass

from pydantic_ai import Agent, RunContext
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from src.excel_store import ExcelStore
from src.settings import Settings

SYSTEM_PROMPT = """You are the bed management assistant of a hospital.
You help staff admit patients, discharge patients, and check bed availability.
Rules:
- NEVER invent bed numbers or patient names. Always use the tools; the Excel file is the truth.
- To admit, you need: patient name, age, gender, diagnosis, and either a department or a bed id.
  If something is missing, ask for it in one short question.
- If the user does not give a bed id, call list_vacant_beds first and pick the first suitable bed.
- Surgical wards are separated by gender. NICU is for newborns, Paeds ward for children.
- Be short and clear. After a change, say exactly what happened (patient, bed, department).
"""


@dataclass
class Deps:
    store: ExcelStore


def create_agent(settings: Settings) -> Agent[Deps]:
    model = OpenAIChatModel(
        settings.llm_model,
        provider=OpenAIProvider(base_url=settings.llm_base_url, api_key=settings.llm_api_key),
    )
    agent = Agent(model, deps_type=Deps, instructions=SYSTEM_PROMPT)

    @agent.tool
    def bed_status(ctx: RunContext[Deps]) -> str:
        """Show how many beds are occupied, vacant and reserved in each department."""
        lines = []
        for dept, c in ctx.deps.store.summary().items():
            lines.append(f"{dept}: {c['Occupied']} occupied, {c['Vacant']} vacant, {c['Reserved']} reserved")
        return "\n".join(lines)

    @agent.tool
    def list_vacant_beds(ctx: RunContext[Deps], department: str = "") -> str:
        """List vacant beds. Optional department filter, e.g. 'NICU', 'HDU', 'semi', 'general', 'executive'."""
        beds = ctx.deps.store.vacant(department or None)
        if not beds:
            return "No vacant beds found."
        return "\n".join(f"{b['Bed ID']} | {b['Department']} | {b['Bed / Room']}" for b in beds)

    @agent.tool
    def admit_patient(ctx: RunContext[Deps], bed_id: str, patient_name: str, age: int,
                      gender: str, diagnosis: str) -> str:
        """Admit a patient to a specific VACANT bed id (e.g. 'SEMI-301'). Updates the Excel sheet."""
        try:
            return ctx.deps.store.admit(bed_id, patient_name, age, gender, diagnosis)
        except PermissionError as e:
            return f"ERROR: {e}"

    @agent.tool
    def find_patient(ctx: RunContext[Deps], name: str) -> str:
        """Find an admitted patient by (part of) their name and return their bed id."""
        hits = ctx.deps.store.find_patient(name)
        if not hits:
            return "No admitted patient with that name."
        return "\n".join(f"{h['Patient Name']} | {h['Bed ID']} | {h['Department']} | {h['Diagnosis']}" for h in hits)

    @agent.tool
    def discharge_patient(ctx: RunContext[Deps], bed_id: str) -> str:
        """Discharge the patient in this bed id. Use find_patient first if you only know the name."""
        try:
            return ctx.deps.store.discharge(bed_id)
        except PermissionError as e:
            return f"ERROR: {e}"

    @agent.tool
    def reserve_bed(ctx: RunContext[Deps], bed_id: str, reserve: bool = True, note: str = "") -> str:
        """Reserve a vacant bed (reserve=True) or remove a reservation (reserve=False)."""
        try:
            return ctx.deps.store.set_reserved(bed_id, reserve, note)
        except PermissionError as e:
            return f"ERROR: {e}"

    return agent

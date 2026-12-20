# Hospital Bed Management Agent

An AI assistant that manages hospital bed status. Type in plain English, and the agent updates an **Excel sheet**:

- "Admit Ahmed Khan, 45, male, chest infection, to a semi-private room" -> bed turns red in Excel
- "Discharge Ahmed Khan" -> bed turns green again
- "How many beds are vacant in HDU?" -> instant answer

It runs on a normal laptop. No GPU needed.

- **LLM:** `gpt-oss-20b` through any OpenAI-compatible API (Groq, OpenRouter, or Ollama on your own PC)
- **Database:** one Excel file (`hospital_beds.xlsx`), written with `openpyxl`
- **Agent framework:** Pydantic AI (tool calling and conversation memory)
- **Terminal UI:** Rich
- **Web UI:** Streamlit (bed board, forms, AI chat, log)

## Table of contents
1. [Hospital layout](#1-hospital-layout)
2. [How it works](#2-how-it-works)
   - [Web interface](#web-interface-streamlit)
3. [Step-by-step setup in VS Code](#3-step-by-step-setup-in-vs-code)
4. [Using it](#4-using-it)
5. [Project structure](#5-project-structure)
6. [Code walkthrough](#6-code-walkthrough)
7. [Configuration](#7-configuration)
8. [Design decisions](#8-design-decisions-and-trade-offs)
9. [Troubleshooting](#9-troubleshooting)
10. [Exercises](#10-exercises)
11. [Glossary](#11-glossary)

## 1. Hospital layout

| Department | Beds | Bed IDs |
|---|---|---|
| NICU (incubators) | 14 | NICU-01 ... NICU-14 |
| Paeds Ward | 14 | PEDS-01 ... PEDS-14 |
| HDU | 6 | HDU-01 ... HDU-06 |
| Surgical Ward Male | 6 | SURGM-01 ... SURGM-06 |
| Surgical Ward Female | 6 | SURGF-01 ... SURGF-06 |
| Executive Rooms | 4 | EXEC-215 ... EXEC-218 |
| Private Rooms | 2 | PVT-304, PVT-308 |
| Semi-Private Rooms (301-310 except 304 and 308) | 8 | SEMI-301, 302, 303, 305, 306, 307, 309, 310 |
| General Ward (Rabia Basri) | 14 | GEN-201 ... GEN-214 |
| **Total** | **74** | |

Starting state created by the seed script: **40 vacant, 2 reserved (EXEC-217 and EXEC-218), the rest occupied** by random patients.

> Note: these departments add up to 74 beds, not 70. If your hospital really has 70, remove 4 beds in `src/beds.py` and the program adapts automatically.

## 2. How it works

```
 You type a message
        |
        v
  gpt-oss-20b (the "brain") decides which TOOL to call
        |
        v
  Tool (Python function)  --->  ExcelStore  --->  hospital_beds.xlsx
        |                                              (Beds, Log, Summary sheets)
        v
  Result goes back to the LLM, which replies in plain English
```

This is **agentic** design: the LLM does not search anything by itself. It is given tools (`admit_patient`, `discharge_patient`, `list_vacant_beds`, ...), and it decides when to use them. The Excel file is the single source of truth, so the LLM can never "imagine" a free bed.

The Excel file has three sheets:

| Sheet | Content |
|---|---|
| Beds | One row per bed: status (green Vacant / red Occupied / yellow Reserved), patient name, age, gender, diagnosis, admission time |
| Log | Every admit, discharge and reservation with a timestamp |
| Summary | Per-department totals using Excel formulas |

### Web interface (Streamlit)

I chose **Streamlit** because it is pure Python (no HTML/JavaScript to learn), it shows a colour-coded bed board, tables and a chat box in one file, and it is easy to explain to a teacher. It has 4 tabs:

| Tab | What it does |
|---|---|
| Bed board | Cards for every bed, grouped by department. Green vacant, red occupied (name, age, diagnosis), yellow reserved. Top of page shows totals and occupancy % |
| Admit / Discharge | Normal forms with dropdowns. Works **without AI**, so it is a safe fallback |
| AI assistant | Chat with gpt-oss-20b. Needs the API key |
| Log | Every action with time, plus a button to download the Excel file |

After a change, press **R** (or the Refresh button) to redraw the board.

## 3. Step-by-step setup in VS Code

### Step 1: Install the tools
- Python 3.11 or newer: https://www.python.org/downloads/ (on Windows tick **Add Python to PATH**)
- VS Code: https://code.visualstudio.com/
- In VS Code, open Extensions (Ctrl+Shift+X) and install **Python** (by Microsoft)

### Step 2: Create the project folder
1. Make a folder, for example `hospital-bed-agent`.
2. VS Code -> File -> Open Folder -> choose it.
3. Copy the project files into it (or create them as shown in section 5).

### Step 3: Open the terminal and create a virtual environment
VS Code menu: Terminal -> New Terminal. Then:

```bash
python -m venv .venv
```
Activate it:
- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- Windows (cmd): `.venv\Scripts\activate.bat`
- Mac/Linux: `source .venv/bin/activate`

You should see `(.venv)` at the start of the line. If PowerShell blocks the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then try again.

When VS Code asks which Python interpreter to use, choose the one inside `.venv`.

### Step 4: Install the packages
```bash
pip install -r requirements.txt
```

### Step 5: Get an API key for gpt-oss-20b
Choose **one** way:

| Option | How | Cost |
|---|---|---|
| **A. Groq** (easiest) | Sign up at https://console.groq.com, create an API key | Free tier |
| **B. OpenRouter** | https://openrouter.ai, create a key | Pay per use, some free models |
| **C. Ollama** (offline) | Install https://ollama.com, then run `ollama pull gpt-oss:20b` | Free, needs about 16 GB RAM |

### Step 6: Configure
```bash
cp .env.example .env        # Windows: copy .env.example .env
```
Open `.env`, keep the block for your option, and paste your key. Check the model name on your provider's site, because names change.

### Step 7: Create the Excel sheet with random patients
```bash
python -m src.seed
```
Expected output:
```
Created hospital_beds.xlsx: 74 beds | 32 occupied | 40 vacant | 2 reserved
```
Open `hospital_beds.xlsx` to see it. Run the command again any time to reset with new random names.

### Step 8: Start the web interface (recommended)
```bash
streamlit run src/app.py
```
Your browser opens at http://localhost:8501. (Prefer the terminal? Use `python -m src.cli` instead.)

> **Important:** keep the Excel file **closed** while you admit or discharge, or Windows will lock it. If you leave it open, the agent tells you to close it. Re-open the file after each change to see the update.

## 4. Using it

Try these in order:

```
You: how many beds are vacant?
You: show vacant beds in NICU
You: admit Hamza Sheikh, 52, male, kidney stones, semi-private room
You: admit Maham Tariq, 29, female, post C-section, female surgical ward
You: admit a male patient to the female surgical ward      <- it should refuse
You: where is Hamza Sheikh?
You: discharge Hamza Sheikh
You: reserve room 216 for Dr. Raza's patient
You: hello                                                 <- no tool needed
```
Commands: `clear` resets the chat memory, `exit` quits.

## 5. Project structure

```
hospital-bed-agent/
├── src/
│   ├── settings.py     # configuration loaded from .env
│   ├── beds.py         # the list of all beds and departments
│   ├── excel_store.py  # reads/writes the Excel file (admit, discharge, reserve)
│   ├── seed.py         # creates the Excel file with random patients
│   ├── agent.py        # Pydantic AI agent and its tools
│   ├── app.py          # Streamlit web interface
│   └── cli.py          # terminal chat
├── .env.example        # copy to .env
├── requirements.txt
└── README.md
```
Layering rule: each file only depends on files above it. `excel_store.py` knows nothing about AI, so you can test it alone.

## 6. Code walkthrough

**`beds.py`** builds a list of `Bed(bed_id, department, label)`. The 301-310 loop skips 304 and 308 because they are private rooms. Change the hospital here only.

**`excel_store.py`** is the "database":
- `create()` writes the three sheets.
- `admit()` checks the bed exists, is vacant, and that the gender matches in the surgical wards, then fills the row, colours it red and writes a Log line.
- `discharge()` clears the patient columns and turns the row green.
- `set_reserved()` toggles yellow reserved status.
- Every function returns a short text starting with `OK:` or `ERROR:`. The LLM reads this text and explains it to the user.

**`seed.py`** picks 2 reserved beds, 40 random vacant beds, and fills everything else with random patients. Surgical-ward genders match the ward, NICU patients are "Baby of ...", and Paeds ages are 1-14.

**`agent.py`** creates the model:
```python
OpenAIChatModel("openai/gpt-oss-20b",
    provider=OpenAIProvider(base_url=..., api_key=...))
```
`base_url` is why one code base works with Groq, OpenRouter or Ollama. Each `@agent.tool` function is shown to the LLM using its **name, docstring and type hints**, so the docstrings are part of the prompt. Write them carefully.

**`app.py`** is the web page. It uses the same `ExcelStore` and the same agent as the terminal, so there is no duplicated logic. The forms call `ExcelStore` directly, and the chat tab calls the agent.

**`cli.py`** runs the loop. `result.all_messages()` is saved as `history` and passed to the next turn, which is how the agent remembers "that patient" from the previous message.

## 7. Configuration

| Variable | Default | Meaning |
|---|---|---|
| `LLM_BASE_URL` | Groq URL | OpenAI-compatible endpoint |
| `LLM_API_KEY` | required | Your key (any text for Ollama) |
| `LLM_MODEL` | `openai/gpt-oss-20b` | Model name; Ollama uses `gpt-oss:20b` |
| `EXCEL_PATH` | `hospital_beds.xlsx` | Where the sheet is saved |

In `src/seed.py`: `VACANT_COUNT` (40) and `RESERVED_IDS` control the starting state.

## 8. Design decisions and trade-offs

- **Excel as database:** easy to show a teacher or hospital staff and no server needed. Cost: only one user at a time, and the file must be closed while writing. A real system would use PostgreSQL or SQLite.
- **Tools instead of letting the LLM write answers freely:** bed numbers come from the file, never from the model's memory.
- **Rules in Python, not in the prompt:** the gender rule for surgical wards is checked in code, so even a confused LLM cannot break it.
- **Open file per operation:** simple and safe, a little slower, fine for 74 beds.
- **Patient data warning:** this is a learning project with fake data. Real patient data needs privacy law compliance (access control, encryption, audit). Do not use it with real patients.

## 9. Troubleshooting

| Problem | Fix |
|---|---|
| `Field required: llm_api_key` | `.env` is missing or not in the project root |
| 401 or invalid key | Wrong key, or the key belongs to a different provider than `LLM_BASE_URL` |
| 404 model not found | Check the exact model name at your provider |
| Chat tab says AI is off | `LLM_API_KEY` missing in `.env`. Restart Streamlit after editing it |
| Board does not update | Press R or the Refresh button |
| Tool calls ignored or weird | Some hosts do not support tools for the model. Try Groq or OpenRouter |
| "The Excel file is open in Excel" | Close the file and repeat the command |
| `python` not found | Reinstall Python and tick Add to PATH, or use `py` on Windows |
| Excel numbers show 0 in Summary | Open it in Excel; formulas calculate on open |

## 10. Exercises

1. Add a `transfer_patient(from_bed, to_bed)` tool (for example HDU to ward).
2. Add an expected-discharge date column and a tool that lists beds that free up today.
3. Add a "Bed Type" price column and compute daily room charges.
4. Add a login page so only nurses and doctors can open the app.
5. Replace Excel with SQLite and keep the same function names in `ExcelStore`.
6. Add a daily report tool that writes the Summary sheet to PDF.

## 11. Glossary

| Term | Meaning |
|---|---|
| LLM | Large language model, here gpt-oss-20b |
| Agent | An LLM that can call tools to do things |
| Tool | A Python function the LLM may call |
| OpenAI-compatible API | A standard web format many providers copy, so code works with all of them |
| Virtual environment | A private folder of packages for one project |
| Seed | Creating starting sample data |

## Credits
Structure and teaching style adapted from the Gemini + Pinecone RAG Agent project (based on coleam00/MongoDB-RAG-Agent). This version replaces retrieval with Excel bed management and uses an OpenAI-compatible LLM.

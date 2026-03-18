# Load Test Prechecks Portal – Updates Summary

## What’s in place

### 1. Pipeline UI
- **Vertical pipeline** with a **connecting line** on the left that fills (blue → green) as steps complete.
- **7 steps** in order: Data Loading → Server Bounce → Server Status Check → Log Free Space → C&D Drive Space → Trigger Sanity → Trigger Main Scenario.
- **One active step** at a time; only the current step has buttons enabled.

### 2. Per-step actions (Run, Skip, Completed)
- **Run** – Step 1: calls Data Loading API and shows result; on success, step is marked done and next step becomes active. Steps 2–7: placeholder (marks done and advances).
- **Skip** – Marks step as “Skipped” (amber), then **activates the next step**.
- **Completed** – Marks step as “Completed”, then **activates the next step** and scrolls to it.

### 3. Visual states
- **Pending**: Faded, no buttons.
- **Active**: Blue border, shadow, Run / Skip / Completed enabled.
- **Done**: Green circle with ✓, status badge (Run completed / Skipped / Completed).
- **Skipped**: Amber circle and “Skipped” badge.

### 4. Transitions
- Progress line fill animates when a step is completed.
- Next step scrolls into view when you advance (e.g. after clicking Completed).
- Opacity/scale transitions when a step becomes active or done.

### 5. Data Loading (Step 1)
- Connects to Oracle (config: `config.local.yaml` – host, port, service_name, user, password).
- Runs configured query, maps result to **P_BAN**, **P_SUBSCRIBER**, clears VTS (file or API), loads data.
- Success/error and row counts shown in the step detail.

### 6. Running without Cursor
- See **RUN.txt** in the project root: unzip → open folder → type `powershell` in address bar → `pip install -r requirements.txt` → `python run.py` → open http://localhost:5000.
- See **DEPLOY.md** for moving the project to another VDI.

---

## Project layout

```
load-test-prechecks-portal/
├── app/
│   ├── __init__.py
│   ├── config.py      # Loads config.yaml + config.local.yaml
│   ├── database.py    # Oracle connection, run queries
│   ├── main.py        # Flask app + pipeline UI
│   └── vts.py         # VTS clear/load (file or API)
├── config.yaml        # Default config
├── config.local.yaml  # Your DB + VTS (create from config.yaml)
├── requirements.txt
├── run.py             # python run.py
├── RUN.txt            # Quick run steps (no IDE)
├── DEPLOY.md          # Move to another VDI
└── UPDATES-SUMMARY.md # This file
```

---

## Quick run

```powershell
cd path\to\load-test-prechecks-portal
pip install -r requirements.txt
python run.py
```

Then open **http://localhost:5000**.

All updates discussed (pipeline, Run/Skip/Completed, Completed → next step with scroll, connecting line) are in the current code.

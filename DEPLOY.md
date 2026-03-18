# Moving This Project to Another VDI

## 1. Create a zip on your current machine

1. Open **File Explorer** and go to the folder that **contains** the project, e.g.:
   ```
   C:\Users\parac\
   ```
2. **Right‑click** the folder **`load-test-prechecks-portal`** → **Send to** → **Compressed (zipped) folder**.
3. You get **`load-test-prechecks-portal.zip`** in the same parent folder.

**Optional – smaller zip (exclude heavy/temporary stuff):**

- If you created a **`venv`** inside the project, either:
  - **Exclude it:** before zipping, rename `venv` to `venv_skip` or delete it; you’ll create a new venv on the other VDI, **or**
  - Zip the whole folder as-is (zip will be larger).
- You can exclude the **`vts_data`** folder (generated CSVs) if you don’t need to carry output.

**If the project has secrets (e.g. in `config.local.yaml`):**

- Either **don’t include** `config.local.yaml` in the zip (remove it from the folder before zipping), and recreate it on the other VDI, **or**
- Zip as-is and delete `config.local.yaml` on the other VDI after copying, then recreate it there.

---

## 2. Copy the zip to the other VDI

- Copy **`load-test-prechecks-portal.zip`** to the other VDI using whatever you normally use, e.g.:
  - Network share / USB
  - OneDrive, shared drive, or email (if size and policy allow)
  - Your company’s approved file transfer method

---

## 3. On the other VDI – run without Cursor (no IDE needed)

You only need **Windows**, **Python**, and a **browser**. No Cursor or VS Code required.

### Step A: Unzip

1. Right‑click **`load-test-prechecks-portal.zip`** → **Extract All…**
2. Choose a folder (e.g. **Desktop** or **Documents**).
3. Click **Extract**. You’ll see a folder named **`load-test-prechecks-portal`**.

### Step B: Open PowerShell in that folder

1. Open **File Explorer** and go **into** the **`load-test-prechecks-portal`** folder (the one you just extracted).
2. In the address bar at the top, type **`powershell`** and press **Enter**.  
   - A PowerShell window will open **already in that folder**.  
   - *Alternatively:* press **Win + X** → **Windows PowerShell**, then type `cd ` and drag the `load-test-prechecks-portal` folder into the window, then press Enter.

### Step C: Install dependencies (first time only)

In the PowerShell window, run:

```powershell
pip install -r requirements.txt
```

Wait until it finishes (no errors).

### Step D: Config (if needed)

- If you **did not** copy **`config.local.yaml`** with the zip, create it:
  1. In the same folder, copy **`config.yaml`** and rename the copy to **`config.local.yaml`**.
  2. Open **`config.local.yaml`** in Notepad and set your database and VTS settings.

### Step E: Start the portal

In the **same** PowerShell window, run:

```powershell
python run.py
```

You should see something like: **Running on http://127.0.0.1:5000**

- **Keep this window open** while you use the portal.
- Open your browser (Chrome, Edge, etc.) and go to: **http://localhost:5000**

You should see the Load Test Prechecks Portal. Use **Run Data Loading** as needed.

To **stop** the portal: in the PowerShell window press **Ctrl + C**.

---

## Quick checklist (no Cursor)

| Step | What to do |
|------|------------|
| 1 | Unzip the project folder (e.g. to Desktop). |
| 2 | Open that folder in File Explorer → type **powershell** in the address bar → Enter. |
| 3 | Run: **`pip install -r requirements.txt`** (first time only). |
| 4 | Run: **`python run.py`**. |
| 5 | In the browser open: **http://localhost:5000** |

**Optional:** If you prefer Cursor/VS Code on the VDI later, you can open the same folder there; the steps above still work without any IDE.

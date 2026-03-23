# Load Test Prechecks Portal

Web portal to automate prechecks before running load tests.

## Workflow (order of steps)

1. **Data Loading** – Connect to DB, run queries, clear VTS and load data into VTS  
2. **Server Bounce** – Bounce servers used in the test (via website/API)  
3. **Server Status Check** – Check if servers are up (via website)  
4. **Server Log Path Free Space** – Ensure log free space &gt; 60% (via website)  
5. **C&D Drive Space** – Check space on Load Generators  
6. **Trigger Sanity** – Run LoadRunner sanity scenario, stop after 15 min, wait 5 min  
7. **Trigger Main Scenario** – Start main load scenario  

## Data Loading (implemented)

- Connects to **Oracle** (same as SQL Developer).
- Runs **multiple queries** defined in `config.yaml` (`database.queries`).
- **Clears** current VTS data (file-based: clears output folder; API: calls clear endpoint).
- **Loads** query results into VTS:
  - **File mode**: writes one CSV per query to `vts_data/`; you (or a script) import these into VTS.
  - **API mode**: POSTs data to your VTS API (set `vts.type: api` and `vts.base_url`).

### Setup

1. **Python 3.10+** and create a virtualenv (recommended):

   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Config**

   - Copy `config.yaml` to `config.local.yaml` (or use env vars) and set:
     - **Database**: `connection_string` (e.g. `user/password@host:1521/service_name`) or separate `host`, `port`, `service_name`, `user`, `password`.
     - **Queries**: under `database.queries` add `name` and `sql` for each query.
     - **VTS**: `vts.type` = `file` or `api` or `none`; for `file`, set `output_dir` (default `./vts_data`).
   - Optional: copy `.env.example` to `.env` and set `DB_*` and/or `VTS_BASE_URL` to override config.

3. **Run**

   ```bash
   python run.py
   ```

   Open http://localhost:5000 and use **Run Data Loading** to execute the flow.

### VTS integration

- **`type: file`**  
  - Clear: removes existing `.csv` files in `output_dir`.  
  - Load: writes one CSV per query (columns + rows) into `output_dir`.  
  - You can then import these CSVs into VTS manually or via your own script.

- **`type: api`**  
  - Clear: `POST` to `vts.base_url + vts.clear_endpoint`.  
  - Load: `POST` to `vts.base_url + vts.load_endpoint` with JSON:  
    `[{ "name", "columns", "rows" }, ...]`.  
  - Implement these endpoints on your VTS/service to clear and load tables.

- **`type: none`**  
  - Only runs queries and returns results in the UI; no clear/load.

## Next steps (to be added)

- Server Bounce (HTTP request to your bounce website).
- Server Status and Log Free Space (calls to your status website).
- C&D drive space check for Load Generators.
- Trigger LoadRunner sanity scenario and stop after 15 min + wait 5 min.
- Trigger main scenario.
"# Load_Test_Prechecks_Portal" 

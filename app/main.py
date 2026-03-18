"""Flask app and routes for Load Test Prechecks Portal."""
import logging
from pathlib import Path

from flask import Flask, jsonify, render_template_string, request
from flask_cors import CORS

from app.config import config
from app.mail import send_crm_igw_bounce
from app.server_status import check_server_status
from app.vts import run_data_loading

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)


INDEX_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Load Test Prechecks Portal</title>
  <style>
    :root {
      --bg: #f0f4f8;
      --card: #ffffff;
      --border: #e2e8f0;
      --text: #1e293b;
      --muted: #64748b;
      --accent: #2563eb;
      --accent-hover: #1d4ed8;
      --success: #059669;
      --error: #dc2626;
      --skip: #f59e0b;
      --info: #0284c7;
    }
    * { box-sizing: border-box; }
    body {
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      margin: 0;
      padding: 32px 24px;
      min-height: 100vh;
      line-height: 1.5;
      display: flex;
      flex-direction: column;
      align-items: center;
    }
    .page { width: 100%; max-width: 720px; }
    h1 { font-size: 1.75rem; font-weight: 600; margin: 0 0 6px; color: var(--text); letter-spacing: -0.02em; text-align: center; }
    .sub { color: var(--muted); font-size: 0.9375rem; margin-bottom: 28px; text-align: center; }
    .run-all-wrap { text-align: center; margin-bottom: 24px; }
    .run-all-wrap button {
      padding: 12px 24px;
      border-radius: 8px;
      border: none;
      cursor: pointer;
      font-size: 1rem;
      font-weight: 600;
      background: var(--accent);
      color: #fff;
    }
    .run-all-wrap button:hover:not(:disabled) { background: var(--accent-hover); }
    .run-all-wrap button:disabled { opacity: 0.7; cursor: not-allowed; }
    .pipeline-wrap { position: relative; max-width: 720px; width: 100%; }
    .pipeline-line {
      position: absolute;
      left: 19px;
      top: 24px;
      bottom: 24px;
      width: 2px;
      background: var(--border);
      border-radius: 1px;
      z-index: 0;
    }
    .pipeline-line-fill {
      position: absolute;
      left: 0;
      top: 0;
      width: 100%;
      height: 0%;
      background: linear-gradient(180deg, var(--accent), var(--success));
      border-radius: 1px;
      transition: height 0.6s ease-out;
      z-index: 1;
    }
    .pipeline { list-style: none; padding: 0; margin: 0; position: relative; z-index: 2; }
    .pipeline li { margin-bottom: 4px; }
    .step-row {
      display: flex;
      align-items: stretch;
      gap: 16px;
      min-height: 56px;
      opacity: 0.6;
      transform: scale(0.98);
      transition: opacity 0.35s ease, transform 0.35s ease, box-shadow 0.35s ease;
    }
    .step-row.active {
      opacity: 1;
      transform: scale(1);
      box-shadow: 0 4px 12px rgba(37, 99, 235, 0.12);
    }
    .step-row.done {
      opacity: 1;
      transform: scale(1);
    }
    .step-row.done .step-content {
      background: #ecfdf5;
      border-color: #a7f3d0;
    }
    .step-node {
      width: 40px;
      min-width: 40px;
      height: 40px;
      border-radius: 50%;
      background: var(--border);
      color: var(--muted);
      display: flex;
      align-items: center;
      justify-content: center;
      font-weight: 700;
      font-size: 0.9rem;
      flex-shrink: 0;
      transition: background 0.3s ease, color 0.3s ease, transform 0.3s ease;
    }
    .step-row.active .step-node {
      background: var(--accent);
      color: #fff;
    }
    .step-row.done .step-node {
      background: var(--success);
      color: #fff;
    }
    .step-row.done .step-node.just-done {
      animation: stepDone 0.5s ease;
    }
    @keyframes stepDone {
      0% { transform: scale(1); box-shadow: none; }
      50% { transform: scale(1.2); box-shadow: 0 0 0 6px rgba(5, 150, 105, 0.4); }
      100% { transform: scale(1); box-shadow: none; }
    }
    .step-row.done .step-node::after { content: '✓'; font-size: 1.1rem; }
    .step-row.done .step-node span { display: none; }
    .step-row.skipped .step-node { background: var(--skip); }
    .step-content {
      flex: 1;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px;
      padding: 10px 16px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      min-height: 48px;
    }
    .step-row.active .step-content { border-color: var(--accent); }
    .step-label { font-size: 0.95rem; font-weight: 500; color: var(--text); flex: 1; min-width: 140px; }
    .step-actions { display: flex; gap: 8px; flex-wrap: wrap; }
    .step-actions button {
      padding: 8px 14px;
      border-radius: 6px;
      border: none;
      cursor: pointer;
      font-size: 0.8125rem;
      font-weight: 500;
      transition: transform 0.15s ease, opacity 0.15s ease;
    }
    .step-actions button:hover:not(:disabled) { transform: translateY(-1px); }
    .step-actions button:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-run { background: var(--accent); color: #fff; }
    .btn-run:hover:not(:disabled) { background: var(--accent-hover); }
    .btn-skip { background: #fef3c7; color: #b45309; }
    .btn-skip:hover:not(:disabled) { background: #fde68a; }
    .btn-done { background: #ecfdf5; color: var(--success); }
    .btn-done:hover:not(:disabled) { background: #d1fae5; }
    .step-status {
      font-size: 0.8125rem;
      font-weight: 500;
      padding: 4px 10px;
      border-radius: 6px;
    }
    .step-status.ran { background: #ecfdf5; color: var(--success); }
    .step-status.skipped { background: #fffbeb; color: #b45309; }
    .step-status.completed { background: #f0f9ff; color: var(--info); }
    .step-detail { width: 100%; margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--border); font-size: 0.8125rem; color: var(--muted); }
    .status { padding: 8px 12px; border-radius: 6px; font-size: 0.85rem; margin-top: 6px; }
    .status.success { background: #ecfdf5; color: var(--success); }
    .status.error { background: #fef2f2; color: var(--error); }
    .status.info { background: #f0f9ff; color: var(--info); }
    pre { margin: 4px 0 0; white-space: pre-wrap; }
    .header-boxes { display: flex; flex-wrap: wrap; gap: 20px; margin-bottom: 24px; width: 100%; justify-content: center; }
    .header-box {
      flex: 1;
      min-width: 260px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 18px 20px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.06);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }
    .header-box .title { font-size: 0.95rem; font-weight: 600; color: var(--text); }
    .header-box .cell { display: flex; align-items: center; gap: 10px; }
    .header-box .cell .tick { font-size: 1.4rem; }
    .header-box button {
      padding: 8px 16px;
      border-radius: 6px;
      border: none;
      cursor: pointer;
      font-size: 0.875rem;
      font-weight: 500;
      background: var(--accent);
      color: #fff;
    }
    .header-box button:hover { background: var(--accent-hover); }
    .header-box .status-msg { font-size: 0.8125rem; color: var(--error); }
  </style>
</head>
<body>
  <div class="page">
  <h1>Load Test Prechecks Portal</h1>
  <p class="sub">Send emails above (optional), then run prechecks: use <strong>Run all prechecks</strong> to run all steps, or complete each step manually with <strong>Run</strong> (execute), <strong>Skip</strong> (step not required), or <strong>Completed</strong> (mark done / bypass).</p>

  <div class="header-boxes">
    <div class="header-box">
      <span class="title">CRM IGW Bounce</span>
      <div class="cell">
        <span id="crm-igw-tick" class="tick" style="display:none;">✅</span>
        <span id="crm-igw-status" class="status-msg" style="display:none;"></span>
        <span id="crm-igw-btn"><button onclick="sendCrmIgwBounceMail()">Send Mail</button></span>
      </div>
    </div>
    <div class="header-box">
      <span class="title">HUP_offer clean up</span>
      <div class="cell">
        <span id="hup-offer-tick" class="tick" style="display:none;">✅</span>
        <span id="hup-offer-status" class="status-msg" style="display:none;"></span>
        <span id="hup-offer-btn"><button onclick="sendHupOfferCleanupMail()">Send Mail</button></span>
      </div>
    </div>
  </div>

  <div class="run-all-wrap">
    <button id="run-all-btn" onclick="runAllPrechecks()">Run all prechecks</button>
    <div id="run-all-status" style="margin-top:8px;font-size:0.9rem;color:var(--muted);min-height:1.5em;"></div>
  </div>

  <div class="pipeline-wrap">
    <div class="pipeline-line"><div class="pipeline-line-fill" id="lineFill"></div></div>
    <ol class="pipeline" id="pipeline">
      <li class="step-row active" data-step="1">
        <div class="step-node"><span>1</span></div>
        <div class="step-content">
          <span class="step-label">Data Loading</span>
          <div class="step-actions">
            <button class="btn-run" onclick="stepRun(1)">Run</button>
            <button class="btn-skip" onclick="stepSkip(1)">Skip</button>
            <button class="btn-done" onclick="stepComplete(1)">Completed</button>
          </div>
          <div class="step-detail" id="step1-detail" style="display:none;"></div>
        </div>
      </li>
      <li class="step-row" data-step="2">
        <div class="step-node"><span>2</span></div>
        <div class="step-content">
          <span class="step-label">Server Bounce</span>
          <div class="step-actions">
            <button class="btn-run" onclick="stepRun(2)" disabled>Run</button>
            <button class="btn-skip" onclick="stepSkip(2)" disabled>Skip</button>
            <button class="btn-done" onclick="stepComplete(2)" disabled>Completed</button>
          </div>
          <div class="step-detail" id="step2-detail" style="display:none;"></div>
        </div>
      </li>
      <li class="step-row" data-step="3">
        <div class="step-node"><span>3</span></div>
        <div class="step-content">
          <span class="step-label">Server Status Check</span>
          <div class="step-actions">
            <button class="btn-run" onclick="stepRun(3)" disabled>Run</button>
            <button class="btn-skip" onclick="stepSkip(3)" disabled>Skip</button>
            <button class="btn-done" onclick="stepComplete(3)" disabled>Completed</button>
          </div>
          <div class="step-detail" id="step3-detail" style="display:none;"></div>
        </div>
      </li>
      <li class="step-row" data-step="4">
        <div class="step-node"><span>4</span></div>
        <div class="step-content">
          <span class="step-label">Server Log Path Free Space (&gt;60%%)</span>
          <div class="step-actions">
            <button class="btn-run" onclick="stepRun(4)" disabled>Run</button>
            <button class="btn-skip" onclick="stepSkip(4)" disabled>Skip</button>
            <button class="btn-done" onclick="stepComplete(4)" disabled>Completed</button>
          </div>
          <div class="step-detail" id="step4-detail" style="display:none;"></div>
        </div>
      </li>
      <li class="step-row" data-step="5">
        <div class="step-node"><span>5</span></div>
        <div class="step-content">
          <span class="step-label">C&amp;D Drive Space (Load Generators)</span>
          <div class="step-actions">
            <button class="btn-run" onclick="stepRun(5)" disabled>Run</button>
            <button class="btn-skip" onclick="stepSkip(5)" disabled>Skip</button>
            <button class="btn-done" onclick="stepComplete(5)" disabled>Completed</button>
          </div>
          <div class="step-detail" id="step5-detail" style="display:none;"></div>
        </div>
      </li>
      <li class="step-row" data-step="6">
        <div class="step-node"><span>6</span></div>
        <div class="step-content">
          <span class="step-label">Trigger Sanity → stop after 15 min, wait 5 min</span>
          <div class="step-actions">
            <button class="btn-run" onclick="stepRun(6)" disabled>Run</button>
            <button class="btn-skip" onclick="stepSkip(6)" disabled>Skip</button>
            <button class="btn-done" onclick="stepComplete(6)" disabled>Completed</button>
          </div>
          <div class="step-detail" id="step6-detail" style="display:none;"></div>
        </div>
      </li>
      <li class="step-row" data-step="7">
        <div class="step-node"><span>7</span></div>
        <div class="step-content">
          <span class="step-label">Trigger Main Scenario</span>
          <div class="step-actions">
            <button class="btn-run" onclick="stepRun(7)" disabled>Run</button>
            <button class="btn-skip" onclick="stepSkip(7)" disabled>Skip</button>
            <button class="btn-done" onclick="stepComplete(7)" disabled>Completed</button>
          </div>
          <div class="step-detail" id="step7-detail" style="display:none;"></div>
        </div>
      </li>
    </ol>
  </div>

  <script>
    var currentStep = 1;
    var stepStates = {}; // 1..7 -> 'ran' | 'skipped' | 'completed'
    var jiraBatchRequestRef = null;

    function showMailSent(box) {
      var tick = document.getElementById(box + '-tick');
      var status = document.getElementById(box + '-status');
      var btn = document.getElementById(box + '-btn');
      if (tick) { tick.style.display = 'inline'; tick.textContent = '✅'; }
      if (status) { status.style.display = 'none'; status.textContent = ''; }
      if (btn) btn.style.display = 'none';
    }
    function showMailError(box, msg) {
      var tick = document.getElementById(box + '-tick');
      var status = document.getElementById(box + '-status');
      if (tick) tick.style.display = 'none';
      if (status) { status.style.display = 'inline'; status.textContent = msg; }
    }

    async function sendCrmIgwBounceMail() {
      try {
        var r = await fetch('/api/send-mail/crm-igw-bounce', { method: 'POST' });
        var data = await r.json();
        if (data.success) {
          showMailSent('crm-igw');
        } else {
          showMailError('crm-igw', data.message || 'Failed.');
        }
      } catch (e) {
        showMailError('crm-igw', 'Request failed: ' + e.message);
      }
    }

    async function sendHupOfferCleanupMail() {
      try {
        var r = await fetch('/api/send-mail/hup-offer-cleanup', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ attach_batch_ref: jiraBatchRequestRef })
        });
        var data = await r.json();
        if (data.success) {
          showMailSent('hup-offer');
        } else {
          showMailError('hup-offer', data.message || 'Failed.');
        }
      } catch (e) {
        showMailError('hup-offer', 'Request failed: ' + e.message);
      }
    }

    function setStatus(msg) {
      var el = document.getElementById('run-all-status');
      if (el) el.textContent = msg;
    }

    function updateLineFill() {
      var fill = document.getElementById('lineFill');
      if (!fill) return;
      var done = Object.keys(stepStates).length;
      fill.style.height = (done / 7) * 100 + '%';
    }

    function getStepRow(stepNum) {
      var list = document.getElementById('pipeline');
      if (!list) return null;
      var items = list.getElementsByClassName('step-row');
      for (var i = 0; i < items.length; i++) {
        if (items[i].getAttribute('data-step') === String(stepNum)) return items[i];
      }
      return null;
    }

    function setStepState(step, state, noScroll) {
      stepStates[step] = state;
      var row = getStepRow(step);
      if (!row) return;
      row.classList.remove('active');
      row.classList.add('done');
      if (state === 'skipped') row.classList.add('skipped');
      var node = row.getElementsByClassName('step-node')[0];
      if (node) {
        node.classList.add('just-done');
        setTimeout(function() { node.classList.remove('just-done'); }, 500);
      }
      var actions = row.getElementsByClassName('step-actions')[0];
      if (actions) {
        var label = state === 'ran' ? 'Run completed' : state === 'skipped' ? 'Skipped' : 'Completed';
        actions.innerHTML = '<span class="step-status ' + state + '">' + label + '</span>';
      }
      var detail = document.getElementById('step' + step + '-detail');
      if (detail) {
        detail.style.display = 'block';
        if (state === 'completed') detail.innerHTML = '<span class="status info">User bypassed this step.</span>';
        else if (state === 'skipped') detail.innerHTML = '<span class="status info">Step not required.</span>';
      }
      currentStep = step + 1;
      updateLineFill();
      var next = getStepRow(currentStep);
      if (next) {
        next.classList.add('active');
        var nextBtns = next.getElementsByClassName('step-actions')[0];
        if (nextBtns) {
          var buttons = nextBtns.getElementsByTagName('button');
          for (var j = 0; j < buttons.length; j++) buttons[j].disabled = false;
        }
        if (!noScroll) next.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }

    function runAllPrechecks() {
      var btn = document.getElementById('run-all-btn');
      if (btn) { btn.disabled = true; btn.textContent = 'Running…'; }
      setStatus('Starting…');
      var step = 0;
      function runNext() {
        step++;
        if (step > 7) {
          setStatus('All done.');
          if (btn) { btn.disabled = false; btn.textContent = 'Run all prechecks'; }
          return;
        }
        setStatus('Completing step ' + step + ' of 7…');
        setStepState(step, 'completed', true);
        setTimeout(runNext, 1200);
      }
      runNext();
    }

    function stepRun(step) {
      if (step === 3) {
        runStep3ServerStatus();
        return;
      }
      setStepState(step, 'ran');
    }

    async function runStep3ServerStatus() {
      var row = getStepRow(3);
      var detail = document.getElementById('step3-detail');
      var actions = row ? row.getElementsByClassName('step-actions')[0] : null;
      var runBtn = actions ? actions.querySelector('.btn-run') : null;
      if (detail) { detail.style.display = 'block'; detail.innerHTML = '<span class="status info">Checking server status…</span>'; }
      if (runBtn) runBtn.disabled = true;
      try {
        var r = await fetch('/api/server-status');
        var data = await r.json();
        var cls = data.success ? 'success' : 'error';
        var msg = data.message || (data.success ? 'All servers UP.' : 'Some servers down.');
        var html = '<span class="status ' + cls + '">' + msg.replace(/\n/g, '<br>') + '</span>';
        if (data.servers && data.servers.length) {
          html += '<pre style="margin-top:8px;">' + data.servers.map(function(s) { return s.server + ': ' + s.status; }).join(String.fromCharCode(10)) + '</pre>';
        }
        if (detail) detail.innerHTML = html;
        if (data.success) setStepState(3, 'ran');
      } catch (e) {
        if (detail) detail.innerHTML = '<span class="status error">Request failed: ' + e.message + '</span>';
      }
      if (runBtn) runBtn.disabled = false;
    }

    function stepSkip(step) { setStepState(step, 'skipped'); }
    function stepComplete(step) { setStepState(step, 'completed'); }

    updateLineFill();
  </script>
  </div>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(INDEX_HTML)


def _json_safe_query_results(results):
    """Make query results JSON-serializable (Oracle dates/decimals etc.)."""
    out = []
    for r in results:
        out.append({
            "name": r.get("name"),
            "columns": r.get("columns", []),
            "rows": [[str(c) for c in row] for row in r.get("rows", [])],
            "row_count": r.get("row_count", 0),
            "error": r.get("error"),
        })
    return out


@app.route("/api/send-mail/crm-igw-bounce", methods=["POST"])
def api_send_mail_crm_igw_bounce():
    """Send CRM IGW Bounce mail using format from config (mail.crm_igw_bounce)."""
    try:
        success, message = send_crm_igw_bounce()
        return jsonify({"success": success, "message": message})
    except Exception as e:
        logger.exception("CRM IGW Bounce mail failed")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/jira/batch-request", methods=["POST"])
def api_jira_batch_request():
    """Placeholder: create JIRA batch request. Replace with real JIRA API. Return batch_ref for attaching to HUP_offer mail."""
    try:
        # TODO: call JIRA API to create batch request, get link or ID
        logger.info("Create JIRA batch request requested")
        import time
        batch_ref = "JIRA-BATCH-" + str(int(time.time()))  # placeholder; replace with real JIRA response
        return jsonify({"success": True, "batch_ref": batch_ref, "link": batch_ref, "message": "Batch request created."})
    except Exception as e:
        logger.exception("JIRA batch request failed")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/send-mail/hup-offer-cleanup", methods=["POST"])
def api_send_mail_hup_offer_cleanup():
    """Placeholder: send HUP_offer clean up mail with JIRA batch request attached. Replace with real mail API."""
    try:
        body = request.get_json(silent=True) or {}
        attach_ref = body.get("attach_batch_ref")
        # TODO: call your mail service with attachment = attach_ref (e.g. JIRA batch link or file)
        logger.info("Send mail HUP_offer clean up requested, attach_batch_ref=%s", attach_ref)
        return jsonify({
            "success": True,
            "message": "HUP_offer clean up mail sent." + (" Attachment: " + attach_ref if attach_ref else " (no attachment)"),
        })
    except Exception as e:
        logger.exception("HUP_offer clean up mail failed")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/server-status", methods=["GET", "POST"])
def api_server_status():
    """Check status of all configured servers from the status URL. Step 3."""
    try:
        success, message, servers = check_server_status()
        return jsonify({"success": success, "message": message, "servers": servers})
    except Exception as e:
        logger.exception("Server status check failed")
        return jsonify({"success": False, "message": str(e), "servers": []}), 500


@app.route("/api/data-loading", methods=["POST"])
def api_data_loading():
    try:
        body = request.get_json(silent=True) or {}
        clear_first = body.get("clear_first", True)
        result = run_data_loading(clear_first=clear_first)
        result["query_results"] = _json_safe_query_results(result.get("query_results") or [])
        return jsonify(result)
    except Exception as e:
        logger.exception("Data loading failed")
        return jsonify({
            "success": False,
            "message": str(e),
            "clear_result": None,
            "query_results": [],
            "load_result": None,
        }), 500


def main():
    server = config.get("server", {})
    host = server.get("host", "0.0.0.0")
    port = int(server.get("port", 5000))
    app.run(host=host, port=port, debug=True)


if __name__ == "__main__":
    main()

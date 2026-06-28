import os
import json
import uuid
import logging
from typing import Dict, Any, List
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize FastAPI
app = FastAPI(title="MedShield Concierge Portal")
logger = logging.getLogger("medshield_portal")

# Initialize ADK runtime app
from medshield.agent_runtime_app import agent_runtime
agent_runtime.set_up()

# Audit ledger path
AUDIT_LOG_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "medshield", ".adk", "audit_trail.log")
)

# Patient Input Schema
class PatientIntake(BaseModel):
    patient_name: str
    age: int
    gender: str
    condition: str
    notes: str


@app.post("/api/match")
async def match_clinical_trials(intake: PatientIntake):
    """Processes intake notes, redacts PII, and runs matching workflow."""
    logger.info(f"Received matching request for patient={intake.patient_name}, condition={intake.condition}")
    
    session_id = str(uuid.uuid4())
    payload_str = json.dumps(intake.dict())
    
    events = []
    try:
        async for event in agent_runtime.async_stream_query(
            message=payload_str,
            user_id="portal-user",
            session_id=session_id
        ):
            events.append(event)
    except Exception as e:
        logger.error(f"Error during ADK workflow stream: {e}")
        raise HTTPException(status_code=500, detail=str(e))
        
    # Extract final workflow output
    output_data = {}
    for event in events:
        if isinstance(event, dict) and event.get("output"):
            output_data = event["output"]
            
    if not output_data:
        # Fallback in case of parsing exceptions
        raise HTTPException(status_code=500, detail="Workflow did not return any outcome.")
        
    return output_data


@app.get("/api/audit")
def get_audit_trail() -> List[Dict[str, Any]]:
    """Reads local compliance audit logs in reverse order."""
    if not os.path.exists(AUDIT_LOG_PATH):
        return []
        
    entries = []
    try:
        with open(AUDIT_LOG_PATH, "r") as f:
            for line in f:
                if line.strip():
                    entries.append(json.loads(line.strip()))
        return list(reversed(entries))[:50]  # Return last 50 entries
    except Exception as e:
        logger.error(f"Error reading audit trail logs: {e}")
        return []


@app.get("/", response_class=HTMLResponse)
def index():
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MedShield Concierge - HIPAA Intake & Clinical Trial Matcher</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=JetBrains+Mono&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-color: #0b0d10;
            --card-bg: rgba(18, 22, 28, 0.7);
            --border-color: rgba(255, 255, 255, 0.08);
            --primary: #10b981;
            --primary-glow: rgba(16, 185, 129, 0.15);
            --secondary: #0284c7;
            --accent: #8b5cf6;
            --text-color: #e2e8f0;
            --text-muted: #94a3b8;
            --red: #f43f5e;
            --red-glow: rgba(244, 63, 94, 0.15);
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: 'Outfit', sans-serif;
            background-color: var(--bg-color);
            color: var(--text-color);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            overflow-x: hidden;
        }

        header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 1.5rem 3rem;
            border-bottom: 1px solid var(--border-color);
            background: rgba(11, 13, 16, 0.8);
            backdrop-filter: blur(10px);
            z-index: 100;
        }

        .logo-container {
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }

        .logo-icon {
            width: 2.2rem;
            height: 2.2rem;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 0 15px var(--primary-glow);
        }

        .logo-icon svg {
            width: 1.2rem;
            height: 1.2rem;
            fill: #fff;
        }

        .logo-text {
            font-size: 1.4rem;
            font-weight: 800;
            background: linear-gradient(120deg, #fff, var(--text-muted));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .badge {
            background: var(--primary-glow);
            border: 1px solid var(--primary);
            color: var(--primary);
            font-size: 0.8rem;
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-weight: 600;
        }

        main {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 2rem;
            padding: 2rem 3rem;
            flex-grow: 1;
            max-width: 1600px;
            margin: 0 auto;
            width: 100%;
        }

        .panel {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            backdrop-filter: blur(12px);
            display: flex;
            flex-direction: column;
            padding: 2rem;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        }

        .panel-title {
            font-size: 1.3rem;
            font-weight: 600;
            margin-bottom: 1.5rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 0.75rem;
        }

        .form-group {
            margin-bottom: 1.25rem;
        }

        label {
            display: block;
            font-size: 0.85rem;
            font-weight: 600;
            color: var(--text-muted);
            margin-bottom: 0.5rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        input[type="text"], input[type="number"], select, textarea {
            width: 100%;
            padding: 0.85rem 1rem;
            background: rgba(30, 41, 59, 0.4);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            color: #fff;
            font-family: inherit;
            font-size: 0.95rem;
            transition: all 0.3s;
        }

        input:focus, select:focus, textarea:focus {
            outline: none;
            border-color: var(--primary);
            box-shadow: 0 0 10px var(--primary-glow);
        }

        .grid-3 {
            display: grid;
            grid-template-columns: 1fr 1fr 1.5fr;
            gap: 1rem;
        }

        textarea {
            resize: vertical;
            min-height: 120px;
        }

        button.btn-primary {
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            color: #fff;
            border: none;
            border-radius: 8px;
            padding: 1rem;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.5rem;
            box-shadow: 0 4px 15px rgba(16, 185, 129, 0.2);
            width: 100%;
            margin-top: 1rem;
        }

        button.btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(16, 185, 129, 0.35);
        }

        .sandbox-container {
            margin-top: 1.5rem;
            background: rgba(15, 23, 42, 0.5);
            border: 1px dashed var(--border-color);
            border-radius: 12px;
            padding: 1rem;
        }

        .sandbox-title {
            font-size: 0.85rem;
            font-weight: 600;
            color: var(--primary);
            text-transform: uppercase;
            margin-bottom: 0.5rem;
        }

        .sandbox-box {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.85rem;
            line-height: 1.5;
            background: #090b0d;
            padding: 0.85rem;
            border-radius: 6px;
            border: 1px solid var(--border-color);
            white-space: pre-wrap;
            overflow-y: auto;
            max-height: 150px;
        }

        .redacted-tag {
            background: rgba(244, 63, 94, 0.2);
            color: var(--red);
            border: 1px solid var(--red);
            padding: 0.1rem 0.4rem;
            border-radius: 4px;
            font-weight: bold;
            font-size: 0.75rem;
        }

        .results-container {
            display: flex;
            flex-direction: column;
            gap: 1.25rem;
            overflow-y: auto;
            max-height: 500px;
            padding-right: 0.5rem;
        }

        .trial-card {
            background: rgba(30, 41, 59, 0.3);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 1.25rem;
            transition: all 0.3s;
        }

        .trial-card:hover {
            border-color: var(--secondary);
            transform: scale(1.01);
        }

        .trial-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            margin-bottom: 0.5rem;
            gap: 1rem;
        }

        .trial-title {
            font-size: 1.05rem;
            font-weight: 600;
            color: #fff;
        }

        .trial-meta {
            display: flex;
            gap: 0.75rem;
            margin-bottom: 0.75rem;
            font-size: 0.8rem;
            color: var(--text-muted);
        }

        .meta-tag {
            background: rgba(255, 255, 255, 0.05);
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            border: 1px solid var(--border-color);
        }

        .suitability-section {
            display: flex;
            align-items: center;
            gap: 1rem;
            margin-bottom: 0.75rem;
        }

        .suitability-bar {
            flex-grow: 1;
            height: 8px;
            background: rgba(255, 255, 255, 0.05);
            border-radius: 4px;
            overflow: hidden;
        }

        .suitability-fill {
            height: 100%;
            background: linear-gradient(90deg, var(--secondary), var(--primary));
            border-radius: 4px;
        }

        .suitability-score {
            font-size: 0.9rem;
            font-weight: 600;
            color: var(--primary);
        }

        .trial-reasons {
            font-size: 0.85rem;
            color: var(--text-muted);
            line-height: 1.4;
            background: rgba(0, 0, 0, 0.2);
            padding: 0.75rem;
            border-radius: 6px;
            border-left: 3px solid var(--primary);
        }

        .disclaimer-box {
            margin-top: 1rem;
            padding: 1rem;
            background: var(--red-glow);
            border: 1px solid var(--red);
            border-radius: 12px;
            font-size: 0.85rem;
            color: var(--red);
            line-height: 1.5;
        }

        .alert-box {
            background: var(--red-glow);
            border: 1px solid var(--red);
            border-radius: 12px;
            padding: 1.5rem;
            color: #fff;
            margin-bottom: 1.5rem;
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
        }

        .alert-title {
            font-size: 1.1rem;
            font-weight: bold;
            color: var(--red);
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        /* Audit Timeline Panel */
        .bottom-panel {
            grid-column: span 2;
            padding: 1.5rem 2rem;
            margin-bottom: 2rem;
        }

        .timeline {
            display: flex;
            flex-direction: column;
            gap: 0.85rem;
            max-height: 250px;
            overflow-y: auto;
        }

        .timeline-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0.85rem 1rem;
            background: rgba(255, 255, 255, 0.02);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            font-size: 0.85rem;
        }

        .timeline-left {
            display: flex;
            align-items: center;
            gap: 1rem;
        }

        .timeline-action {
            font-weight: 600;
            color: var(--primary);
        }

        .timeline-action.injection {
            color: var(--red);
        }

        .timeline-time {
            font-family: 'JetBrains Mono', monospace;
            color: var(--text-muted);
            font-size: 0.8rem;
        }

        .timeline-details {
            color: var(--text-muted);
        }

        .loader {
            border: 3px solid rgba(255,255,255,0.1);
            border-radius: 50%;
            border-top: 3px solid var(--primary);
            width: 24px;
            height: 24px;
            animation: spin 1s linear infinite;
            display: none;
        }

        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

        /* Scrollbars */
        ::-webkit-scrollbar {
            width: 6px;
        }
        ::-webkit-scrollbar-track {
            background: transparent;
        }
        ::-webkit-scrollbar-thumb {
            background: rgba(255, 255, 255, 0.1);
            border-radius: 10px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: rgba(255, 255, 255, 0.2);
        }
    </style>
</head>
<body>

    <header>
        <div class="logo-container">
            <div class="logo-icon">
                <svg viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-2h2v2zm0-4h-2V7h2v6z"/></svg>
            </div>
            <div class="logo-text">MedShield Concierge</div>
        </div>
        <div class="badge">HIPAA Compliance Shield Active</div>
    </header>

    <main>
        <!-- Left Panel: Patient Intake Form -->
        <div class="panel">
            <div class="panel-title">
                <svg width="20" height="20" fill="var(--primary)" viewBox="0 0 24 24"><path d="M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-2 10h-4v4h-2v-4H7v-2h4V7h2v4h4v2z"/></svg>
                Patient Clinical Intake
            </div>

            <form id="intake-form" onsubmit="submitIntake(event)">
                <div class="grid-3">
                    <div class="form-group">
                        <label for="patient_name">Patient Name</label>
                        <input type="text" id="patient_name" value="Michael Scott" required>
                    </div>
                    <div class="form-group">
                        <label for="age">Age</label>
                        <input type="number" id="age" value="34" required>
                    </div>
                    <div class="form-group">
                        <label for="gender">Gender</label>
                        <select id="gender">
                            <option value="Male">Male</option>
                            <option value="Female">Female</option>
                            <option value="All" selected>All</option>
                        </select>
                    </div>
                </div>

                <div class="form-group">
                    <label for="condition">Clinical Condition</label>
                    <input type="text" id="condition" value="cystic fibrosis" placeholder="e.g. cancer, diabetes" required>
                </div>

                <div class="form-group">
                    <label for="notes">Clinical Transcript / Intake Notes</label>
                    <textarea id="notes" required>Patient Michael Scott is experiencing chest tightness. His SSN is 000-45-6789. Contact at michael@dundermifflin.com or 555-123-4567.</textarea>
                </div>

                <button type="submit" class="btn-primary">
                    <div class="loader" id="submit-loader"></div>
                    <span id="btn-text">Match Clinical Trials</span>
                </button>
            </form>

            <!-- HIPAA Sandboxing -->
            <div class="sandbox-container" id="sandbox" style="display: none;">
                <div class="sandbox-title">HIPAA Local Redaction Sandbox</div>
                <div class="sandbox-box" id="redacted-notes-box"></div>
            </div>
        </div>

        <!-- Right Panel: Matchmaker Results -->
        <div class="panel">
            <div class="panel-title">
                <svg width="20" height="20" fill="var(--secondary)" viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 17h-2v-6h2v6zm0-8h-2V7h2v4z"/></svg>
                Trial Matchmaker Ledger
            </div>

            <!-- Injection alert block -->
            <div class="alert-box" id="injection-alert" style="display: none;">
                <div class="alert-title">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="var(--red)"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-2h2v2zm0-4h-2V7h2v6z"/></svg>
                    Security Alert: Blocked Intake
                </div>
                <div id="injection-reason">Potential prompt injection attempt identified in transcript description. LLM matching execution bypassed.</div>
            </div>

            <!-- Results container -->
            <div class="results-container" id="results-ledger">
                <div style="color: var(--text-muted); text-align: center; margin-top: 5rem;">Submit a patient intake to see matched clinical trials.</div>
            </div>

            <div class="disclaimer-box" id="disclaimer" style="display: none;"></div>
        </div>

        <!-- Bottom Panel: Compliance Logs Timeline -->
        <div class="panel bottom-panel">
            <div class="panel-title">
                <svg width="20" height="20" fill="var(--primary)" viewBox="0 0 24 24"><path d="M14 2H6c-1.1 0-1.99.9-1.99 2L4 20c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z"/></svg>
                Real-Time Compliance Audit Ledger
            </div>
            <div class="timeline" id="audit-timeline">
                <div style="color: var(--text-muted); text-align: center;">Timeline starting...</div>
            </div>
        </div>
    </main>

    <script>
        // Fetch audit logs on load and every 5 seconds
        async function fetchAudits() {
            try {
                const res = await fetch('/api/audit');
                const logs = await res.json();
                const container = document.getElementById('audit-timeline');
                
                if (logs.length === 0) {
                    container.innerHTML = '<div style="color: var(--text-muted); text-align: center;">No compliance logs found.</div>';
                    return;
                }
                
                container.innerHTML = logs.map(log => {
                    const isInjection = log.action === 'Injection Blocked';
                    const localTime = new Date(log.timestamp).toLocaleTimeString();
                    return `
                        <div class="timeline-item">
                            <div class="timeline-left">
                                <span class="timeline-time">[${localTime}]</span>
                                <span class="timeline-action ${isInjection ? 'injection' : ''}">${log.action}</span>
                            </div>
                            <div class="timeline-details">
                                Patient: <strong>${log.patient}</strong> | Condition: <strong>${log.condition}</strong> | Matches: <strong>${log.matching_trials_count}</strong> | ${log.comments}
                            </div>
                        </div>
                    `;
                }).join('');
            } catch (e) {
                console.error("Failed to fetch compliance audit logs:", e);
            }
        }

        setInterval(fetchAudits, 5000);
        fetchAudits();

        async function submitIntake(event) {
            event.preventDefault();
            
            const loader = document.getElementById('submit-loader');
            const btnText = document.getElementById('btn-text');
            const sandbox = document.getElementById('sandbox');
            const sandboxBox = document.getElementById('redacted-notes-box');
            const ledger = document.getElementById('results-ledger');
            const disclaimerBox = document.getElementById('disclaimer');
            const alertBox = document.getElementById('injection-alert');
            
            // Show loader
            loader.style.display = 'block';
            btnText.style.display = 'none';
            alertBox.style.display = 'none';
            disclaimerBox.style.display = 'none';
            sandbox.style.display = 'none';
            
            const payload = {
                patient_name: document.getElementById('patient_name').value,
                age: parseInt(document.getElementById('age').value),
                gender: document.getElementById('gender').value,
                condition: document.getElementById('condition').value,
                notes: document.getElementById('notes').value
            };
            
            try {
                const res = await fetch('/api/match', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload)
                });
                
                if (!res.ok) {
                    throw new Error("HTTP Match error: " + res.status);
                }
                
                const data = await res.json();
                
                // Show local redaction sandbox if clean
                sandbox.style.display = 'block';
                
                // Redact text styling for presentation
                let redactedText = document.getElementById('notes').value;
                
                // Simple front-end highlighting matches
                redactedText = redactedText.replace(/\b\d{3}-\d{2}-\d{4}\b/g, '<span class="redacted-tag">[REDACTED SSN]</span>');
                redactedText = redactedText.replace(/\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b/g, '<span class="redacted-tag">[REDACTED EMAIL]</span>');
                redactedText = redactedText.replace(/\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b/g, '<span class="redacted-tag">[REDACTED PHONE]</span>');
                redactedText = redactedText.replace(new RegExp(payload.patient_name, "gi"), '<span class="redacted-tag">[REDACTED PATIENT NAME]</span>');
                
                sandboxBox.innerHTML = redactedText;
                
                if (data.security_flag) {
                    // Security Violation
                    alertBox.style.display = 'block';
                    ledger.innerHTML = '<div style="color: var(--red); font-weight: 600; text-align: center; margin-top: 5rem;">COMPLIANCE BLOCKED: Intake failed checkpoint.</div>';
                } else {
                    // Successful matchmaking
                    const trials = data.recommended_trials || [];
                    if (trials.length === 0) {
                        ledger.innerHTML = '<div style="color: var(--text-muted); text-align: center; margin-top: 5rem;">No matching clinical trials found for this patient profile.</div>';
                    } else {
                        ledger.innerHTML = trials.map(t => `
                            <div class="trial-card">
                                <div class="trial-header">
                                    <div class="trial-title">${t.briefTitle}</div>
                                    <span class="badge" style="background: rgba(2, 132, 199, 0.15); border-color: var(--secondary); color: var(--secondary);">${t.nctId}</span>
                                </div>
                                <div class="trial-meta">
                                    <span class="meta-tag">Phase: <strong>${t.phase || 'N/A'}</strong></span>
                                </div>
                                <div class="suitability-section">
                                    <div class="suitability-bar">
                                        <div class="suitability-fill" style="width: ${t.match_score}%"></div>
                                    </div>
                                    <span class="suitability-score">${t.match_score}% Match</span>
                                </div>
                                <div class="trial-reasons">
                                    ${t.eligibility_reasons.split('\\n').map(line => `• ${line}`).join('<br>')}
                                </div>
                            </div>
                        `).join('');
                    }
                    
                    // Show medical FDA disclaimer
                    disclaimerBox.innerText = data.disclaimer;
                    disclaimerBox.style.display = 'block';
                }
                
                // Immediately refresh audits timeline
                fetchAudits();
                
            } catch (e) {
                console.error("Match error:", e);
                ledger.innerHTML = `<div style="color: var(--red); text-align: center; margin-top: 5rem;">Error matching patient: ${e.message}</div>`;
            } finally {
                loader.style.display = 'none';
                btnText.style.display = 'block';
            }
        }
    </script>
</body>
</html>
"""
    return html_content

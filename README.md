# MedShield Concierge: HIPAA Intake & Clinical Trial Matcher

An AI-driven, compliance-first clinical trial matchmaking assistant built with the Google **Agent Development Kit (ADK)** and the **Model Context Protocol (MCP)**. This agent anonymizes patient records locally, checks study eligibility limits via public databases, and generates suitability match scores while logging structured, HIPAA-compliant audit trails.

---

## 🚀 Capstone Checklist: Course Concepts Applied

This project satisfies **all six** core agent concepts evaluated in the Capstone:

| Concept | Implementation Details |
| :--- | :--- |
| **Agent & Workflow (ADK)** | Stateful ADK workflow graph with intake parsers, routing nodes, and LLM matchmaking agents. |
| **MCP Server (Code)** | A custom local MCP Server (`medshield/mcp_server.py`) declaring tools to anonymize records, query ClinicalTrials.gov, and write logs. |
| **Antigravity (Pair Programming)** | Fully designed and implemented in partnership with **Antigravity** (AI coding companion). |
| **Security Features (Code)** | Strict local PII scrubbing (SSNs, names, phone numbers, emails, dates) and adversarial prompt injection guards. |
| **Deployability** | Formatted as a package with `pyproject.toml` and locks, ready for local execution or containerized staging. |
| **Agent Skills (CLI & Testing)** | Verified via flow simulation script `test_medshield_flow.py` running in mock integration mode. |

---

## 🗺️ System Architecture

```mermaid
sequenceDiagram
    autonumber
    actor Patient as Patient / Intake Staff
    participant AgentApp as ADK Agent Workflow
    participant Shield as HIPAA Security Checkpoint
    participant MCPServer as Custom MCP Server
    participant LLM as Gemini Matchmaker Agent
    participant Dashboard as Concierge Dashboard (UI)

    Patient->>AgentApp: Submit Patient Record JSON
    AgentApp->>Shield: Validate Intake Notes
    alt PII Found
        Shield->>Shield: Scrub & Redact SSN/CC/Phone/Email/Names
    end
    alt Injection Detected
        Shield->>MCPServer: log_audit_action (Injection Alert)
        Shield->>AgentApp: Route to Rejection (Bypass LLM)
        AgentApp->>Dashboard: Display Blocked Alert & Audit Log
    end
    AgentApp->>MCPServer: search_clinical_trials (Query Condition)
    MCPServer->>MCPServer: Fetch studies (with local database fallback)
    AgentApp->>LLM: Match redacted notes against studies
    LLM->>AgentApp: Output Suitability Match Scores
    AgentApp->>MCPServer: log_audit_action (Trials Matched)
    AgentApp->>Dashboard: Display Matches & Audit timeline
```

---

## 🚦 Setup & Execution Instructions

### Prerequisites
Make sure you have `uv` installed. If not, install it globally:
```bash
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 1. Installation
Install project dependencies and package files:
```bash
uv sync --link-mode=copy
```

### 2. Configure Environment
Create a `.env` file in the root directory:
```env
GOOGLE_GENAI_USE_VERTEXAI=False
GEMINI_API_KEY="your-api-studio-key"
```

### 3. Run Flow Scenarios Simulation
Run the flow simulator to test matching a Cystic Fibrosis patient and catching a prompt injection attack:
```bash
uv run python test_medshield_flow.py
```
This writes compliance logs directly into `medshield/.adk/audit_trail.log`.

### 4. Launch the MedShield Portal
Start the Uvicorn local dashboard web server:
```bash
uv run python -m uvicorn frontend.main:app --port 8080
```
Open **[http://127.0.0.1:8080/](http://127.0.0.1:8080/)** in your browser to view the interactive Patient Intake Sandbox, Match Suitability progress bars, and the real-time Compliance Timeline ledger.

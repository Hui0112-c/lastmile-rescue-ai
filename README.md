# LastMile Rescue AI

**LastMile Rescue AI** is a local-first, AI-assisted delivery recovery and dispatcher decision-support application. It helps dispatchers review failed delivery cases, compare recovery options, assess driver availability and make informed decisions.

The project was developed as a prototype for the AWS CendekiAwan 2026 hackathon.

## Key Features

### 1. Delivery Case Management
- View delivery exceptions and their current statuses.
- Review delivery details, customer availability windows and deadlines.
- Record dispatcher decisions and view case history.

### 2. AI-Assisted Recovery
- Analyse delivery exceptions and timing constraints.
- Generate recovery recommendations with clear conditions and explanations.
- Compare reattempt, rescheduling, reassignment and escalation options.
- Identify missing information before a decision is made.
- Use Amazon Bedrock for AI-generated explanations and dispatcher-assistant responses when configured.

### 3. Simulated Driver Tracking
- View driver positions on an interactive map.
- Select drivers and focus on specific delivery cases.
- Review illustrative driver movement and delivery information.
- Display a clear simulated-tracking disclaimer.

### 4. Driver Comparison
- Compare the original driver with available alternative-driver information.
- Review estimated arrival times, customer windows and delivery deadlines.
- Identify timing conflicts and information that requires verification.
- Avoid recommending reassignment when alternative-driver information is insufficient.

### 5. Driver Performance Analytics
- Review driver workload, remaining stops and parcels.
- Compare operational availability and estimated travel information.
- View illustrative delivery performance indicators and trends.
- Distinguish simulated historical performance figures from current operational information.

### 6. Driver Operations Centre
- **Recovery What-If Simulator:** Compare possible recovery scenarios.
- **Business Impact Estimator:** Review estimated travel time, workload and delivery timing implications.
- **Smart Recovery Timeline:** Review recorded case events, dispatcher decisions and pending stages.

### 7. Human Approval Workflow
- Record dispatcher decisions.
- Track cases awaiting approval.
- Maintain case history for review.
- Require human approval before any recovery action is considered confirmed.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, JavaScript |
| Interactive map | Leaflet, React-Leaflet, OpenStreetMap tiles |
| Backend | Python, FastAPI |
| Database | SQLite |
| AI integration | Amazon Bedrock Converse API |
| AI model | Claude Haiku 4.5 (configurable) |
| Testing | Pytest, Vite production build |

## System Architecture

The application uses a local frontend and backend architecture.

1. **React frontend:** Displays delivery cases, driver information, analytics and recovery workflows.
2. **FastAPI backend:** Handles API requests, case management and recovery assessments.
3. **Python decision logic:** Performs deterministic timing checks and recovery guardrail assessments.
4. **SQLite database:** Stores local development data, cases and recorded decisions.
5. **Amazon Bedrock:** Provides AI-generated explanations and dispatcher-assistant responses when enabled.

The application can run locally without making AWS calls when configured for demo AI mode.

## Requirements

- Windows 10/11
- Python 3.11 or later
- Node.js 20 or later
- npm
- PowerShell

## 1. Backend Setup

Open PowerShell in the project root directory:

```powershell
cd .\backend
```

Create and activate the virtual environment:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If this is a fresh setup, create the environment file:

```powershell
Copy-Item .env.example .env
```

Start the backend:

```powershell
uvicorn app.main:app --reload
```

Backend URL: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

If PowerShell blocks virtual environment activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 2. Frontend Setup

Open a second PowerShell window in the project root directory:

```powershell
cd .\frontend
```

Install frontend dependencies:

```powershell
npm install
```

Start the development server:

```powershell
npm run dev
```

Open the URL printed by Vite, normally:

http://localhost:5173

## 3. Amazon Bedrock Configuration

The application supports Amazon Bedrock through the Converse API.

Before enabling Bedrock:

- Confirm that the AWS Sandbox is active.
- Check the current sandbox budget, billed amount and predicted spend.
- Confirm that the required Bedrock model is available.
- Complete the Anthropic use-case form if required.
- Authenticate using the credential process supported by the sandbox.

Example configuration in `backend/.env`:

```env
AI_MODE=bedrock
AWS_REGION=ap-southeast-5
BEDROCK_MODEL_ID=global.anthropic.claude-haiku-4-5-20251001-v1:0
```

The model ID can be changed to another supported model or inference profile.

For local demo mode, configure:

```env
AI_MODE=demo
```

Do not place AWS credentials in source code, `.env`, screenshots or GitHub. Use the temporary credential process provided by the AWS Sandbox.

After refreshing temporary credentials, restart the backend so it uses the refreshed credentials.

Check AWS usage periodically when testing Bedrock to avoid unnecessary costs.

## 4. Demo Data

The backend uses fictional delivery cases and driver information for local development.

The prototype includes manually supplied delivery information such as:

- Delivery exception reasons
- Customer availability windows
- Delivery deadlines
- Driver locations
- Remaining stops and parcels
- Estimated travel durations
- Alternative-driver information, where supplied

Use the available cases in the dashboard to explore the application's workflows.

## 5. Testing

### Backend tests

Run from the project root:

```powershell
cd .\backend
.\.venv\Scripts\python.exe -m pytest
```

The current backend test suite has passed **29 tests**.

### Frontend production build

Run from the project root:

```powershell
cd .\frontend
npm run build
```

The frontend production build has completed successfully.

## 6. Current Implementation Boundaries

This project is a prototype for dispatcher decision support, not a production courier management system.

- **Simulated tracking:** Driver coordinates and movement are illustrative and are not connected to live GPS.
- **Simulated delivery data:** Cases and driver information are fictional or manually supplied demo data.
- **No live courier integration:** The application does not connect to real courier platforms or delivery systems.
- **No automatic assignment:** The application does not automatically assign or reassign drivers.
- **No automatic customer communication:** Customer messages are drafts only and are not sent.
- **No automatic rescheduling:** Customer arrangements must be verified and approved by a dispatcher.
- **No real financial savings calculation:** The Business Impact Estimator focuses on timing and workload rather than claiming monetary savings.
- **Illustrative performance analytics:** Historical delivery metrics and trends are simulated sample figures, not verified driver records.
- **Local database:** SQLite is used for local development. DynamoDB migration and production deployment are outside the current implementation.
- **Human approval:** Recovery recommendations are decision support only. Dispatchers remain responsible for verifying information and approving decisions.

## 7. Project Safety Principles

LastMile Rescue AI follows these principles:

1. Do not invent missing delivery or driver information.
2. Identify conditions that require further verification.
3. Do not assume that reattempting delivery is always the best option.
4. Do not recommend reassignment without sufficient alternative-driver information.
5. Escalate cases when timing conflicts or missing information prevent a reliable decision.
6. Require dispatcher approval before confirming a recovery action.

---

**LastMile Rescue AI**  
AI-assisted delivery recovery with human decision-making at the centre.
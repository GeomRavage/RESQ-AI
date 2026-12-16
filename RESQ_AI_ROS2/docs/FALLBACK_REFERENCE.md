# RESQ AI | GeomRavage
RoboCraft 2.0.0 — Phase Two, Emergency & Crisis Management Track.

**Local demonstration only.** The system uses team-editable generated scenes and fictional resources. It never calls emergency services. It is not a validated emergency detector or a production deployment. Use only on a trusted local computer; no authentication or remote access is provided.

## Run from a clean machine
Requirements: Python 3.11–3.13 recommended, browser with WebM support (Chrome/Firefox), and internet for first dependency installation only. Tested here on Linux with Python 3.13.5, OpenCV 4.13.0 and NumPy 2.3.5; Python versions on other platforms must be verified by the team. No ROS 2, GPU, credentials, or paid APIs required.

Linux / macOS:
```sh
cd RESQ_AI_Phase_Two
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```
Windows PowerShell (from the extracted folder):
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```
Open **http://127.0.0.1:8765**. The separate tool service runs on 127.0.0.1:8766. Keep the terminal open. Ctrl+C stops both processes. After installation, internet is unnecessary. If ports are busy, set `RESQ_PORT` and `RESQ_TOOL_PORT` to two free ports before running. If a codec fails, install an OpenCV wheel with FFmpeg support; test `python tests/check.py` before the session. On Linux, use `python3.12` instead of `python3` if your default Python has no compatible wheels.

## Judge's first case (approximately 3–5 minutes)
1. Start on a fresh runtime. Keep **Assess & coordinate response**, Z1 Market Junction, Road collision, seed 42. Click **Analyze camera**. Play the generated clip.
2. Read the evidence: P2, possible collision, medical and traffic support. Open Agent decision trace and Real HTTP tool calls. Confirm Test messages = 0.
3. Inspect the map and ETA. Click **Approve & send test requests**. Two actual test inbox records are written by the separate HTTP tool. Acknowledge one message.
4. Under Reassess, select **New smoke / fire evidence**. Click **Reassess same incident**. Verify same ID, P1, additional firefighting/rescue, and no new messages before approval. Approve the new revision. Four new test requests appear.
5. In Resource status, expand the selected fire unit and mark it unavailable. The agent recomputes routes, chooses an alternative if available and requires fresh approval. Reject the proposal to demonstrate that no additional messages are sent. Close the incident only with the human closure button.

## New input / failure cases
- Select a different zone and seed (0–1,000,000), choose shop fire, overturned vehicle, normal traffic or ambiguous steam. The generator creates fresh pixels; detector receives only video. Normal/steam do not permit dispatch. Choose **Inspect evidence only** for a distinct goal with no dispatch plan even on a detected emergency.
- Create two incidents; queue orders P1 before P2. Assigned units are excluded from other incidents. If no required service is available, the agent blocks dispatch and shows missing resources. Restore an unavailable unit to trigger replanning. No automatic reassignment of another incident's active unit.
- Use Edit unit selection to select different eligible units, save a new revision, then approve or reject. Old revisions cannot be approved. Do not mark an assigned unit available; close its incident first or mark it unavailable to model a failure.
- Tool process interruption: the app returns a visible warning and blocks unapproved dispatch. Stop both processes and restart; reassess to create a fresh plan. Database records persist. If the launcher exits, check terminal errors and port availability.

## Tests and reproducibility
Run from the project root after installing dependencies:
```sh
python tests/check.py
```
The script launches isolated HTTP services on ports 18765/18766 and uses a temporary database. It does not modify your demonstration data. `python tests/check.py --report` overwrites `docs/test_results.json` with your own results. See the included report for the container run. The test cases share the synthetic generator; no claims of real camera accuracy or manual time savings are made.

To reset demo, stop both processes, then rename/delete `runtime/` (contains generated videos and the local database). Restart to seed 8 fictional units. Do not reset if you need the existing evidence or audit log.

## Architecture and source
- `run.py`: starts local dashboard and external tools processes.
- `resq/app.py`: goal intake, approval state, incident versioning, status updates.
- `resq/agent.py`: symbolic search engine over action preconditions/effects, recomputes after observations; selectable goals and evidence-dependent planning.
- `resq/vision.py`: procedural camera scene generator + independent OpenCV pixel detector. No real footage; not a trained model.
- `resq/tools_service.py`: real HTTP registry/resource lookup, Dijkstra routing, transactional test inbox delivery; `resq/store.py`: SQLite state and audit.
- `resq/dashboard.html`: dashboard, queue, approval, route map, inboxes, logs.
- `data/network.json`: 3 fictional zones, 5 nodes, 6 edges, 8 units.
- `docs/`: 2-page technical description, data statement, test results and submission checklist.

## Safety / scope
A trusted human operator approves the exact pending revision. The tool server validates status, version and unit availability in a transaction before persisting delivery. It does not call public services. No real personal data, face or plate recognition, diagnostic/medical advice, or real routing. Prototype limitations: no camera upload/live CCTV, no production identity/access controls, no trained real-world detector, no hospital endpoint, no manual baseline study, no continuous asynchronous stream monitoring (operator submits a new clip to reassess), no ROS 2 or robot actuation. Multiple incidents are not a validated real resource optimization system. Source is a starter implementation; the team must review, adapt, run on another device, and understand every component before submission.

## Repository / submission
Publish the entire reviewed project in your own repository, with `runtime/` and secrets excluded. For a private repository, grant judging committee access. Do not claim the repository exists before creating it. Submit the local ZIP or repository link, README, two-page PDF, data statement, and the genuine screen recording (<=10 min). The video is intentionally not included here. See `docs/SUBMISSION_CHECKLIST.md`.

Verification status: the API integration suite and synthetic evaluation passed in the build environment. JavaScript syntax was checked with Node. Browser navigation to localhost was blocked by the build environment's administrator policy, so interactive browser rendering and playback still require a real team-machine check. No recording or hosted repository was produced.

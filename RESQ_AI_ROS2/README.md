# RESQ AI | GeomRavage
**RoboCraft 2.0.0 — Phase Two | Emergency & Crisis Management**

RESQ AI links a fictional three-zone Gazebo city to a ROS 2 image pipeline, a symbolic goal-directed emergency coordination agent, a dispatcher dashboard and an independent localhost test-department service. All incidents, road networks and units are fictional. **Never connect this prototype to actual CCTV or emergency services.**

## 1. Status and scope
The Python backend and its synthetic fallback passed 19 integration checks; 30 controlled generated scenes passed the expected priority checks. The additional camera-ingestion path passed 17 checks using generated 2D proxy frames (not actual Gazebo footage). ROS 2, Gazebo, camera bridge, staged scene movements and actual sensor appearance must be verified on your Ubuntu machine. Thresholds may need calibration. No real-world accuracy or time savings are claimed. No recording is provided; record the real run after testing.

## 2. Full installation (Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic)
ROS 2 Jazzy and Gazebo Harmonic are the supported target, not Gazebo Classic. Use native Ubuntu or an Ubuntu VM with working 3D graphics. On Windows, use Ubuntu with GPU/GUI support or use fallback. Fedora/CachyOS are not the supported ROS setup for this deadline. Install ROS 2 Jazzy from the official Ubuntu instructions: https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html . Then:

```bash
sudo apt update
sudo apt install ros-jazzy-ros-gz python3-opencv python3-numpy python3-venv curl
source /opt/ros/jazzy/setup.bash
ros2 pkg list | grep ros_gz
gz sim --version
cd RESQ_AI_ROS2
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tests/check.py
.venv/bin/python tests/check_camera.py
```

The backend uses the venv. The camera node deliberately uses `/usr/bin/python3` with apt's ROS 2 and OpenCV packages, avoiding ROS/Python ABI mismatches. All processes use the same local `RESQ_RUNTIME` directory (default `runtime/`). No keys or paid API are required. Internet is only needed to install dependencies.

## 3. Start everything
From the extracted project root in an Ubuntu desktop terminal:
```bash
bash simulation/start_all.sh
```
Open the dispatcher at **http://127.0.0.1:8765** and the independent department receiving console at **http://127.0.0.1:8766/departments**. Gazebo should open. Wait until the dashboard shows live camera frames and the zones show LIVE. If running a server-only graphical environment, `bash simulation/start_all.sh -s --headless-rendering` may work with EGL; verify cameras rather than assuming headless rendering is available.

For manual debugging (four separate terminals, same project root):
```bash
.venv/bin/python run.py
# terminal 2 (source ROS first)
source /opt/ros/jazzy/setup.bash
bash simulation/start_gazebo.sh
# terminal 3
source /opt/ros/jazzy/setup.bash
bash simulation/bridge.sh
# terminal 4
source /opt/ros/jazzy/setup.bash
/usr/bin/python3 simulation/camera_node.py
```

Check topics:
```bash
ros2 topic list
ros2 topic hz /resq/Z1/image
ros2 topic info /resq/Z1/image -v
```
If there are no frames, check `gz topic -l` and `runtime/logs/{gazebo,bridge,camera}.log`. Confirm bridge names exactly match `/resq/Z1/image`, `/resq/Z2/image`, `/resq/Z3/image`. Use `ros2 run rqt_image_view rqt_image_view` if installed for direct sensor inspection. If codec fails, verify apt OpenCV can encode VP8 WebM. See `docs/COMMISSIONING.md` for calibration and acceptance tests.

## 4. Judge's first live case: collision then escalation
Open another terminal in the root, source ROS 2, and run:
```bash
source /opt/ros/jazzy/setup.bash
python3 simulation/scenario.py escalation --zone Z1
```
1. Gazebo moves two cars together in stages. The camera publishes real rendered image frames; the agent does not receive the scenario name or poses.
2. Wait for P2 / pending. Verify medical and traffic units, image evidence, uncertainty and route calculations. Verify department inboxes contain no requests for this revision.
3. Click **Approve & send test requests**. Two requests appear in the separate console. Acknowledge them in the dispatcher.
4. Return to the scenario terminal and press Enter. The script adds a visible orange fire and gray smoke near the collision. The camera agent should automatically revise the same incident to P1 with medical, traffic, fire and rescue. Verify no additional messages until you approve this revision.
5. Approve the P1 plan. The four revised requests appear in department inboxes with the same incident ID. Mark the active fire unit unavailable; the agent replans with another unit, if available, and requires new approval. Reject to show that no additional dispatch takes place.
6. Close the incident by human decision. Reset the scene with `python3 simulation/scenario.py reset --zone Z1` and wait for a normal camera window before starting a new incident in Z1.

## 5. Other scenarios (all actual Gazebo scene scripts)
Run `python3 simulation/scenario.py NAME --zone Z1` in a sourced terminal. For independent cases, close the prior incident, reset the zone and wait for no cues. Choose other zones to demonstrate competing incidents. All expected outcomes below are acceptance targets, not certified Gazebo results.

| NAME | Scene | Expected response |
|---|---|---|
| `normal` | Vehicles pass in separate lanes | NONE; no incident or dispatch |
| `collision` | Two cars meet and stop | P2; medical + traffic |
| `collision-fire` | Collision, then immediate visible fire | P1; medical + traffic + fire + rescue (may first show P2 during approach) |
| `escalation` | Collision, then fire on Enter | P2 to P1, same incident; new approval |
| `add-fire` | Add fire to an existing scene | P1 revision; used for manual escalation |
| `fire` | Independent shop fire | P1; fire + rescue + medical |
| `steam` | Ambiguous gray plume | P3 review; no dispatch |
| `overturned` | Car tipped on its side | P1; rescue + medical + traffic |
| `simultaneous` | Z1 collision and Z2 shop fire | P1 first in queue; different resource assignments |
| `reset` | Restore safe baseline | No automatic incident closure |

The vehicles and hazards are simple procedural SDF geometry with staged poses; no physics-validated collision, combustion or realistic smoke simulation. Smoke/fire are visible colored geometry. The camera detector analyzes color, shape and proximity over multiple frames. This is a controlled-world vision MVP, not a trained real-world detector.

## 6. Human supervision and external tools
The agent searches over action preconditions/effects, selects tools based on its goal and pixel evidence, checks actual resource availability and calculates Dijkstra paths on a fictional graph. Its registry, resource, routing and test notification tools are served by a separate HTTP process. Persistent SQLite messages and the independent receiving console provide a verifiable effect outside the agent. Approval is enforced server-side for the exact incident revision; edit, reject, close, unit changes and fresh hazards are audited. A missing required resource blocks dispatch. Only humans close incidents; absence of visible hazard cannot prove safety. A normal image must be seen before the same closed hazard can reopen. One open live incident per camera zone is a deliberate MVP limit. No real dispatch, authentication, hospital integration, identity analysis or production use.

## 7. Independent fallback (without ROS/Gazebo)
If the simulation cannot run, start `.venv/bin/python run.py` (Windows: `.venv\Scripts\python.exe run.py`). Choose a synthetic scene from the dispatcher controls, choose a zone and click Analyze camera. The fallback generates independent 2D clips, not Gazebo footage. Use the reassessment dropdown to add fire to the same case. Never present fallback footage as live Gazebo. More fallback details: `docs/FALLBACK_REFERENCE.md` (original backend instructions; folder name differs).

## 8. Team division
- Robotics engineer: `simulation/` — world, camera positioning, scene motion, Gazebo rendering, ROS 2 bridge and camera topic validation.
- Agent engineer: `resq/` — vision calibration, camera ingestion, symbolic planner, routing, database, approval and dashboard; jointly test integration.
- Both: review implementation, verify new scenarios, record real screen video, publish repository with committee access, update technical/data PDFs if implementation changes. Guide prohibits ready-made projects without substantial team development. This is an AI-assisted implementation foundation, not proof of team contributions.

## 9. Submission artifacts and tests
`docs/` contains the updated two-page technical description, data statement, test results, commissioning checklist, scenario matrix and submission checklist. `runtime/` is generated locally and excluded from git. To start with a clean state, stop all processes and set a new empty runtime directory, e.g. `export RESQ_RUNTIME="$PWD/runtime/demo2"` before running. Never delete live operational data; all data in this prototype is fictional. Do not publish secrets or real personal data. Repository publication and actual video recording remain team tasks. Deadline: 15 December 2026, 11:59 PM Jordan time.

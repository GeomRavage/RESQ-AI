#!/usr/bin/env bash
# Ubuntu 24.04 / ROS 2 Jazzy / Gazebo Harmonic. Run from a normal desktop session.
set -eo pipefail
cd "$(dirname "$0")/.."
if [[ ! -f /opt/ros/jazzy/setup.bash ]]; then echo 'Install ROS 2 Jazzy first (see README).'; exit 1; fi
source /opt/ros/jazzy/setup.bash
set -u
for cmd in ros2 gz; do command -v "$cmd" >/dev/null || { echo "$cmd is missing"; exit 1; }; done
[[ -x .venv/bin/python ]] || { echo 'Create .venv and install requirements (see README).'; exit 1; }
/usr/bin/python3 -c 'import rclpy,cv2,numpy' || { echo 'Install python3-opencv and python3-numpy with apt.'; exit 1; }
export RESQ_RUNTIME="${RESQ_RUNTIME:-$PWD/runtime}"
export RESQ_PORT="${RESQ_PORT:-8765}" RESQ_TOOL_PORT="${RESQ_TOOL_PORT:-8766}"
mkdir -p "$RESQ_RUNTIME/logs"
pids=()
cleanup(){ trap - EXIT INT TERM; for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done; wait || true; }
trap cleanup EXIT
trap 'exit 130' INT TERM
.venv/bin/python run.py > "$RESQ_RUNTIME/logs/backend.log" 2>&1 & pids+=("$!")
ready=false
for j in {1..60}; do if curl -fsS "http://127.0.0.1:$RESQ_PORT/health" >/dev/null 2>&1; then ready=true; break; fi; sleep .25; done
$ready || { echo 'Backend not ready; check logs.'; exit 1; }
bash simulation/start_gazebo.sh "$@" > "$RESQ_RUNTIME/logs/gazebo.log" 2>&1 & pids+=("$!")
bash simulation/bridge.sh > "$RESQ_RUNTIME/logs/bridge.log" 2>&1 & pids+=("$!")
/usr/bin/python3 simulation/camera_node.py > "$RESQ_RUNTIME/logs/camera.log" 2>&1 & pids+=("$!")
echo "Dashboard: http://127.0.0.1:$RESQ_PORT"
echo "Departments: http://127.0.0.1:$RESQ_TOOL_PORT/departments"
echo "Wait for LIVE camera status before starting scenario. Logs: $RESQ_RUNTIME/logs/"
echo 'New terminal: source /opt/ros/jazzy/setup.bash; python3 simulation/scenario.py escalation'
while true; do
 for pid in "${pids[@]}"; do if ! kill -0 "$pid" 2>/dev/null; then echo 'A process stopped. Inspect logs.'; exit 1; fi; done
 sleep 2
done

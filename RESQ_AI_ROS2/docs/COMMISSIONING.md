# Live simulation commissioning (required before submission)

The development environment did not have ROS 2 or Gazebo installed. The tests in this package do **not** certify the live stack. Run these on the intended judging laptop and document results honestly.

| Check | Pass condition | Status |
|---|---|---|
| ROS/Gazebo startup | Gazebo opens; all three cameras publish | Not run |
| Frame decode | Dashboard previews visible and live; no encoding errors | Not run |
| Normal traffic | No emergency request / no false P1/P2 | Not run |
| Collision | P2, medical + traffic, approval pending | Not run |
| Collision with fire | P1, four services; new revision if first P2 | Not run |
| Shop fire | P1, fire + rescue + medical | Not run |
| Ambiguous steam | P3, no dispatch | Not run |
| Rollover | P1, medical + traffic + rescue | Not run |
| Simultaneous | Two incident IDs and priority queue | Not run |
| Approval / rejection | Separate console receives only approved requests | Not run |
| Unseen input | Judge changes zone or scene, agent adapts | Not run |
| Clean machine | Second member follows README unaided | Not run |

## Calibrate the camera detector
1. Run Gazebo and inspect the live previews. Save the incident WebM from `runtime/clips/` for each case (or capture normal images from `runtime/preview/`). If camera is not pointing downward, adjust its SDF pose in `simulation/make_world.py`, then regenerate with `python3 simulation/make_world.py` while simulation is stopped.
2. Run `python simulation/inspect_clip.py runtime/clips/<clip>.webm` from the backend venv. It prints the per-flag frame counts and displays the exact HSV masks used by the detector in a contact sheet. Inspect visually.
3. Tune `resq/vision.py: detect_gazebo` thresholds based on the actual camera material rendering and car geometry; do not use scenario names as detector inputs. The generated world is intentionally color-coded. Validate again on different zones and scene variations. False positives can be caused by gray building surfaces, lighting, or moving cars passing close together.
4. If automatic detection is unreliable, state that limitation and use the 2D fallback to demonstrate the working agent, not a prewritten Gazebo event label.
5. Measure the full human-approved workflow against manual review with the same cases and record actual time measurements. No live benchmark has been completed.

## Operational troubleshooting
- `gz service -l | grep /world/resq_city/set_pose` must list the pose service. If pose changes do not work, verify Harmonic version and UserCommands plugin. Scene motion is kinematic. Use the supplied scenario terminal, not a hardcoded emergency-label publisher.
- If no frames: `gz topic -l`, `ros2 topic list`, `ros2 topic hz /resq/Z1/image`. Check Gazebo log for OGRE2/EGL errors. Use a hardware-accelerated Ubuntu desktop.
- Camera node and backend must use identical `RESQ_RUNTIME` and `RESQ_PORT`. Both services must be localhost. Port 8766 is the department console by default.
- If a camera feed goes stale, do not infer safety. The dashboard reports stale observations; no automatic cancellation or closure. A human may stop or reject the pending plan. Runtime should never be exposed to an untrusted network.

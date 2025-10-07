# Smart Traffic Management

## This repo contains simulation code of Smart traffic management system

### Summary

- **Purpose**: Simulates a 4-way intersection with adaptive signal timing using Pygame.
- **Core**: One script `simulation.py` plus image assets under `images/`.
- **Key pieces**:
  - `TrafficSignal`: Stores red/yellow/green timings.
  - `Vehicle` sprites: Spawn by direction/lane, move, queue, and turn with spacing rules.
  - Global state: Per-direction queues, positions, stop lines, counts.
- **Adaptive logic**: Before the next signal turns green, it counts queued vehicles by type and sets the green time using weighted service times, clamped to min/max.
  - Current bounds: minimum green = 5 seconds; maximum green = value set in `simulation.py`.
- **Concurrency**: Threads for simulation time, signal cycling, and vehicle generation; the main loop renders and updates movement.
- **UI**: Background map, signal icons with timers (GO/SLOW/STOP), per-approach vehicle counts, and elapsed time.
- **Run**: `pip install pygame` then `python simulation.py` from `Smart-Traffic-Management/`.

### Emergency preemption

- Press keys 1–4 during the simulation window to request emergency green for approaches 1–4 (right, down, left, up). The controller will shorten current green/yellow and prioritize the requested approach.

### New features added

- **Ambulance vehicle type**:
  - Sprite file expected at `images/<direction>/ambulance.png`.
  - Higher speed than normal vehicles; ignores signals and spacing.
- **Spawn ambulance via keys (1–4)**:
  - Press 1,2,3,4 to spawn an ambulance on right, down, left, up respectively.
  - The ambulance now spawns behind the current queue (like normal vehicles) and moves immediately.
- **Ambulance priority without stopping others**:
  - While an ambulance is active, only vehicles from other approaches are prevented from crossing their stop line; vehicles already inside the intersection continue to clear.
  - Priority auto-releases once the ambulance passes the intersection; controller returns to adaptive timing.
- **Hold green only for ambulance approach**:
  - If the ambulance’s approach is not green, the controller switches to it immediately.
  - While active on that approach, the green timer is held so the signal stays green only until the ambulance passes; then normal countdown resumes.
- **Timer robustness**:
  - Signal timers are clamped to never go negative; red is computed safely during phase changes.
  - Minimum green duration enforced at 5 seconds; density-based time is still used within bounds.

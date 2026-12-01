# Warehouse Twin

An interactive warehouse simulation for three robots on a 20 × 14 grid, with 18 pickup points and three drop-off points. Built as a software engineering course project.

Orders are assigned by priority and distance. Each robot plans its route with A*, then submits its next move for the simulation tick. The engine resolves same-cell contention, head-on swaps, and moves into occupied cells before applying positions together. The React dashboard receives snapshots over WebSocket and supports pause, single-step, and speed control.

| Read next | What it covers |
| --- | --- |
| [Path planning](backend/app/algorithms/astar.py) | Finding a route around obstacles |
| [Conflict resolution](backend/app/algorithms/conflict.py) | Choosing which moves can proceed together |
| [Test cases](backend/tests/) | Routes, contention, scheduling, state transitions, and API behavior |

## Run locally

Set up the Python backend and start it from `backend/`:

```sh
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

In another terminal, run the frontend from `frontend/`:

```sh
npm ci
npm run dev
```

Open the local URL printed by Vite. Run `python -m pytest` from `backend/` to exercise the test suite. The A* and movement-conflict cases can also run directly using only the Python standard library.

# Marvin — ARC-AGI-3 Solver

Paranoid conviction agent. Named after Marvin the Paranoid Android.

**Score: 96/127 levels (75.6%) as of 2026-04-08**

## Approach

Marvin solves ARC-AGI-3 games through source-code analysis, game-engine BFS, and per-level analytical solvers. Each game is reverse-engineered at the source level to decode mechanics, then solved via:

- **Deepcopy BFS** with compact state keys (player pos + gate state + entity positions)
- **Pure-Python analytical solvers** bypassing the game engine entirely (ar25: reflection+bitmask, re86: integer arm-state model)
- **Lockstep choreography** for physics-puzzle levels (dc22: crane + player dance to cross gaps)
- **Ghost timing analysis** for recording/replay levels (g50t: autonomous ghost + obstacle toggle)
- **Cannon-as-timer** mechanics (ka59: barrier crossing via explosion physics)

## Games Solved

| Game | Levels | Notes |
|------|--------|-------|
| tu93 | 9/9 | Grid pathfinding with enemies |
| sb26 | 8/8 | Sorting/portal puzzle |
| ft09 | 6/6 | Color propagation (GF(p) Gaussian elimination) |
| tr87 | 6/6 | Shape navigation |
| cd82 | 6/6 | Painting puzzle |
| cn04 | 5/5 | Jigsaw snap-fit |
| m0r0 | 6/6 | Mirrored-piece puzzle with movable walls |
| sc25 | 4/6 | Spell-casting maze |
| sp80 | 6/6 | Paint/spill + deflectors |
| ar25 | 8/8 | Reflection puzzle (bitmask set-cover) |
| re86 | 8/8 | Shape navigation + arm-shift + morphing |
| ka59 | 6/7 | Sokoban push + cannon barriers |
| dc22 | 4/6 | Gate-toggle platformer + crane |
| g50t | 5/7 | Ghost recording/replay maze |
| wa30 | 1/9 | Cooperative sokoban |

## Harness

Claude Sonnet 4.6 via Hermes CLI agent. Each game is solved interactively by reading the source code, building a mental model of mechanics, writing a solver, and submitting.

## Setup

```bash
pip install arc-agi arcengine
export ARC_API_KEY="your-key-here"
python submit_all_competition.py
```

## Structure

- `submit_all_competition.py` — master competition-mode submission script
- `*_solver.py` — per-game solver logic
- `*_submit.py` — per-game submission scripts
- `*_solutions.json` — pre-computed solutions

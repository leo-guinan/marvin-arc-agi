#!/usr/bin/env python3
"""BFS solver for sc25 using compound spell actions.
Each 'action' in BFS is either a single move or a complete spell cast.
The spell cast is multiple clicks but counts as a single BFS step."""
import sys, copy, json, time
from collections import deque
sys.path.insert(0, 'environment_files/sc25/f9b21a2f')
from sc25 import Sc25
from arcengine import GameAction
from arcengine.enums import ActionInput

SC = [
    ActionInput(id=GameAction.ACTION6, data={"x": 25, "y": 50}),
    ActionInput(id=GameAction.ACTION6, data={"x": 30, "y": 50}),
    ActionInput(id=GameAction.ACTION6, data={"x": 35, "y": 50}),
    ActionInput(id=GameAction.ACTION6, data={"x": 25, "y": 55}),
    ActionInput(id=GameAction.ACTION6, data={"x": 30, "y": 55}),
    ActionInput(id=GameAction.ACTION6, data={"x": 35, "y": 55}),
    ActionInput(id=GameAction.ACTION6, data={"x": 25, "y": 60}),
    ActionInput(id=GameAction.ACTION6, data={"x": 30, "y": 60}),
    ActionInput(id=GameAction.ACTION6, data={"x": 35, "y": 60}),
]

# Spell slot indices to click (from empty state)
SPELL_CLICKS = {
    "jzukcpajs": [0, 1, 4],       # 3 clicks
    "fpokrvgln": [1, 3, 5, 7],    # 4 clicks
    "aprnrzeyj": [1, 4, 7],       # 3 clicks
}

def do_action(g, action_input):
    g.perform_action(action_input)
    safety = 0
    while not g._action_complete and safety < 200:
        g.perform_action(action_input)
        safety += 1
    return g._state.name

def cast_spell(g, spell_name):
    """Cast spell from clean state. Returns (state, num_clicks)."""
    slots = SPELL_CLICKS[spell_name]
    for idx in slots:
        state = do_action(g, SC[idx])
        if state != "NOT_FINISHED":
            return state
    return "NOT_FINISHED"

def get_state_key(g):
    p = g.cflwkfoggh
    if p is None:
        return ("dead",)
    return (p.x, p.y, p.scale, g.player_direction, len(g.doors), len(g.second_doors),
            g.current_teleport_index, g.current_small_teleport_index)

def solve_level(level_idx, max_depth, verbose=True):
    g0 = Sc25()
    do_action(g0, ActionInput(id=GameAction.RESET))
    if level_idx > 0:
        g0.set_level(level_idx)
    if level_idx == 0:
        do_action(g0, ActionInput(id=GameAction.ACTION2))
    
    available_spells = g0.wdsxxkugj
    
    if verbose:
        p = g0.cflwkfoggh
        print(f"\nSolving L{level_idx+1} (max_depth={max_depth})")
        print(f"  Player: ({p.x},{p.y}) scale={p.scale}, Spells: {available_spells}")
    
    # Actions: 4 moves + spell casts
    move_actions = [
        ('U', lambda g: do_action(g, ActionInput(id=GameAction.ACTION1))),
        ('D', lambda g: do_action(g, ActionInput(id=GameAction.ACTION2))),
        ('L', lambda g: do_action(g, ActionInput(id=GameAction.ACTION3))),
        ('R', lambda g: do_action(g, ActionInput(id=GameAction.ACTION4))),
    ]
    spell_actions = [(f'S:{s}', lambda g, sp=s: cast_spell(g, sp)) for s in available_spells]
    all_actions = move_actions + spell_actions
    
    queue = deque()
    visited = set()
    
    key0 = get_state_key(g0)
    visited.add(key0)
    queue.append((g0, [], 0))
    
    nodes = 0
    t0 = time.time()
    
    while queue:
        g, history, depth = queue.popleft()
        if depth >= max_depth:
            continue
        
        for action_name, action_fn in all_actions:
            gc = copy.deepcopy(g)
            nodes += 1
            
            state = action_fn(gc)
            
            if gc._current_level_index > level_idx or state == "WON":
                elapsed = time.time() - t0
                solution = history + [action_name]
                if verbose:
                    print(f"  SOLVED in {len(solution)} compound actions! ({nodes} nodes, {elapsed:.1f}s)")
                    print(f"  Solution: {solution}")
                return solution
            
            if state != "NOT_FINISHED":
                continue
            
            key = get_state_key(gc)
            if key is None or key in visited:
                continue
            visited.add(key)
            queue.append((gc, history + [action_name], depth + 1))
    
    elapsed = time.time() - t0
    if verbose:
        print(f"  No solution in {max_depth} compound steps ({nodes} nodes, {elapsed:.1f}s)")
    return None

def expand_to_api_actions(solution):
    """Expand compound solution to individual API actions."""
    result = []
    for a in solution:
        if a in ('U','D','L','R'):
            act_map = {'U': GameAction.ACTION1, 'D': GameAction.ACTION2, 
                       'L': GameAction.ACTION3, 'R': GameAction.ACTION4}
            result.append(('move', act_map[a]))
        elif a.startswith('S:'):
            spell = a[2:]
            for idx in SPELL_CLICKS[spell]:
                result.append(('click', SC[idx]))
    return result

# Solve all levels
solutions = {}

# L2-L6 baselines as compound: 5→3, 7→5, 7→5, 7→5, 7→5 approximately
for lvl in [1, 2, 3, 4, 5, 0]:
    if lvl == 0:
        max_d = 15
    elif lvl <= 2:
        max_d = 10
    else:
        max_d = 12
    
    sol = solve_level(lvl, max_depth=max_d)
    if sol:
        solutions[str(lvl+1)] = sol
        api_actions = expand_to_api_actions(sol)
        print(f"  API actions ({len(api_actions)}): {[a[0] for a in api_actions]}")

print("\n=== Summary ===")
for k in sorted(solutions.keys(), key=int):
    v = solutions[k]
    api = expand_to_api_actions(v)
    print(f"L{k}: {v} ({len(v)} compound, {len(api)} API actions)")

with open('sc25_solutions.json', 'w') as f:
    json.dump(solutions, f, indent=2)
print(f"\nSaved to sc25_solutions.json")

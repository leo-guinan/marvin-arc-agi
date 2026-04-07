#!/usr/bin/env python3.12
"""
BFS solver for M0r0 game - all 6 levels.

Mechanics:
- 2 dots move simultaneously with x-mirrored directions
  idtiq: (dx, dy), crkfz: (-dx, dy)
- Adjacent crossing swap detection -> merges to midpoint -> pairing
- Gates, wyiex hazards, cvcer selectors for solo movement
- Level advances when all dots are paired
"""

import sys
import os
import json
import time
import copy
from collections import deque

sys.path.insert(0, os.path.expanduser("~/clawd/arc-agi-agent/environment_files/m0r0/dadda488"))

from m0r0 import M0r0
from arcengine import GameAction, GameState
from arcengine.enums import ActionInput, InteractionMode

PIECE_NAMES = [
    "qzfkx-ubwff-idtiq",
    "qzfkx-ubwff-crkfz",
    "qzfkx-kncqr-idtiq",
    "qzfkx-kncqr-crkfz",
]

DIR_ACTIONS = [
    (GameAction.ACTION1, "A1"),  # up
    (GameAction.ACTION2, "A2"),  # down
    (GameAction.ACTION3, "A3"),  # left
    (GameAction.ACTION4, "A4"),  # right
]

def get_state_key(game):
    """Compact state key for visited tracking."""
    parts = []
    for name in PIECE_NAMES:
        if name in game.fqunj:
            parts.append((-99, -99))
        else:
            sprites = game.current_level.get_sprites_by_name(name)
            if sprites and sprites[0].interaction not in (InteractionMode.INTANGIBLE, InteractionMode.REMOVED):
                parts.append((sprites[0].x, sprites[0].y))
            else:
                parts.append((-99, -99))
    
    # Gate states
    gate_states = []
    for cn in ["raixb", "ujcze", "qeazm"]:
        for gs in game.current_level.get_sprites_by_name(f"dfnuk-{cn}"):
            gate_states.append(1 if gs.interaction == InteractionMode.REMOVED else 0)
    
    # Selection state
    sel = 0
    if game.cfwgj is not None:
        sel = game.cfwgj.x * 100 + game.cfwgj.y + 1
    
    return (tuple(parts), tuple(gate_states), game.vmcbq, sel)


def get_display_coords(game, gx, gy):
    """Grid to display coordinates."""
    gw, gh = game.current_level.grid_size or (64, 64)
    scale = min(64 // gw, 64 // gh)
    x_off = (64 - gw * scale) // 2
    y_off = (64 - gh * scale) // 2
    return gx * scale + x_off + scale // 2, gy * scale + y_off + scale // 2


def apply_action(game, action_id, data=None):
    """Apply action and handle animation."""
    if data:
        game.perform_action(ActionInput(id=action_id, data=data))
    else:
        game.perform_action(ActionInput(id=action_id))
    safety = 20
    while game.zgdmc >= 0 and safety > 0:
        game.step()
        safety -= 1


def solve_level(level_idx, max_depth=150):
    """Solve a single level using BFS with deepcopy."""
    print(f"\n{'='*50}")
    print(f"Solving Level {level_idx + 1}")
    print(f"{'='*50}")
    
    game = M0r0()
    game.perform_action(ActionInput(id=GameAction.RESET))
    game.set_level(level_idx)
    
    # Analyze level
    for name in PIECE_NAMES:
        sprites = game.current_level.get_sprites_by_name(name)
        if sprites and name not in game.fqunj:
            print(f"  Piece: {name} at ({sprites[0].x}, {sprites[0].y})")
    
    cvcers = game.current_level.get_sprites_by_name("cvcer")
    has_cvcer = len(cvcers) > 0
    cvcer_grid_positions = [(c.x, c.y) for c in cvcers]
    print(f"  Cvcers: {cvcer_grid_positions}")
    
    wyiex_list = game.current_level.get_sprites_by_name("wyiex")
    print(f"  Wyiex: {len(wyiex_list)}")
    
    for cn in ["raixb", "ujcze", "qeazm"]:
        gates = game.current_level.get_sprites_by_name(f"dfnuk-{cn}")
        if gates:
            print(f"  Gates ({cn}): {[(g.x,g.y) for g in gates]}")
    
    # Profile
    t0 = time.time()
    for _ in range(50):
        copy.deepcopy(game)
    dc_time = (time.time() - t0) / 50
    print(f"  Deepcopy: {dc_time*1000:.1f}ms")
    
    # BFS
    initial_key = get_state_key(game)
    target_level = level_idx + 1  # level should advance to this after solving
    
    visited = {initial_key}
    queue = deque([(game, [])])
    nodes = 0
    start_time = time.time()
    
    while queue:
        current_game, actions = queue.popleft()
        nodes += 1
        depth = len(actions)
        
        if nodes % 10000 == 0:
            elapsed = time.time() - start_time
            rate = nodes / elapsed if elapsed > 0 else 0
            print(f"  N={nodes:,} Q={len(queue):,} V={len(visited):,} D={depth} R={rate:.0f}/s T={elapsed:.1f}s")
        
        if depth >= max_depth:
            continue
        
        # Build action list
        possible = []
        for aid, aname in DIR_ACTIONS:
            possible.append((aid, aname, None))
        
        if has_cvcer:
            for cx, cy in cvcer_grid_positions:
                # Click cvcer to select
                if current_game.cfwgj is None or current_game.cfwgj.x != cx or current_game.cfwgj.y != cy:
                    dx, dy = get_display_coords(current_game, cx, cy)
                    possible.append((GameAction.ACTION6, f"A6_sel({cx},{cy})", {'x': dx, 'y': dy}))
            # Click empty to deselect
            if current_game.cfwgj is not None:
                dx, dy = get_display_coords(current_game, 0, 0)
                possible.append((GameAction.ACTION6, "A6_desel", {'x': dx, 'y': dy}))
        
        for aid, aname, data in possible:
            new_game = copy.deepcopy(current_game)
            prev_level = new_game._current_level_index
            
            try:
                apply_action(new_game, aid, data)
            except Exception:
                continue
            
            # Check if level advanced (= level solved!)
            if new_game._current_level_index > prev_level:
                solution = actions + [(aname, aid, data)]
                elapsed = time.time() - start_time
                print(f"  SOLVED! {len(solution)} actions, {nodes:,} nodes, {elapsed:.1f}s")
                return solution
            
            new_key = get_state_key(new_game)
            if new_key in visited:
                continue
            visited.add(new_key)
            
            if new_game._action_count > max_depth:
                continue
            
            queue.append((new_game, actions + [(aname, aid, data)]))
    
    elapsed = time.time() - start_time
    print(f"  FAILED! {nodes:,} nodes in {elapsed:.1f}s")
    return None


def format_solution(actions):
    """Convert to JSON format."""
    result = []
    for aname, aid, data in actions:
        entry = {"action": aid.value, "name": aname}
        if data:
            entry["data"] = data
        result.append(entry)
    return result


def main():
    all_solutions = {}
    
    for level_idx in range(6):
        solution = solve_level(level_idx)
        if solution:
            formatted = format_solution(solution)
            all_solutions[f"level_{level_idx + 1}"] = formatted
            action_names = [a[0] for a in solution]
            print(f"  Solution: {action_names}")
        else:
            all_solutions[f"level_{level_idx + 1}"] = None
            print(f"  UNSOLVED")
    
    output_path = os.path.expanduser("~/clawd/arc-agi-agent/m0r0_solutions.json")
    with open(output_path, 'w') as f:
        json.dump(all_solutions, f, indent=2)
    print(f"\nSolutions saved to {output_path}")


if __name__ == "__main__":
    main()

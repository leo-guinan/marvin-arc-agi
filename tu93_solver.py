#!/usr/bin/env python3.12
"""BFS solver for tu93 ARC-AGI-3 game - all 9 levels."""

import sys
import json
import copy
import time
from collections import deque

sys.path.insert(0, 'environment_files/tu93/2b534c15')

from tu93 import Tu93
from arcengine import ActionInput, GameAction, GameState

ACTION_MAP = {
    1: GameAction.ACTION1,  # UP
    2: GameAction.ACTION2,  # DOWN
    3: GameAction.ACTION3,  # LEFT
    4: GameAction.ACTION4,  # RIGHT
}

ACTION_NAMES = {1: 'UP', 2: 'DOWN', 3: 'LEFT', 4: 'RIGHT'}


def extract_state_key(game):
    """Extract a hashable state key from the game for visited tracking.
    
    State includes:
    - Player position (x, y)
    - All enemy positions, rotations, and activated status
    - Steps remaining
    - Phase (should always be 0 when we check)
    """
    sprites = game.current_level.get_sprites()
    
    player = None
    enemies = []
    
    for s in sprites:
        if 'albwnmiahg' in s.tags:  # player
            player = (s.x, s.y)
        elif 'vllvfeggte' in s.tags:  # shooter
            # Check if activated (pixel[0,1] == 11 means activated)
            activated = int(s.pixels[0, 1] == 11)
            enemies.append(('S', s.name, s.x, s.y, s.rotation, activated))
        elif 'zzuxulcort' in s.tags:  # bouncer
            enemies.append(('B', s.name, s.x, s.y, s.rotation, 0))
        elif 'natiyqayts' in s.tags:  # chaser
            activated = int(s.pixels[0, 1] == 11)
            enemies.append(('C', s.name, s.x, s.y, s.rotation, activated))
    
    if player is None:
        return None  # Player is dead
    
    enemies.sort()
    steps = game.tsoqrmroqn.current_steps
    
    # Also include sdiguidlbg state (chaser rotation queues)
    chaser_queues = []
    for key, val in game.sdiguidlbg.items():
        chaser_queues.append((key.name, tuple(val)))
    chaser_queues.sort()
    
    return (player, tuple(enemies), steps, tuple(chaser_queues))


def solve_level(level_idx, max_depth=None):
    """Solve a single level using BFS with deepcopy."""
    game = Tu93()
    game.set_level(level_idx)
    
    step_limit = game.tsoqrmroqn.current_steps
    if max_depth is None:
        max_depth = step_limit
    
    print(f"\n{'='*60}")
    print(f"Level {level_idx + 1} (StepCounter={step_limit})")
    print(f"{'='*60}")
    
    # Print initial state
    for s in game.current_level.get_sprites():
        tag_str = s.tags[0] if s.tags else 'none'
        print(f"  {s.name}: ({s.x}, {s.y}) rot={s.rotation} tag={tag_str}")
    
    # BFS
    initial_key = extract_state_key(game)
    visited = {initial_key}
    queue = deque()
    queue.append((game, []))  # (game_state, actions_so_far)
    
    nodes_explored = 0
    t0 = time.time()
    
    while queue:
        current_game, actions = queue.popleft()
        nodes_explored += 1
        
        if nodes_explored % 10000 == 0:
            elapsed = time.time() - t0
            print(f"  ... explored {nodes_explored} nodes, queue={len(queue)}, depth={len(actions)}, {elapsed:.1f}s")
        
        for action_id in [1, 2, 3, 4]:
            # Deepcopy the game
            g = copy.deepcopy(current_game)
            
            # Perform the action
            result = g.perform_action(ActionInput(id=ACTION_MAP[action_id]))
            
            new_actions = actions + [action_id]
            
            # Check win
            if result.state == GameState.WIN or (hasattr(result, 'levels_completed') and result.levels_completed > 0):
                elapsed = time.time() - t0
                action_str = ','.join([ACTION_NAMES[a] for a in new_actions])
                print(f"  SOLVED in {len(new_actions)} moves! ({elapsed:.2f}s, {nodes_explored} nodes)")
                print(f"  Solution: {action_str}")
                return new_actions
            
            # Check lose
            if result.state == GameState.GAME_OVER:
                continue
            
            # Check if we've exceeded step limit
            if g.tsoqrmroqn.current_steps <= 0:
                continue
            
            # Extract state key and check visited
            key = extract_state_key(g)
            if key is None:
                continue  # Player dead
            if key in visited:
                continue
            
            visited.add(key)
            queue.append((g, new_actions))
    
    elapsed = time.time() - t0
    print(f"  NO SOLUTION FOUND ({elapsed:.2f}s, {nodes_explored} nodes)")
    return None


def main():
    solutions = {}
    
    for level_idx in range(9):
        t0 = time.time()
        result = solve_level(level_idx)
        elapsed = time.time() - t0
        
        if result is not None:
            solutions[f"level_{level_idx + 1}"] = {
                "actions": result,
                "action_names": [ACTION_NAMES[a] for a in result],
                "num_moves": len(result),
                "time_seconds": round(elapsed, 2),
            }
        else:
            solutions[f"level_{level_idx + 1}"] = {
                "actions": None,
                "status": "unsolved",
                "time_seconds": round(elapsed, 2),
            }
    
    # Save solutions
    output_path = "tu93_solutions.json"
    with open(output_path, 'w') as f:
        json.dump(solutions, f, indent=2)
    print(f"\n\nSolutions saved to {output_path}")
    
    # Print summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for level, data in solutions.items():
        if data.get("actions"):
            names = ','.join(data["action_names"])
            print(f"  {level}: {data['num_moves']} moves in {data['time_seconds']}s - {names}")
        else:
            print(f"  {level}: UNSOLVED ({data['time_seconds']}s)")


if __name__ == '__main__':
    main()

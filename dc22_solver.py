#!/usr/bin/env python3
"""dc22 BFS solver — deepcopy approach for all levels."""

import sys
import copy
import time
import json
import collections

sys.path.insert(0, 'environment_files/dc22/4c9bff3e')
from dc22 import Dc22, GameAction, sprites
from arcengine.enums import ActionInput, InteractionMode

STEP = 2  # movement step size (qqsswktiui)
ACTION_MAP = {
    1: GameAction.ACTION1,  # UP (dy=-2)
    2: GameAction.ACTION2,  # DOWN (dy=+2)
    3: GameAction.ACTION3,  # LEFT (dx=-2)
    4: GameAction.ACTION4,  # RIGHT (dx=+2)
}

SOLUTIONS = {
    0: [1, (6, 48, 36), 1, 1, 1, 1, 4, 4, 4, 4, 4, (6, 48, 19), 1, 1, 1, (6, 48, 36), 1, 1, 4, 4],
    1: [(6, 52, 40), 2, 3, 2, 2, 2, 2, 2, 4, 4, 4, 4, 4, 4, (6, 52, 22), 2, 2, 2, 2, 2, 2, (6, 52, 31), 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 4, 4, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 4],
    2: [(6, 51, 18), (6, 51, 27), 3, 3, 3, 3, 3, 2, 2, 2, (6, 51, 18), 3, 3, 3, 3, (6, 51, 27), 3, 3, 3, (6, 51, 27), 1, 1, 1, 1, (6, 51, 36), 1, 1, 4, 4, (6, 51, 45), (6, 51, 18), 1, 1, 1, 1, 4, 4, 4, 4, 4, 4, 4, 2, 2, 4],
    3: [2, 4, (6, 56, 28), 4, (6, 56, 28), 4, (6, 56, 28), 4, (6, 56, 28), 4, 4, 4, 4, 4, 4, 2, 2, 2, 2, (6, 56, 28), (6, 56, 28), (6, 56, 28), (6, 56, 28), (6, 45, 28), (6, 45, 28), (6, 45, 28), (6, 45, 28), (6, 45, 28), 3, 3, 3, 2, 2, (6, 45, 28), (6, 52, 19), 2, 4, 4, 2, 2, 2, 2, 2, 2, (6, 45, 28), 4, (6, 45, 28), 4, (6, 45, 28), 4, (6, 45, 28), 4, 2, 4, 4, 4, 4, 4, 4, 2, 2, 4],
}  # level_index -> action list


def make_game():
    g = Dc22()
    g.perform_action(ActionInput(id=GameAction.RESET))
    return g


def make_at_level(target_level_index):
    """Create game at specific level. target_level_index is 0-indexed."""
    g = make_game()
    for li in range(target_level_index):
        if li not in SOLUTIONS:
            raise ValueError(f"No solution for level {li}, can't advance to {target_level_index}")
        for action in SOLUTIONS[li]:
            do_action(g, action)
    return g


def do_action(g, action):
    """Execute one action and drain animations."""
    if isinstance(action, int):
        act = ActionInput(id=ACTION_MAP[action])
    elif isinstance(action, tuple) and action[0] == 6:
        _, dx, dy = action
        act = ActionInput(id=GameAction.ACTION6, data={"x": dx, "y": dy})
    else:
        raise ValueError(f"Unknown action: {action}")
    
    g.perform_action(act)
    for _ in range(100):
        if g._action_complete:
            break
        g.step()
    return g


def get_y_offset(g):
    """Get the y offset for display->game coord conversion."""
    sx = 64 // g.rarfvxbhcfn
    sy = 64 // g.jwejirgbujb
    scale = min(sx, sy)
    y_off = (64 - g.jwejirgbujb * scale) // 2
    return y_off


def game_to_display(g, gx, gy):
    """Convert game coords to display coords for clicking."""
    y_off = get_y_offset(g)
    return (gx, gy + y_off)


def get_state_key(g):
    """Compact state key for BFS visited set."""
    px, py = g.fdvakicpimr.x, g.fdvakicpimr.y
    
    # Track active wbze sprite interaction modes
    gate_key = []
    for s in sorted(g.wbzes, key=lambda s: (s.x, s.y, s.name)):
        gate_key.append((s.name, s.x, s.y, s.interaction.value))
    
    # Crane state (if present)
    crane = None
    if hasattr(g, 'nxhz_list') and len(g.nxhz_list) > 0:
        crane = (g.nxhz_x, g.nxhz_y, g.nxhz_attached_kind)
    
    return (px, py, tuple(gate_key), crane)


def check_win(g, expected_level=0):
    """Check if the level advanced (win detected by level_index increment)."""
    return g.level_index > expected_level


def find_click_targets(g):
    """Find clickable button display coords."""
    y_off = get_y_offset(g)
    targets = []
    
    # Find jpug buttons
    for s in g.current_level.get_sprites_by_tag("jpug"):
        if not s.is_visible or s.interaction in (InteractionMode.REMOVED, InteractionMode.INVISIBLE):
            continue
        # Use center of visible (non-transparent) pixels
        # But ozbgzuaoya checks pixel >= 0, so we need coords where pixels exist
        import numpy as np
        pix = s.render()
        ys, xs = np.where(pix >= 0)
        if len(xs) == 0:
            continue
        # Use center of visible region
        cx = s.x + int(np.mean(xs))
        cy = s.y + int(np.mean(ys))
        dx, dy = cx, cy + y_off  # display coords
        targets.append(((6, dx, dy), f"jpug:{s.name}@({s.x},{s.y})"))
    
    # Find sys_click sprites that aren't jpug (crane controls etc)
    for s in g.current_level.get_sprites_by_tag("sys_click"):
        if "jpug" in s.tags:
            continue  # already handled above
        if not s.is_visible or s.interaction in (InteractionMode.REMOVED, InteractionMode.INVISIBLE):
            continue
        import numpy as np
        pix = s.render()
        ys, xs = np.where(pix >= 0)
        if len(xs) == 0:
            continue
        cx = s.x + int(np.mean(xs))
        cy = s.y + int(np.mean(ys))
        dx, dy = cx, cy + y_off
        targets.append(((6, dx, dy), f"sys:{s.name}@({s.x},{s.y})"))
    
    return targets


def explore_level(g):
    """Print level info."""
    print(f"\n=== Level Exploration ===")
    print(f"Player: ({g.fdvakicpimr.x}, {g.fdvakicpimr.y})")
    print(f"Goal: ({g.bqxa.x}, {g.bqxa.y})")
    print(f"Budget: {g.step_counter_ui.rdnpeqedga}")
    print(f"Grid: {g.rarfvxbhcfn}x{g.jwejirgbujb}")
    print(f"Y offset: {get_y_offset(g)}")
    
    print(f"\nSprites (non-removed):")
    for s in sorted(g.current_level.get_sprites(), key=lambda s: (s.layer, s.x, s.y)):
        if s.interaction == InteractionMode.REMOVED:
            continue
        tags_str = ', '.join(s.tags[:5]) if s.tags else 'none'
        print(f"  ({s.x:3d},{s.y:3d}) {s.width:2d}x{s.height:2d} L{s.layer:2d} {s.name:30s} [{tags_str}] int={s.interaction}")
    
    print(f"\nGate groups:")
    for s in g.wbzes:
        if s.interaction == InteractionMode.REMOVED:
            continue
        tag = next((t for t in s.tags if len(t) == 1), '?')
        print(f"  {s.name} at ({s.x},{s.y}) group={tag} int={s.interaction}")
    
    targets = find_click_targets(g)
    print(f"\nClick targets ({len(targets)}):")
    for action, desc in targets:
        print(f"  display=({action[1]},{action[2]}) {desc}")
    
    if hasattr(g, 'nxhz_list') and len(g.nxhz_list) > 0:
        print(f"\nCrane: ({g.nxhz.x},{g.nxhz.y}) start={g.nxhz_start}")
    else:
        print(f"\nNo crane")
    
    print(f"\nPressure plates: {len(g.wzazcqnyxfa)}")
    for s in g.wzazcqnyxfa:
        tag = g.fjinwwnpdze.get(s, '?')
        print(f"  ({s.x},{s.y}) group={tag}")


def profile_deepcopy(g, n=20):
    t0 = time.time()
    for _ in range(n):
        g2 = copy.deepcopy(g)
        g2.perform_action(ActionInput(id=GameAction.ACTION1))
        for _ in range(10):
            if g2._action_complete:
                break
            g2.step()
    ms = (time.time() - t0) / n * 1000
    print(f"deepcopy+action: {ms:.1f}ms per node")
    return ms


def solve_bfs(g, max_depth=80, verbose=True):
    """BFS solver using deepcopy."""
    
    expected_level = g.level_index
    if check_win(g, expected_level):
        print("Already won!")
        return []
    
    goal_x, goal_y = g.bqxa.x, g.bqxa.y
    print(f"Player: ({g.fdvakicpimr.x}, {g.fdvakicpimr.y})")
    print(f"Goal: ({goal_x}, {goal_y})")
    print(f"Budget: {g.step_counter_ui.rdnpeqedga}")
    print(f"Level: {expected_level}")
    
    # Build action set: 4 directions + click targets
    click_targets = find_click_targets(g)
    actions = [1, 2, 3, 4]  # UDLR
    for action, desc in click_targets:
        actions.append(action)
    
    print(f"Actions per state: {len(actions)} (4 move + {len(click_targets)} click)")
    
    initial_state = get_state_key(g)
    queue = collections.deque()
    queue.append((g, [], 0))
    visited = {initial_state}
    nodes = 0
    t0 = time.time()
    best_dist = abs(g.fdvakicpimr.x - goal_x) + abs(g.fdvakicpimr.y - goal_y)
    
    while queue:
        current_g, path, depth = queue.popleft()
        
        if depth >= max_depth:
            continue
        
        for action in actions:
            g2 = copy.deepcopy(current_g)
            
            try:
                do_action(g2, action)
            except Exception:
                continue
            
            nodes += 1
            
            # Check for loss
            if hasattr(g2, 'uuehztercxf') and g2.uuehztercxf:
                continue  # death animation
            
            # Check win
            if check_win(g2, expected_level):
                solution = path + [action]
                elapsed = time.time() - t0
                print(f"\n=== SOLUTION FOUND ===")
                print(f"Depth: {len(solution)}")
                print(f"Nodes: {nodes}")
                print(f"Visited: {len(visited)}")
                print(f"Time: {elapsed:.1f}s")
                print(f"Rate: {nodes/elapsed:.0f} nodes/s")
                print(f"Actions: {solution}")
                return solution
            
            state = get_state_key(g2)
            if state not in visited:
                visited.add(state)
                queue.append((g2, path + [action], depth + 1))
                
                # Track best distance
                dist = abs(g2.fdvakicpimr.x - goal_x) + abs(g2.fdvakicpimr.y - goal_y)
                if dist < best_dist:
                    best_dist = dist
                    if verbose:
                        elapsed = time.time() - t0
                        print(f"  new best dist={dist} at ({g2.fdvakicpimr.x},{g2.fdvakicpimr.y}) depth={depth+1} nodes={nodes} time={elapsed:.1f}s")
            
            if nodes % 1000 == 0 and verbose:
                elapsed = time.time() - t0
                rate = nodes / elapsed if elapsed > 0 else 0
                print(f"  [progress] nodes={nodes} visited={len(visited)} depth={depth} queue={len(queue)} rate={rate:.0f}/s best_dist={best_dist}")
    
    elapsed = time.time() - t0
    print(f"\nNo solution. Nodes: {nodes}, Visited: {len(visited)}, Time: {elapsed:.1f}s")
    return None


def verify_solution(g, solution):
    """Replay solution and verify win."""
    g2 = copy.deepcopy(g)
    expected_level = g2.level_index
    for i, action in enumerate(solution):
        do_action(g2, action)
        if check_win(g2, expected_level):
            print(f"WIN at step {i+1}/{len(solution)} — level advanced to {g2.level_index}")
            return True
    print(f"Solution did not win. Player at ({g2.fdvakicpimr.x},{g2.fdvakicpimr.y}), level={g2.level_index}")
    return False


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--level", type=int, default=0, help="Level index (0-based)")
    parser.add_argument("--explore", action="store_true")
    parser.add_argument("--max-depth", type=int, default=80)
    parser.add_argument("--profile", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    
    target = args.level
    
    # Advance to target level
    g = make_game()
    for li in range(target):
        if li not in SOLUTIONS:
            print(f"ERROR: No solution for L{li+1}, can't advance to L{target+1}")
            sys.exit(1)
        print(f"Replaying L{li+1} solution ({len(SOLUTIONS[li])} actions)...")
        for action in SOLUTIONS[li]:
            do_action(g, action)
        print(f"  Level index now: {g.level_index}")
    
    if args.explore:
        explore_level(g)
        sys.exit(0)
    
    if args.profile:
        profile_deepcopy(g)
        sys.exit(0)
    
    explore_level(g)
    print("\n--- Profile ---")
    profile_deepcopy(g)
    print(f"\n--- BFS Solve L{target+1} ---")
    solution = solve_bfs(g, max_depth=args.max_depth)
    
    if solution:
        SOLUTIONS[target] = solution
        print(f"\nSOLUTIONS[{target}] = {solution}")
        print("\n--- Verify ---")
        g_verify = make_game()
        for li in range(target):
            for action in SOLUTIONS[li]:
                do_action(g_verify, action)
        verify_solution(g_verify, solution)

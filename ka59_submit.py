#!/usr/bin/env python3
"""ka59 ONLINE submission — solved levels."""
import sys, os, time

# Find API key
ARC_API_KEY = None
for path in ["submit_all.py", "submit_online.py", "dc22_submit.py", "sp80_submit.py"]:
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), path)
    if os.path.exists(p):
        with open(p) as f:
            for line in f:
                if "ARC_API_KEY" in line and "=" in line and '"' in line:
                    parts = line.split('"')
                    if len(parts) >= 2 and len(parts[1]) > 20:
                        ARC_API_KEY = parts[1]
                        break
    if ARC_API_KEY:
        break

if not ARC_API_KEY:
    ARC_API_KEY = os.environ.get("ARC_API_KEY", "")
if not ARC_API_KEY:
    print("ERROR: No API key found")
    sys.exit(1)

from arc_agi import Arcade, OperationMode
from arcengine import GameAction

GAME_ID = "ka59-9f096b4a"

# Import solutions
from ka59_solver import SOLUTIONS, UP, DOWN, LEFT, RIGHT, CLICK

ACTION_MAP = {
    UP: GameAction.ACTION1,
    DOWN: GameAction.ACTION2,
    LEFT: GameAction.ACTION3,
    RIGHT: GameAction.ACTION4,
    CLICK: GameAction.ACTION6,
}

def run_solution(env, level_actions):
    """Execute a solution for one level."""
    count = 0
    for action_id, data in level_actions:
        ga = ACTION_MAP[action_id]
        if data:
            obs = env.step(ga, data=data)
        else:
            obs = env.step(ga)
        count += 1
    return obs, count

def main():
    mode_str = sys.argv[1] if len(sys.argv) > 1 else "ONLINE"
    mode = OperationMode.ONLINE if mode_str == "ONLINE" else OperationMode.NORMAL
    
    print(f"ka59 submission ({mode_str})")
    print(f"API key: {ARC_API_KEY[:8]}...{ARC_API_KEY[-4:]}")
    
    arcade = Arcade(arc_api_key=ARC_API_KEY, operation_mode=mode)
    env = arcade.make(GAME_ID)
    
    # Reset
    obs = env.step(GameAction.RESET)
    print(f"After RESET: done")
    
    total_actions = 1  # RESET
    
    for level_idx in sorted(SOLUTIONS.keys()):
        sol = SOLUTIONS[level_idx]
        if sol is None:
            print(f"Level {level_idx + 1}: no solution, stopping")
            break
        
        print(f"\nLevel {level_idx + 1}: executing {len(sol)} actions...")
        obs, count = run_solution(env, sol)
        total_actions += count
        print(f"  Done. total actions: {total_actions}")
        
        print(f"  Level {level_idx + 1} actions sent")
    
    print(f"\nTotal actions used: {total_actions}")
    arcade.close_scorecard()
    print("Scorecard closed.")

if __name__ == "__main__":
    main()

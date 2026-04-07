import os
#!/usr/bin/env python3
"""Submit re86 solutions ONLINE."""

import sys, json, time
sys.path.insert(0, 'environment_files/re86/4e57566e')

from arcengine import GameAction
from arcengine.enums import ActionInput
from arc_agi import Arcade, OperationMode

ARC_API_KEY = os.environ["ARC_API_KEY"]

ACTION_MAP = {
    1: GameAction.ACTION1, 2: GameAction.ACTION2,
    3: GameAction.ACTION3, 4: GameAction.ACTION4,
    5: GameAction.ACTION5
}

with open('re86_solutions.json') as _f:
    _sols = __import__('json').load(_f)
SOLUTIONS = {int(k): v for k, v in _sols.items()}


def main():
    mode_str = sys.argv[1] if len(sys.argv) > 1 else "NORMAL"
    mode = OperationMode.ONLINE if mode_str == "ONLINE" else OperationMode.NORMAL

    print(f"Mode: {mode_str}")
    print(f"Game: re86-4e57566e")
    print(f"Levels to submit: {list(SOLUTIONS.keys())}")

    arcade = Arcade(arc_api_key=ARC_API_KEY, operation_mode=mode)
    env = arcade.make("re86-4e57566e")

    obs = env.step(GameAction.RESET)
    print(f"Reset: state={obs.state}, levels_completed={obs.levels_completed}, win_levels={obs.win_levels}")

    for lvl in sorted(SOLUTIONS.keys()):
        plan = SOLUTIONS[lvl]
        print(f"\nLevel {lvl}: {len(plan)} actions")
        
        for i, a in enumerate(plan):
            obs = env.step(ACTION_MAP[a])
        
        print(f"  After plan: levels_completed={obs.levels_completed}, state={obs.state}")
        
        if obs.levels_completed < lvl:
            print(f"  FAILED: expected {lvl} levels completed")
            break

    arcade.close_scorecard()
    print(f"\nScorecard closed.")
    print(f"Final: levels_completed={obs.levels_completed}")


if __name__ == '__main__':
    main()

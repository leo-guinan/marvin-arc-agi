import os
#!/usr/bin/env python3
"""Submit cn04 by replaying pre-computed action sequence."""

import sys, json
from arcengine import GameAction
from arc_agi import Arcade, OperationMode

ARC_API_KEY = os.environ["ARC_API_KEY"]
GA = {1: GameAction.ACTION1, 2: GameAction.ACTION2, 3: GameAction.ACTION3,
      4: GameAction.ACTION4, 5: GameAction.ACTION5, 6: GameAction.ACTION6}

def main():
    mode_str = sys.argv[1] if len(sys.argv) > 1 else "NORMAL"
    mode = OperationMode.ONLINE if mode_str == "ONLINE" else OperationMode.NORMAL

    with open('cn04_replay.json') as f:
        actions = json.load(f)

    print(f"Mode: {mode_str}, {len(actions)} actions to replay")

    arcade = Arcade(arc_api_key=ARC_API_KEY, operation_mode=mode)
    env = arcade.make("cn04-65d47d14")
    obs = env.step(GameAction.RESET)
    print(f"Reset: levels_completed={obs.levels_completed}")

    prev_lc = 0
    for i, (action_id, data) in enumerate(actions):
        if data:
            obs = env.step(GA[action_id], data=data)
        else:
            obs = env.step(GA[action_id])

        if obs.levels_completed > prev_lc:
            print(f"  Step {i+1}: L{obs.levels_completed} complete")
            prev_lc = obs.levels_completed

    arcade.close_scorecard()
    print(f"\nDone. levels_completed={obs.levels_completed}, state={obs.state}")


if __name__ == '__main__':
    main()

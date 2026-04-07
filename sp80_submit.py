#!/usr/bin/env python3
"""sp80 ONLINE submission — all 6 levels."""
import sys, os, json, time

ARC_API_KEY = ""
for path in ["submit_all.py", "submit_online.py", "dc22_submit.py"]:
    p = os.path.join(os.path.dirname(__file__), path)
    if os.path.exists(p):
        with open(p) as f:
            for line in f:
                if "ARC_API_KEY" in line and "=" in line and '"' in line:
                    parts = line.split('"')
                    if len(parts) >= 2 and len(parts[1]) > 20:
                        ARC_API_KEY = parts[1]
                        break
    if ARC_API_KEY: break

if not ARC_API_KEY:
    ARC_API_KEY = os.environ.get("ARC_API_KEY", "")
if not ARC_API_KEY:
    print("ERROR: No API key found")
    sys.exit(1)

from arc_agi import Arcade, OperationMode
from arcengine import GameAction
from arcengine.enums import ActionInput

GAME_ID = "sp80-0ee2d095"

ACTION_MAP = {
    'ACTION1': GameAction.ACTION1, 'ACTION2': GameAction.ACTION2,
    'ACTION3': GameAction.ACTION3, 'ACTION4': GameAction.ACTION4,
    'ACTION5': GameAction.ACTION5, 'ACTION6': GameAction.ACTION6,
}

def submit(mode="NORMAL"):
    op_mode = OperationMode.ONLINE if mode == "ONLINE" else OperationMode.NORMAL
    print("Submitting sp80 in %s mode..." % mode)
    
    arcade = Arcade(arc_api_key=ARC_API_KEY, operation_mode=op_mode)
    env = arcade.make(GAME_ID)
    obs = env.step(GameAction.RESET)
    print("After RESET: levels_completed=%d, win_levels=%d" % (obs.levels_completed, obs.win_levels))
    
    # L1-L5 from solutions file
    with open('sp80_solutions.json') as f:
        data = json.load(f)
    
    for li in range(1, 6):
        key = 'level_%d' % li
        sol = data['solutions'][key]
        for act_data in sol['actions']:
            act_name = act_data['action']
            if 'data' in act_data:
                obs = env.step(ACTION_MAP[act_name], data=act_data['data'])
            else:
                obs = env.step(ACTION_MAP[act_name])
        print("After L%d: levels_completed=%d" % (li, obs.levels_completed))
    
    # L6 from separate file
    with open('sp80_l6_solution.json') as f:
        l6_data = json.load(f)
    l6_actions = l6_data if isinstance(l6_data, list) else l6_data.get('actions', l6_data)
    
    for act_data in l6_actions:
        act_name = act_data['action']
        if 'data' in act_data:
            obs = env.step(ACTION_MAP[act_name], data=act_data['data'])
        else:
            obs = env.step(ACTION_MAP[act_name])
    
    print("After L6: levels_completed=%d" % obs.levels_completed)
    print("Final: %d/%d" % (obs.levels_completed, obs.win_levels))
    arcade.close_scorecard()
    print("Scorecard closed.")

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "NORMAL"
    submit(mode)

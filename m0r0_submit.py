import os
#!/usr/bin/env python3
"""m0r0 full submission: L1-L5 (L6 unsolved)."""

import sys, copy, json
sys.path.insert(0, 'environment_files/m0r0/dadda488')
from m0r0 import M0r0
from arcengine import GameAction, GameState
from arcengine.enums import ActionInput
from arc_agi import Arcade, OperationMode

ARC_API_KEY = os.environ["ARC_API_KEY"]
AM = {1: GameAction.ACTION1, 2: GameAction.ACTION2, 3: GameAction.ACTION3,
      4: GameAction.ACTION4, 5: GameAction.ACTION5}
GA = {1: GameAction.ACTION1, 2: GameAction.ACTION2, 3: GameAction.ACTION3,
      4: GameAction.ACTION4, 5: GameAction.ACTION5, 6: GameAction.ACTION6}


def find_cvcer_click(game, target_x, target_y):
    """Find display coords that select a cvcer at (target_x, target_y)."""
    for dx in range(0, 64, 2):
        for dy in range(0, 64, 2):
            g2 = copy.deepcopy(game)
            g2.perform_action(ActionInput(id=GameAction.ACTION6, data={'x': dx, 'y': dy}))
            if not g2.vmcbq and g2.cfwgj and g2.cfwgj.x == target_x and g2.cfwgj.y == target_y:
                return dx, dy
    return None, None


def play_decomposed(game, cvcer_plan, group_plan):
    """Execute a decomposed (cvcer_moves, group_moves) plan on game, return action list."""
    DIR_TO_A = {(0,-1): 1, (0,1): 2, (-1,0): 3, (1,0): 4}
    GROUP_A = [1, 2, 3, 4]  # UP DOWN LEFT RIGHT
    actions = []
    current_cvcer = None

    for ci, dx, dy in cvcer_plan:
        cvcers = sorted([(s.x, s.y) for s in game.current_level.get_sprites() if s.name == 'cvcer'])
        target = cvcers[ci]
        
        if current_cvcer != target:
            if current_cvcer is not None:
                game.perform_action(ActionInput(id=GameAction.ACTION6, data={'x': 32, 'y': 32}))
                actions.append((6, {'x': 32, 'y': 32}))
                current_cvcer = None
            
            ddx, ddy = find_cvcer_click(game, target[0], target[1])
            if ddx is None:
                print(f"  ERROR: can't find click for cvcer {target}")
                return actions
            game.perform_action(ActionInput(id=GameAction.ACTION6, data={'x': ddx, 'y': ddy}))
            actions.append((6, {'x': ddx, 'y': ddy}))
            current_cvcer = target

        a = DIR_TO_A[(dx, dy)]
        game.perform_action(ActionInput(id=AM[a]))
        actions.append((a, None))
        current_cvcer = (current_cvcer[0] + dx, current_cvcer[1] + dy)

    if current_cvcer is not None:
        game.perform_action(ActionInput(id=GameAction.ACTION6, data={'x': 32, 'y': 32}))
        actions.append((6, {'x': 32, 'y': 32}))

    for di in group_plan:
        a = GROUP_A[di]
        game.perform_action(ActionInput(id=AM[a]))
        actions.append((a, None))

    return actions


def main():
    mode_str = sys.argv[1] if len(sys.argv) > 1 else "NORMAL"
    mode = OperationMode.ONLINE if mode_str == "ONLINE" else OperationMode.NORMAL
    
    # Pre-compute all action sequences offline
    print("Pre-computing action sequences offline...", flush=True)
    
    g = M0r0()
    g.perform_action(ActionInput(id=GameAction.RESET))
    
    # L1-L2 from existing solutions
    with open('m0r0_solutions.json') as f:
        sols = json.load(f)
    
    all_level_actions = []
    
    # L1
    l1_actions = [(a['action'], None) for a in sols['level_1']]
    for a, _ in l1_actions:
        g.perform_action(ActionInput(id=AM[a]))
    all_level_actions.append(l1_actions)
    print(f"  L1: {len(l1_actions)} actions, idx={g._current_level_index}", flush=True)
    
    # L2
    l2_actions = [(a['action'], None) for a in sols['level_2']]
    for a, _ in l2_actions:
        g.perform_action(ActionInput(id=AM[a]))
    all_level_actions.append(l2_actions)
    print(f"  L2: {len(l2_actions)} actions, idx={g._current_level_index}", flush=True)
    
    # L3 from saved actions
    with open('m0r0_l3_actions.json') as f:
        l3_raw = json.load(f)
    l3_actions = []
    for a in l3_raw:
        if 'data' in a:
            l3_actions.append((6, a['data']))
            g.perform_action(ActionInput(id=GameAction.ACTION6, data=a['data']))
        else:
            l3_actions.append((a['action'], None))
            g.perform_action(ActionInput(id=AM[a['action']]))
    all_level_actions.append(l3_actions)
    print(f"  L3: {len(l3_actions)} actions, idx={g._current_level_index}", flush=True)
    
    # L4 decomposed solution
    cvcer_plan_l4 = [(0, -1, 0), (0, -1, 0), (0, 0, -1)]
    group_plan_l4 = [0, 3, 3, 1, 1, 3, 3]
    l4_actions = play_decomposed(g, cvcer_plan_l4, group_plan_l4)
    all_level_actions.append(l4_actions)
    print(f"  L4: {len(l4_actions)} actions, idx={g._current_level_index}", flush=True)
    
    # L5 from existing solutions
    l5_actions = [(a['action'], None) for a in sols['level_5']]
    for a, _ in l5_actions:
        g.perform_action(ActionInput(id=AM[a]))
    all_level_actions.append(l5_actions)
    print(f"  L5: {len(l5_actions)} actions, idx={g._current_level_index}, state={g._state}", flush=True)
    
    total = sum(len(a) for a in all_level_actions)
    print(f"\nTotal: {total} actions across {len(all_level_actions)} levels")
    
    # Submit via API
    print(f"\nSubmitting {mode_str}...")
    arcade = Arcade(arc_api_key=ARC_API_KEY, operation_mode=mode)
    env = arcade.make("m0r0-dadda488")
    obs = env.step(GameAction.RESET)
    print(f"Reset: levels_completed={obs.levels_completed}, win_levels={obs.win_levels}")
    
    for lvl_idx, actions in enumerate(all_level_actions):
        lvl = lvl_idx + 1
        for a_id, data in actions:
            if data:
                obs = env.step(GA[a_id], data=data)
            else:
                obs = env.step(GA[a_id])
        print(f"  L{lvl}: levels_completed={obs.levels_completed}, state={obs.state}")
    
    arcade.close_scorecard()
    print(f"\nDone. Final: levels_completed={obs.levels_completed}")


if __name__ == '__main__':
    main()

import os
#!/usr/bin/env python3
"""Submit ar25 solutions online."""
import sys, json, time
sys.path.insert(0, 'environment_files/ar25/e3c63847')
from ar25 import Ar25
from arcengine import GameAction
from arcengine.enums import ActionInput
from arc_agi import Arcade, OperationMode

ARC_API_KEY = os.environ["ARC_API_KEY"]

AM = {1: GameAction.ACTION1, 2: GameAction.ACTION2, 3: GameAction.ACTION3,
      4: GameAction.ACTION4, 5: GameAction.ACTION5, 7: GameAction.ACTION7}

def main():
    with open('ar25_solutions.json') as f:
        solutions = json.load(f)
    
    # First verify locally
    print("=== Local Verification ===")
    g = Ar25()
    g.perform_action(ActionInput(id=GameAction.RESET))
    
    for li in range(8):
        key = f"L{li+1}"
        if key not in solutions or solutions[key] is None:
            print(f"  {key}: no solution")
            break
        for a in solutions[key]:
            g.perform_action(ActionInput(id=AM[a]))
        if li < 7:
            ok = g.level_index == li + 1
        else:
            ok = g._state.name == 'WIN'
        status = "OK" if ok else "FAIL"
        print(f"  {key}: {len(solutions[key])} acts -> {status} (level={g.level_index}, state={g._state.name})")
        if not ok:
            print("  Stopping verification")
            break
    
    # Submit online
    print("\n=== Online Submission ===")
    arcade = Arcade(arc_api_key=ARC_API_KEY, operation_mode=OperationMode.ONLINE)
    env = arcade.make("ar25-e3c63847")
    obs = env.step(GameAction.RESET)
    print(f"Start: levels_completed={obs.levels_completed}, state={obs.state}")
    
    for li in range(8):
        key = f"L{li+1}"
        if key not in solutions or solutions[key] is None:
            print(f"  {key}: no solution, stopping")
            break
        
        print(f"Submitting {key} ({len(solutions[key])} acts)...")
        for ai, a in enumerate(solutions[key]):
            while True:
                try:
                    obs = env.step(AM[a])
                    break
                except Exception as e:
                    if '429' in str(e):
                        print(f"  Rate limited at action {ai}, waiting 95s...")
                        time.sleep(95)
                    else:
                        print(f"  Error: {e}")
                        raise
        
        print(f"  {key} done: levels_completed={obs.levels_completed}, state={obs.state}")
    
    arcade.close_scorecard()
    print(f"\nFinal: levels_completed={obs.levels_completed}")

if __name__ == '__main__':
    main()

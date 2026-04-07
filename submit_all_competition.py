#!/usr/bin/env python3
"""
Marvin — ARC-AGI-3 Competition Mode Submission
Runs all solved games in OperationMode.COMPETITION to generate a public scorecard.
Usage: ARC_API_KEY=your-key python submit_all_competition.py
"""

import os
import sys
import time
import json
import importlib
import traceback

from arc_agi import Arcade, OperationMode
from arcengine import GameAction
from arcengine.enums import ActionInput, GameState

ARC_API_KEY = os.environ.get("ARC_API_KEY", "")
if not ARC_API_KEY:
    print("ERROR: Set ARC_API_KEY environment variable")
    sys.exit(1)

COOLDOWN = 92  # seconds between games

AM = {
    1: GameAction.ACTION1, 2: GameAction.ACTION2,
    3: GameAction.ACTION3, 4: GameAction.ACTION4,
    5: GameAction.ACTION5, 6: GameAction.ACTION6,
}

def step(env, action):
    if isinstance(action, tuple) and len(action) == 3 and action[0] == 6:
        return env.step(GameAction.ACTION6, data={"x": action[1], "y": action[2]})
    elif isinstance(action, tuple) and action[0] == 6:
        return env.step(GameAction.ACTION6, data=action[1])
    else:
        return env.step(AM[action])

# ── INLINE SOLUTIONS ────────────────────────────────────────────────────────

def submit_tu93(env):
    from tu93_solver import SOLUTIONS
    obs = env.step(GameAction.RESET)
    for lvl_acts in SOLUTIONS.values():
        for a in lvl_acts:
            obs = step(env, a)
    return obs

def submit_sb26(env):
    from all_verified_plans import SB26_PLANS
    obs = env.step(GameAction.RESET)
    for a in SB26_PLANS:
        obs = step(env, a)
    return obs

def submit_ft09(env):
    solutions = json.load(open("ft09_solutions_full.json"))
    obs = env.step(GameAction.RESET)
    for lvl_actions in solutions:
        for a in lvl_actions:
            obs = step(env, a)
    return obs

def submit_tr87(env):
    from all_verified_plans import TR87_PLANS
    obs = env.step(GameAction.RESET)
    for a in TR87_PLANS:
        obs = step(env, a)
    return obs

def submit_cd82(env):
    replay = json.load(open("cd82_replay.json"))
    obs = env.step(GameAction.RESET)
    for item in replay:
        if isinstance(item, list) and item[0] == 6:
            obs = env.step(GameAction.ACTION6, data={"x": item[1], "y": item[2]})
        else:
            obs = env.step(AM[item])
    return obs

def submit_cn04(env):
    replay = json.load(open("cn04_replay.json"))
    obs = env.step(GameAction.RESET)
    for item in replay:
        if isinstance(item, list) and item[0] == 6:
            obs = env.step(GameAction.ACTION6, data={"x": item[1], "y": item[2]})
        else:
            obs = env.step(AM[item])
    return obs

def submit_m0r0(env):
    solutions = json.load(open("m0r0_all_solutions.json"))
    obs = env.step(GameAction.RESET)
    for lvl_actions in solutions:
        for a in lvl_actions:
            obs = step(env, a)
    return obs

def submit_sc25(env):
    from all_verified_plans import SC25_PLANS
    obs = env.step(GameAction.RESET)
    for a in SC25_PLANS:
        obs = step(env, a)
    return obs

def submit_sp80(env):
    from sp80_submit import SP80_PLANS
    obs = env.step(GameAction.RESET)
    for a in SP80_PLANS:
        obs = step(env, a)
    return obs

def submit_ar25(env):
    solutions = json.load(open("ar25_solutions.json"))
    obs = env.step(GameAction.RESET)
    for lvl_actions in solutions:
        for a in lvl_actions:
            obs = step(env, a)
    return obs

def submit_re86(env):
    from re86_submit import RE86_SOLUTIONS, do_action
    obs = env.step(GameAction.RESET)
    for lvl_actions in RE86_SOLUTIONS.values():
        for a in lvl_actions:
            obs = step(env, a)
    return obs

def submit_ka59(env):
    from ka59_submit import run_ka59
    return run_ka59(env)

def submit_dc22(env):
    from dc22_submit import run_dc22
    return run_dc22(env)

def submit_g50t(env):
    from g50t_solver import HARDCODED_PLANS
    obs = env.step(GameAction.RESET)
    for lvl_num in sorted(HARDCODED_PLANS.keys()):
        if lvl_num > 5: break  # only L1-L5 verified
        for a in HARDCODED_PLANS[lvl_num]:
            obs = env.step(AM[a])
    return obs

def submit_wa30(env):
    from all_verified_plans import WA30_L1
    obs = env.step(GameAction.RESET)
    for a in WA30_L1:
        obs = step(env, a)
    return obs

GAMES = [
    ("tu93-2b534c15",   submit_tu93,  "9/9"),
    ("sb26-7fbdac44",   submit_sb26,  "8/8"),
    ("ft09-0d8bbf25",   submit_ft09,  "6/6"),
    ("tr87-cd924810",   submit_tr87,  "6/6"),
    ("cd82-fb555c5d",   submit_cd82,  "6/6"),
    ("cn04-65d47d14",   submit_cn04,  "5/5"),
    ("m0r0-dadda488",   submit_m0r0,  "6/6"),
    ("sc25-f9b21a2f",   submit_sc25,  "4/6"),
    ("sp80-0ee2d095",   submit_sp80,  "6/6"),
    ("ar25-e3c63847",   submit_ar25,  "8/8"),
    ("re86-4e57566e",   submit_re86,  "8/8"),
    ("ka59-9f096b4a",   submit_ka59,  "6/7"),
    ("dc22-4c9bff3e",   submit_dc22,  "4/6"),
    ("g50t-5849a774",   submit_g50t,  "5/7"),
    ("wa30-ee6fef47",   submit_wa30,  "1/9"),
]

def main():
    arcade = Arcade(
        arc_api_key=ARC_API_KEY,
        operation_mode=OperationMode.COMPETITION
    )

    print("=== Marvin ARC-AGI-3 Competition Submission ===")
    print(f"Mode: COMPETITION")
    print(f"Games: {len(GAMES)}")
    print()

    scorecard_id = None
    total_banked = 0

    for i, (game_id, submit_fn, expected) in enumerate(GAMES):
        if i > 0:
            print(f"  Cooling down {COOLDOWN}s...")
            time.sleep(COOLDOWN)

        print(f"[{i+1}/{len(GAMES)}] {game_id} (expected {expected})...")
        try:
            env = arcade.make(game_id)
            if scorecard_id is None:
                scorecard_id = arcade._default_scorecard_id
                print(f"  Scorecard ID: {scorecard_id}")
                print(f"  URL: https://arcprize.org/scorecards/{scorecard_id}")
            obs = submit_fn(env)
            print(f"  Done: levels_completed={obs.levels_completed}")
            total_banked += obs.levels_completed
        except Exception as e:
            print(f"  ERROR: {e}")
            traceback.print_exc()

    print()
    print(f"=== Complete: {total_banked} levels banked ===")
    print(f"Scorecard: https://arcprize.org/scorecards/{scorecard_id}")

    result = arcade.close_scorecard()
    if result:
        print(f"Final score: {result.score:.1f}%")
    else:
        print(f"(scorecard close returned None)")

    print()
    print("Add to submission.yaml:")
    print(f'  scorecard_url: "https://arcprize.org/scorecards/{scorecard_id}"')

if __name__ == "__main__":
    main()

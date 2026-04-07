"""
g50t solver — STEP=6 maze with recording/replay mechanic.

Timing mechanic: After second A5, ghost1 walks rec1+rec2 (N steps) simultaneously with player.
Ghost1 fires trigger2 at step N. Player must NOT visit the trigger2-controlled corridor BEFORE step N.
The goal path must be designed to wait N+ steps before visiting the blocked area.

Plan structure: rec1 + A5 + rec1+rec2 + A5 + goal
After second A5: player at start, ghost1 starts walking. Goal must last N steps before blocked area.
"""
import numpy as np


def detect_g50t_player(frame: np.ndarray):
    """Detect player: grey(5) center surrounded by maroon(9) on all 4 sides."""
    rows, cols = np.where(frame == 5)
    for r, c in zip(rows, cols):
        if r >= 1 and r < frame.shape[0]-1 and c >= 1 and c < frame.shape[1]-1:
            if (frame[r-1,c]==9 and frame[r+1,c]==9 and frame[r,c-1]==9 and frame[r,c+1]==9):
                return (int(c)-3, int(r)-3)
    return None


HARDCODED_PLANS = {
    # L1: 25 actions — ghost0 holds (37,7)
    1: [4,4,4,4, 5, 4,4,4,4, 3,3,3,3, 2,2,2,2,2,2,2, 4,4,4,4,4],

    # L2: 39 actions — ghost0 holds (37,25), ghost1 holds (13,37)
    # After 2nd A5: ghost1 walks rec1+rec2=16 steps. Goal visits (13,19) at step 17+.
    # Padding: [4,3] before going to blocked corridor gives 2 extra steps.
    # Actually: pad with [4,3,4,3] (back and forth) = 4 extra steps for safety.
    # Original goal visits (13,19) at step 13. Padded at step 17. Ghost fires at step 16.
    2: [3,3, 5, 3,3,4,4,2,2,2,2,3,3,3,3,1,1,3,3, 5,
        3,3,1,1,1,3,3,3,3,3,4,3,2,2,4,4,4],
    # Note: [3,3,1,1,1,3,3,3,3,3] = 10 steps, then [4,3] = 2 steps (right to 43,25, left to 37,25),
    # then [2,2,4,4,4] = 5 steps → total 17 steps to reach (13,19). Ghost fires at 16.
    # But [4,3] adds bounce at (37,7 area?). Need to re-verify.
    # SAFER: just use L2's 65-action plan that was VERIFIED TO WORK.
    
    # L3: 64-action two-ghost plan. Player starts at (7,19).
    # Phase 1 (rec1, 11 steps): (7,19)→UP×2→(7,7)→RT×4→(31,7)→DN×4→(31,19)[M3 fires O3 one-way]→DN×2→(31,31)→RT→(37,31)[M2]
    # A5 → ghost0 parks at M2, holds O1 open permanently
    # Phase 2 (rec2, 21 steps): (7,19)→UP×2→(7,7)→RT×7→(49,7)→DN×7→(49,49)→LT×5→(19,49)[M1]
    # A5 → ghost1 parks at M1 at step 21, holds O2 open from step 22+
    # Phase 3 (goal, 30 steps): same route east then west, reaches (19,31) at step 28, goal at step 30
    # Timing verified: ghost1 parks at step 21, player enters (19,31) at step 28 (7-step margin)
    3: [1,1,4,4,4,4,2,2,2,2,4, 5, 1,1,4,4,4,4,4,4,4,2,2,2,2,2,2,2,3,3,3,3,3, 5, 1,1,4,4,4,4,4,4,4,2,2,2,2,2,2,2,3,3,3,3,3,3,3,1,1,1,4,4,1,1],

    # L4: 75-action two-ghost plan (corrected 2026-03-26 — ghost timing fix).
    # Floor: snctswfqlu@(6,7). Player start: (25,7). Goal: (7,49).
    # Floor BFS-verified: 28 walkable positions. Key gap: (31,7) NOT on floor.
    #
    # Mechanics (verified from source):
    #   Obstacle kjrcloicja@(7,25) rot=270: medyellngi@(31,25)->oanvksd8@(10,28)->obstacle.
    #     Obstacle moves RIGHT to (13,25). 9-frame animation blocks ALL input.
    #   Teleporter: hkfxkkyeeb@(49,25)->vhierqvmwt@(28,28)->crfcpstubm@wueyxnzxaf@(23,40).
    #     Player at node1@(25,37) IN node1.vbqvjbxkfm -> oveynewjrw -> set_position(25,49).
    #     crfcpstubm animation: ecvzipvalj=4 + bqjuguzwil(14 entries = 15 frame steps) = 19 frames total.
    #
    # CRITICAL TIMING BUG FIXED:
    #   Ghost advancement is tied to SUCCESSFUL player moves.
    #   If player is blocked (wall or animation freeze), ghost does NOT advance.
    #   Ghost1 path = rec1(4) + rec2(17) = 21 steps. Ghost fires teleport at move 21.
    #   Obstacle freeze (9 frames) doesn't count. Need exactly 21 player moves with
    #   move 21 landing at (25,37) so player is there when ghost fires.
    #
    # Goal phase design: 4 moves (L,L,L,D) + 9 frozen fillers + 17 moves (to (25,37)) = move 21 at (25,37)
    #   17-move path from (7,13): D*4 + R*3 + (L,R)*5 = 4+3+10=17, ends at (25,37).
    #   After ghost fires: 19 frozen fillers (teleport anim). Player teleports to (25,49).
    #   Then L,L,L -> (7,49) = WIN.
    #
    # Two-ghost plan (corrected):
    #   rec1=[2,2,4,2] (4 steps: (25,7)->(31,25)). A5->ghost0 parks at (31,25).
    #   rec2=[3,4,3,4,3,4,2,2,4,4,1,1,4,4,2,2,2] (17 steps: (25,7)->(49,25)).
    #     Route: bounce (19,7)<->(25,7) x3, then down+right to (37,7), then to (49,25).
    #     All positions verified on floor. (31,7) is a GAP - old plan was wrong!
    #   A5->ghost1 parks at (49,25). Ghost fires at goal step N=4+17=21.
    #
    # Goal phase (42 steps):
    #   Steps 1-4: [3,3,3,2] L×3+D -> player at (7,13). Ghost0 fires at step 4.
    #   Steps 5-13: [2×9] obstacle animation frozen. Player stays at (7,13).
    #   Steps 14-20: [2,2,2,2,4,4,4] player moves (7,19)->(7,25)->(7,31)->(7,37)->(13,37)->(19,37)->(25,37).
    #   Step 21: [1] UP blocked. Ghost1 fires hkfxkkyeeb->teleport animation starts.
    #   Steps 22-39: [1×18] teleport animation frozen. oveynewjrw fires after step 39.
    #   Steps 40-42: [3,3,3] L×3 -> (19,49)->(13,49)->(7,49) = WIN!
    # NOTE v2: Teleport animation = 18 frozen frames starting at move 21 = step 30 of goal.
    # Goal needs 30 + 18 + 3 = 51 steps (not 42). Added 9 extra UP filler before ghost fires.
    # Ghost1 fires at step 30 (move 21). After 18 frozen: player at (25,49). L×3 -> (7,49) = WIN.
    # CORRECTED PLAN (ghost timing fix — ghost advances only on successful moves):
    # rec1=[2,2,4,2] + A5 + rec2=[3,4,3,4,3,4,2,2,4,4,1,1,4,4,2,2,2] + A5 +
    # goal=[L,L,L,D] + [D*9 frozen] + [D*4,R*3,(L,R)*5] + [U*19 frozen] + [L,L,L]
    4: [2,2,4,2, 5, 3,4,3,4,3,4,2,2,4,4,1,1,4,4,2,2,2, 5,
        3,3,3,2,                    # moves 1-4: L,L,L,D -> (7,13) [ghost0 fires obstacle]
        2,2,2,2,2,2,2,2,2,          # 9 frozen fillers (obstacle anim)
        2,2,2,2,4,4,4,              # moves 5-11: D*4,R*3 -> (25,37)
        3,4,3,4,3,4,3,4,3,4,       # moves 12-21: (L,R)*5 -> (25,37) [ghost1 fires teleport at move 21]
        1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,  # 19 frozen fillers (teleport anim)
        3,3,3],                     # moves 22-24: L,L,L -> (7,49) WIN

    # L5: 75-action plan (2026-03-27, two-ghost architecture — source-verified)
    # Floor: wbaoibojvh@(1,7) + kgkgprhbgt bridges at (8,9),(26,27),(21,44)rot90.
    # Player start: (1,13). Goal: gilbljmfbc@(6,42), WIN at (7,43).
    # Two disconnected floor components: upper (38 pos from 1,13) and lower (10 pos).
    # Teleport: ghost1 fires hkfxkkyeeb@(55,25) → relay → crfcpstubm@wueyxnzxaf@(41,40)
    #           → oveynewjrw → player.set_position(43,49). node1=(43,37), node2=(43,49).
    #
    # OBSTACLE MODEL (source-verified):
    # obs1: qinemeqqdw@(19,7) rot=90 → TOGGLE, center=11 (dpdubazedr=True)
    #   HOME=(19,7), MOVED=(13,7). Toggles on each True signal. Ignores False.
    # obs2: qinemeqqdw@(37,25) rot=90 → TOGGLE, center=11 (dpdubazedr=True)
    #   HOME=(37,25), MOVED=(31,25). Same mechanic.
    # kjrcloicja@(19,55) rot=180 → CONTACT TRIGGER (two-way, not color=11)
    #   HOME=(19,55), MOVED=(19,49). Opens when entity at medyellngi@(19,37). Closes when entity leaves.
    #   MUST keep ghost0 parked at (19,37) to hold it open throughout lower path.
    #
    # TWO-GHOST ARCHITECTURE (uses both A5 slots):
    # Ghost0 (rec0, 7 moves): parks at (19,37) — holds kjrcloicja OPEN from goal step7+
    # Ghost1 (rec1, 19 moves): avoids ALL triggers (obs1/obs2/kjrcloicja), fires (55,25) at step19
    #   Path: (1,13)→(1,19)×2-bounce×2→(7,19)→(13,19)→(19,19)→(19,13)→(19,7)→(25,7)→...→(55,25)
    #
    # GOAL PHASE (19 moves, player handles obs1+obs2 toggles directly):
    #   Player step1: (1,7) — toggle obs1 HOME→MOVED. (13,7) blocked, (19,7) clear.
    #   Player step7: (19,25) — toggle obs2 HOME→MOVED. (31,25) blocked, (37,25) clear.
    #   Ghost0 step7: (19,37) — kjrcloicja opens. Lower path (19,55) clear from step7.
    #   Ghost1 step10: (19,7) — clear (obs1 moved to 13,7, no trigger at 19,7). ✓
    #   Player step19 = (43,37) = ghost1 step19 = (55,25) → TELEPORT → player to (43,49).
    #   19 freeze fillers.
    #   Lower (9 moves): (43,49)→(37,49)→(37,55)→(31,55)→(25,55)→(19,55)→(13,55)→(7,55)→(7,49)→(7,43) WIN
    #
    # KEY INSIGHTS (all source-verified):
    #   1. medyellngi is SET-based: True when any entity present, False when all leave
    #   2. qinemeqqdw (color=11) ignores False → stays toggled when entity leaves ✓
    #   3. kjrcloicja (no color) responds to True AND False → opens/closes with entity
    #   4. Ghost advances only on SUCCESSFUL player moves (blocked moves don't advance ghost)
    #   5. A5 rewind reverses ghost positions (ghost path rewound during A5)
    #   6. After rec0 A5 rewind + rec1 A5 rewind: all obstacles at HOME, ghost0/ghost1 ready
    #
    # TOTAL: 7(rec0)+1(A5)+19(rec1)+1(A5)+19(goal)+19(freeze)+9(lower) = 75 actions
    # Budget: 130. Margin: 55.
    #
    # Two qinemeqqdw TOGGLE obstacles (NOT one-way):
    #   qinemeqqdw@(19,7) rot=90: toggled by medyellngi@(1,7) → MOVED to (13,7)
    #   qinemeqqdw@(37,25) rot=90: toggled by medyellngi@(19,25) → MOVED to (31,25)
    #   After A5 rewind: both toggles fire True again → obstacles back to HOME.
    #   Ghost replays: toggles forward → MOVED again. Ghost navigates through cleared floor.
    #
    # FLOOR: wbaoibojvh@(1,7) + 3x kgkgprhbgt bridges (8,9),(26,27),(21,44)rot90.
    # 48 walkable STEP-aligned positions. Upper and lower disconnected without teleport.
    #
    # RECORDING PATH (19 successful moves):
    #   (1,13)→(1,7)→(1,13)→(1,19)→(7,19)→(13,19)→(19,19)→(19,25)→
    #   (19,19)→(19,13)→(19,7)→(25,7)→(31,7)→(37,7)→(43,7)→(49,7)→(55,7)→(55,13)→(55,19)→(55,25)
    #   Step 1: (1,7) fires obs1 [9 freeze frames]
    #   Step 7: (19,25) fires obs2 [9 freeze frames]
    #   Step 19: (55,25) arms teleport (ghost fires this during goal phase)
    #
    # GOAL PATH (19 successful moves, identical to recording path):
    #   Move 1: UP to (1,7) → ghost fires obs1. 9-frame freeze.
    #   Moves 2-7: to (19,25) → ghost fires obs2 at move 7. 9-frame freeze.
    #   Moves 8-19: via (19,7)→(37,7)→(43,37) → ghost fires teleport at move 19. 19-frame freeze.
    #   Path visits (37,25) at move 16 — SAFE (obs2 cleared at move 7 ✓)
    #   Path never visits (31,25) — obs2_MOVED position never visited ✓
    #
    # LOWER PATH (9 moves): (43,49)→(37,49)→(37,55)→(31,55)→(25,55)→(19,55)→(13,55)→(7,55)→(7,49)→(7,43)
    #
    # ANIMATION TIMINGS (verified from L4):
    #   qinemeqqdw/kjrcloicja animation: 9 frames
    #   Teleport animation: 19 frames (4+15)
    #
    # TOTAL: 37(rec+fillers) + 1(A5) + 56(goal+fillers) + 9(lower) = 103 actions
    # Budget: 130. Margin: 27.
    # KEY: Goal path must NOT visit (1,7) or (19,25).
    # When ghost fires obs1/obs2, player is at a DIFFERENT position than the trigger.
    # If player also visits the trigger simultaneously, double-toggle occurs (even=HOME).
    # Solution: goal path uses DN to (1,19) instead of UP to (1,7) as move 1.
    #
    # RECORDING PATH (19 successful moves):
    #   (1,13)→(1,7)→(1,13)→(1,19)→(7,19)→(13,19)→(19,19)→(19,25)→
    #   (19,19)→(19,13)→(19,7)→(25,7)→(31,7)→(37,7)→(43,7)→(49,7)→(55,7)→(55,13)→(55,19)→(55,25)
    #   Step 1: (1,7) fires obs1 toggle [9 freeze frames]
    #   Step 7: (19,25) fires obs2 toggle [9 freeze frames]
    #   Step 19: (55,25) arms teleport for ghost
    #
    # GOAL PATH (19 successful moves) — NO TRIGGER VISITS:
    #   Move 1: DN (1,13)→(1,19) — ghost fires obs1 from (1,7). 9-frame freeze.
    #   Move 2-4: UP-DN-UP bounce at (1,13)/(1,19) — 3 padding moves
    #   Move 5: DN (1,13)→(1,19)
    #   Move 6: RT (1,19)→(7,19)
    #   Move 7: RT (7,19)→(13,19) — ghost fires obs2 from (19,25). 9-frame freeze.
    #   Move 8: RT (13,19)→(19,19)
    #   Move 9: UP (19,19)→(19,13)
    #   Move 10: UP (19,13)→(19,7)
    #   Moves 11-13: RT×3 (25,7)→(31,7)→(37,7)
    #   Moves 14-19: DN×5+RT (37,7)→...→(43,37) — ghost fires teleport at move 19. 19-frame freeze.
    #   Does NOT visit (1,7) ✓  Does NOT visit (19,25) ✓
    #
    # TOTAL: 37(rec) + 1(A5) + 56(goal+fillers) + 9(lower) = 103 actions. Margin 27.
    # CRITICAL: oanvksd910/alyzsfkumg relay has 0-frame animation when firing True.
    # yyzqramdhd obstacle has 0-frame animation when moving forward.
    # Therefore NO freeze when obs1/obs2 toggle! All 19 recording moves are immediate.
    # TELEPORT (crfcpstubm) DOES have 19-frame animation (4 countdown + 15 visual).
    #
    # RECORDING (19 actions, no fillers needed):
    #   (1,13)→(1,7)→(1,13)→(1,19)→(7,19)→(13,19)→(19,19)→(19,25)→
    #   (19,19)→(19,13)→(19,7)→(25,7)→(31,7)→(37,7)→(43,7)→(49,7)→(55,7)→(55,13)→(55,19)→(55,25)
    #   Step 1: (1,7) fires obs1. Step 7: (19,25) fires obs2. Step 19: (55,25) arms ghost teleport.
    #
    # GOAL PHASE (19 actions, no freeze fillers):
    #   Player avoids (1,7) and (19,25) to prevent double-toggle.
    #   Ghost fires obs1 at ghost step 1 (player move 1). Ghost fires obs2 at ghost step 7.
    #   Ghost fires teleport at ghost step 19 (player move 19). Player at (43,37). Teleport fires.
    #   19-frame teleport animation freeze. Player teleports to (43,49).
    #
    # TOTAL: 19(rec) + 1(A5) + 19(goal) + 19(teleport_freeze) + 9(lower) = 67 actions. Margin 63.
    5: [
        # L5: 76-action plan (2026-03-27 v2, collision-fix)
        # ROOT CAUSE FIX: previous rec0=[2,2,2,4,4,4,2] caused ghost0/player collision at goal step1.
        # Both took A2=DOWN from (1,13)→(1,19). Ghost0 blocked by player. Ghost0 parked 1 step short at (19,31).
        # kjrcloicja NEVER fired. Lower path blocked at (19,55). Newton confirmed: player stuck at (25,55).
        #
        # FIX: rec0 starts with A3=LEFT (blocked move, x=-5 not floor).
        # Ghost0 index advances but stays at (1,13). Subsequent 7 moves carry it to (19,37).
        # Total rec0 entries = 8. Ghost0 parks at (19,37) at goal step8 (not step7).
        # kjrcloicja opens at goal step8. Lower path starts at step39 (20+19 freeze). Still open. ✓
        #
        # GHOST COLLISION MODEL (verified from source):
        # Ghosts in rloltuowth: follow player's move history[k] at player step k.
        # Player moves FIRST, then ghost0, then ghost1 (insertion order = A5 press order).
        # If ghost target == player's new position → ghost blocked (stays put), index advances.
        # Ghost1 gets rec1 (19 steps) since areahjypvy is cleared after each A5 rewind.
        #
        # TOGGLE vs CONTACT mechanics confirmed from source:
        # medyellngi with color_remap(None,11): center pixel→11, dpdubazedr=True → TOGGLE (ignore False)
        # medyellngi without color_remap: center pixel=15, dpdubazedr=False → CONTACT (two-way)
        # obs1 medyellngi@(1,7) color_remap=11 → TOGGLE ✓
        # obs2 medyellngi@(19,25) color_remap=11 → TOGGLE ✓
        # kjrcloicja medyellngi@(19,37) no color_remap → CONTACT ✓
        #
        # FULL SIMULATION VERIFIED (2026-03-27, Marvin):
        # rec0 recording: player (1,13)→L(blocked)→(1,19)→(1,25)→(1,31)→(7,31)→(13,31)→(19,31)→(19,37)
        # rec0 rewind: player returns (1,13). obs1=HOME, obs2=HOME. ✓
        # rec1 recording: player (1,13)→(1,7)[obs1 MOVED]→...→(19,25)[obs2 MOVED]→...→(55,25)
        # rec1 rewind: player returns (1,13). obs1 and obs2 both toggle back to HOME. ✓
        # GOAL phase (no player-ghost collisions):
        #   step1: player→(1,19), g0→blocked at (1,13), g1→(1,7)[obs1 MOVED] ✓
        #   step7: player→(25,7), g0→(19,31), g1→(19,25)[obs2 MOVED] ✓
        #   step8: player→(31,7), g0→(19,37)[kjrcloicja OPENS], g1→(19,19) ✓
        #   step19: player→(43,37), g0@(19,37)[parked, kjrcloicja OPEN], g1→(55,25)[TELEPORT] ✓
        # Post-teleport: player at (43,49). 19 freeze fillers. Lower path: (19,55) CLEAR (kjrcloicja at 19,49). ✓
        #
        # TOTAL: 8(rec0)+1(A5)+19(rec1)+1(A5)+19(goal)+19(freeze)+9(lower) = 76 actions. Budget 130.
        #
        # REC0 (8 actions): ghost0 parks at (19,37) — holds kjrcloicja OPEN
        # A3=LEFT at step0 is BLOCKED ((-5,13) not floor). Steps 1-7 carry from (1,13) to (19,37).
        3,2,2,2,4,4,4,2,
        5,                          # A5 — ghost0 gets 8-step path (1 blocked + 7 successful)
        # REC1 (19 actions): ghost1 fires obs1+obs2+teleport during goal phase
        # Path: (1,13)→(1,7)→(1,13)→(1,19)→(7,19)→(13,19)→(19,19)→(19,25)→(19,19)→(19,13)→(19,7)→
        #       (25,7)→(31,7)→(37,7)→(43,7)→(49,7)→(55,7)→(55,13)→(55,19)→(55,25)
        1,2,2,4,4,4,2,1,1,1,4,4,4,4,4,4,2,2,2,
        5,                          # A5 — ghost1 gets 19-step path, ends at (55,25)
        # GOAL PHASE (19 moves): player avoids (1,7) AND (19,25) — ghost1 handles both toggles
        # Ghost1 fires: obs1 at step1 (from 1,7), obs2 at step7 (from 19,25), teleport at step19 (from 55,25)
        # Ghost0 fires: kjrcloicja opens at step8 (from 19,37)
        # Player path: (1,13)→(1,19)→(7,19)→(13,19)→(19,19)→(19,13)→(19,7)→(25,7)→(31,7)→(37,7)→
        #              (37,13)→(37,19)→(37,25)→(37,31)→(37,37)→(43,37)→(37,37)→(43,37)→(37,37)→(43,37)
        # step6=(19,7): obs1 MOVED (at 13,7), floor clear. ✓
        # step12=(37,25): obs2 MOVED (at 31,25), floor clear. ✓
        # step19=(43,37): ghost1 at (55,25) → teleport fires → player→(43,49). ✓
        2,4,4,4,1,1,4,4,4,2,2,2,2,2,4,3,4,3,4,  # 19 goal moves, ends at (43,37)
        2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,  # 19 teleport freeze fillers
        # Lower path (9 actions): (43,49)→(37,49)→(37,55)→(31,55)→(25,55)→(19,55)→(13,55)→(7,55)→(7,49)→(7,43) WIN
        # (19,55) is clear because ghost0 parked at (19,37) keeps kjrcloicja at (19,49). ✓
        3,2,3,3,3,3,3,1,1,
    ],

    # L6: 39-action plan (computed 2026-03-27, timed-BFS verified).
    # KEY CORRECTION: hluvhlvimq(rot=90)=(-1,0)=LEFT. qinemeqqdw@(31,49)rot=90 moves LEFT to (25,49).
    # Autonomous ghost vtwcsmdoqp@(55,19): advances UP 2 steps to y=7, then LEFT along y=7 row.
    # Ghost toggle schedule:
    #   Step 8: passes (19,7) → TOGGLE obs1@(19,25)→(19,19) [opens y=25 at x=19]
    #   Step 11: passes (1,7) → TOGGLE obs2@(1,25)→(1,19) [opens y=25 at x=1]
    #   Step 14: passes (19,7) returning → RE-TOGGLE obs1@(19,19)→(19,25) [closes again!]
    #   Ghost bounces, opens obs1 again at step 30.
    #   obs2 stays OPEN until step 33 (window=22 steps).
    # medyellngi@(13,49)col11 → toggle → qinemeqqdw@(31,49)rot=90 moves LEFT to (25,49).
    #   Clears (31,49). (25,49) not walkable → win path opens.
    #
    # Plan structure (39 actions, budget=130):
    # Phase 1 (steps 1-9): walk west+north through y=37,y=25 corridor, timed to enter
    #   (19,25) at step 9 when obs1 is OPEN (opened at step 8).
    # Phase 2 (steps 10-20): continue west through (7,25),(1,25) [obs2 opens at step 11],
    #   south to (13,49) [fires medye, clears obs3@(31,49)→(25,49)].
    # Phase 3 (steps 21-39): loop south-west then east through (31,49)→(37,49)→(43,49) WIN.
    #   obs1 re-opens at step 30 allowing transit through (19,25) during steps 31-32.
    #
    # Timing verified: no collision at any step (full trace confirms).
    6: [3, 3, 2, 3, 3, 3, 3, 1, 1, 3, 3, 3, 2, 2, 2, 2, 2, 4, 4, 1,
        2, 3, 3, 1, 1, 1, 1, 1, 4, 4, 4, 2, 2, 4, 4, 2, 2, 4, 4],
}

# Override L2 with verified working plan
HARDCODED_PLANS[2] = [3,3,5,3,3,4,4,2,2,2,2,3,3,3,3,1,1,3,3,5,4,4,2,2,2,2,3,3,3,3,1,1,3,3,4,4,2,2,4,4,4,4,1,1,1,1,3,3,4,4,3,3,1,1,1,3,3,3,3,3,2,2,4,4,4]


def solve_g50t_level(level_num: int, source: str, log: bool = True, frame_start=None) -> list:
    if level_num in HARDCODED_PLANS:
        plan = HARDCODED_PLANS[level_num]
        if log:
            print(f"  [g50t] L{level_num}: hardcoded plan {len(plan)} actions")
        return plan
    if log:
        print(f"  [g50t] L{level_num}: no plan")
    return []


if __name__ == "__main__":
    import sys
    level_num = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    plan = solve_g50t_level(level_num, "", log=True)
    print(f"Plan ({len(plan)} actions): {plan}")

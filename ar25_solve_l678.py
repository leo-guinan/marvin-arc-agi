#!/usr/bin/env python3
"""Fast solver for ar25 L6-L8 using pure-Python reflection computation.
Key optimization: compute reflections in pure Python (validated to match game engine),
use bitmask set-cover for 2-piece combinations."""
import sys, json, time, numpy as np
from collections import deque
from itertools import permutations
sys.path.insert(0, 'environment_files/ar25/e3c63847')
from ar25 import Ar25
from arcengine import GameAction
from arcengine.enums import ActionInput

AM = {1: GameAction.ACTION1, 2: GameAction.ACTION2, 3: GameAction.ACTION3,
      4: GameAction.ACTION4, 5: GameAction.ACTION5}

def navigate_to_level(target_li, sols):
    g = Ar25()
    g.perform_action(ActionInput(id=GameAction.RESET))
    for li in range(target_li):
        key = "L%d" % (li + 1)
        if key not in sols or sols[key] is None:
            return None
        for a in sols[key]:
            g.perform_action(ActionInput(id=AM[a]))
    if g.level_index != target_li:
        return None
    return g

def compute_reflections_py(cells, axes, W=21, H=21, max_depth=12):
    """Pure Python BFS reflection - matches game engine exactly.
    Returns set of (x,y) cells covered (within grid bounds)."""
    all_covered = set()
    visited = set()
    queue = deque()
    
    for (cx, cy) in cells:
        if 0 <= cx < W and 0 <= cy < H:
            pos = (cx, cy)
            if pos not in visited:
                visited.add(pos)
                queue.append((pos, 0))
                all_covered.add(pos)
    
    while queue:
        pos, depth = queue.popleft()
        if depth > max_depth:
            continue
        x, y = pos
        
        for atype, apos in axes:
            if atype == 'v':
                nx = 2 * apos - x
                ny = y
            else:
                nx = x
                ny = 2 * apos - y
            
            npos = (nx, ny)
            if npos in visited:
                continue
            visited.add(npos)
            queue.append((npos, depth + 1))
            if 0 <= nx < W and 0 <= ny < H:
                all_covered.add(npos)
    
    return all_covered

def get_piece_offsets(s):
    """Get non-transparent pixel offsets from sprite position."""
    offsets = []
    px = s.pixels
    for r in range(px.shape[0]):
        for c in range(px.shape[1]):
            if px[r, c] != -1:
                offsets.append((c, r))
    return offsets

def compute_path(ix, iy, tx, ty):
    path = []
    dx = tx - ix; dy = ty - iy
    if dx > 0: path.extend([4] * dx)
    elif dx < 0: path.extend([3] * (-dx))
    if dy > 0: path.extend([2] * dy)
    elif dy < 0: path.extend([1] * (-dy))
    return path

def get_info(s):
    return {
        'vax': "zxikvwjsyl" in s.tags and "edyhkfhkcf" in s.tags,
        'hax': "ezdsyuixsn" in s.tags and "edyhkfhkcf" in s.tags,
        'piece': "gljpmsnsnx" in s.tags,
        'pw': s.pixels.shape[1], 'ph': s.pixels.shape[0]
    }

def solve_level(g, budget=320):
    """Solve with 4 selectables using pure-Python reflections."""
    sel = g.xefwpvwoh
    n = len(sel)
    W, H = g.huzumkfia, g.aqnahsxpq
    infos = [get_info(s) for s in sel]
    
    axis_idxs = [i for i in range(n) if infos[i]['vax'] or infos[i]['hax']]
    piece_idxs = [i for i in range(n) if infos[i]['piece']]
    
    # If there are items that are neither axis nor piece
    other_idxs = [i for i in range(n) if i not in axis_idxs and i not in piece_idxs]
    if other_idxs:
        print(f"  WARNING: other selectables: {other_idxs}")
        for oi in other_idxs:
            print(f"    [{oi}] tags={list(sel[oi].tags)}")
    
    print(f"  Axes: {axis_idxs}, Pieces: {piece_idxs}")
    
    # Get target positions as list for bitmask indexing
    target_list = [(t.x, t.y) for t in g.mqedygxur]
    target_set = set(target_list)
    # Remove duplicates
    target_list = list(target_set)
    n_targets = len(target_list)
    target_idx = {t: i for i, t in enumerate(target_list)}
    all_target_mask = (1 << n_targets) - 1
    print(f"  Targets: {n_targets}")
    
    # Get piece pixel offsets
    piece_offsets = {}
    for pi in piece_idxs:
        piece_offsets[pi] = get_piece_offsets(sel[pi])
        print(f"  Piece [{pi}]: {len(piece_offsets[pi])} cells")
    
    # Initial positions
    init_pos = {i: (sel[i].x, sel[i].y) for i in range(n)}
    sel_idx = g.xefwpvwoh.index(g.llludejph) if g.llludejph in g.xefwpvwoh else 0
    
    # Axis ranges
    axis_ranges = {}
    for ai in axis_idxs:
        if infos[ai]['vax']:
            axis_ranges[ai] = list(range(W))
        else:
            axis_ranges[ai] = list(range(H))
    
    # Piece position ranges
    piece_ranges = {}
    for pi in piece_idxs:
        piece_ranges[pi] = [(x, y) for x in range(W - infos[pi]['pw'] + 1) 
                            for y in range(H - infos[pi]['ph'] + 1)]
    
    sizes = []
    for i in range(n):
        if i in axis_ranges: sizes.append(len(axis_ranges[i]))
        elif i in piece_ranges: sizes.append(len(piece_ranges[i]))
        else: sizes.append(1)  # other - keep at original position
    print(f"  Ranges: {sizes}")
    
    best = None
    best_len = budget + 1
    t0 = time.time()
    wins = 0
    
    # Identify which axis index is horizontal and which is vertical
    vax_ai = None
    hax_ai = None
    for ai in axis_idxs:
        if infos[ai]['vax']: vax_ai = ai
        if infos[ai]['hax']: hax_ai = ai
    
    ax0_range = axis_ranges[axis_idxs[0]] if len(axis_idxs) > 0 else [None]
    ax1_range = axis_ranges[axis_idxs[1]] if len(axis_idxs) > 1 else [None]
    
    total_ax = len(ax0_range) * len(ax1_range)
    ax_cnt = 0
    
    for ax0_pos in ax0_range:
        for ax1_pos in ax1_range:
            ax_cnt += 1
            
            # Determine actual axis positions
            axes = []
            ax_positions = {}
            if len(axis_idxs) > 0:
                ai = axis_idxs[0]
                if infos[ai]['vax']:
                    axes.append(('v', ax0_pos))
                    ax_positions[ai] = (ax0_pos, init_pos[ai][1])
                else:
                    axes.append(('h', ax0_pos))
                    ax_positions[ai] = (init_pos[ai][0], ax0_pos)
            if len(axis_idxs) > 1:
                ai = axis_idxs[1]
                if infos[ai]['vax']:
                    axes.append(('v', ax1_pos))
                    ax_positions[ai] = (ax1_pos, init_pos[ai][1])
                else:
                    axes.append(('h', ax1_pos))
                    ax_positions[ai] = (init_pos[ai][0], ax1_pos)
            
            if len(piece_idxs) == 0:
                # No pieces, just check if axes alone win
                # (shouldn't happen for L6-L8 but handle anyway)
                continue
            
            elif len(piece_idxs) == 1:
                pi = piece_idxs[0]
                for p0 in piece_ranges[pi]:
                    cells = [(p0[0] + ox, p0[1] + oy) for ox, oy in piece_offsets[pi]]
                    covered = compute_reflections_py(cells, axes, W, H)
                    if target_set <= covered:
                        wins += 1
                        all_pos = dict(ax_positions)
                        all_pos[pi] = p0
                        path = best_path(all_pos, init_pos, sel_idx, n)
                        if len(path) < best_len:
                            best = path; best_len = len(path)
                            print(f"    WIN axes={tuple(ax_positions.values())} p={p0}: "
                                  f"{len(path)} acts [{time.time()-t0:.1f}s]")
            
            elif len(piece_idxs) == 2:
                pi0, pi1 = piece_idxs
                
                # Precompute bitmask coverage for each position of each piece
                p0_masks = {}
                for p0 in piece_ranges[pi0]:
                    cells = [(p0[0] + ox, p0[1] + oy) for ox, oy in piece_offsets[pi0]]
                    covered = compute_reflections_py(cells, axes, W, H)
                    mask = 0
                    for t in covered:
                        if t in target_idx:
                            mask |= (1 << target_idx[t])
                    p0_masks[p0] = mask
                
                p1_masks = {}
                for p1 in piece_ranges[pi1]:
                    cells = [(p1[0] + ox, p1[1] + oy) for ox, oy in piece_offsets[pi1]]
                    covered = compute_reflections_py(cells, axes, W, H)
                    mask = 0
                    for t in covered:
                        if t in target_idx:
                            mask |= (1 << target_idx[t])
                    p1_masks[p1] = mask
                
                # Find combinations that cover all targets
                # Optimization: group p1 masks by value, for each p0 mask check if complement exists
                # Better: for each p0, compute remaining = all_target_mask & ~p0_mask
                # then check if any p1_mask covers remaining
                
                # Build sorted list of p1 masks for fast lookup
                p1_list = list(p1_masks.items())
                
                for p0, m0 in p0_masks.items():
                    remaining = all_target_mask & ~m0
                    if remaining == 0:
                        # p0 alone covers everything
                        wins += 1
                        all_pos = dict(ax_positions)
                        all_pos[pi0] = p0
                        all_pos[pi1] = piece_ranges[pi1][0]  # any position for p1
                        path = best_path(all_pos, init_pos, sel_idx, n)
                        if len(path) < best_len:
                            best = path; best_len = len(path)
                            print(f"    WIN axes p0={p0} alone: {len(path)} acts [{time.time()-t0:.1f}s]")
                        continue
                    
                    for p1, m1 in p1_list:
                        if (m0 | m1) == all_target_mask:
                            wins += 1
                            all_pos = dict(ax_positions)
                            all_pos[pi0] = p0
                            all_pos[pi1] = p1
                            path = best_path(all_pos, init_pos, sel_idx, n)
                            if len(path) < best_len:
                                best = path; best_len = len(path)
                                print(f"    WIN ax={tuple(ax_positions.values())} "
                                      f"p=({p0},{p1}): {len(path)} acts [{time.time()-t0:.1f}s]")
            
            if ax_cnt % 50 == 0:
                elapsed = time.time() - t0
                print(f"  Axis combo {ax_cnt}/{total_ax} [{elapsed:.1f}s] wins={wins}")
    
    elapsed = time.time() - t0
    print(f"  Done: {wins} wins in {elapsed:.1f}s, best={best_len if best else 'None'}")
    return best

def best_path(all_pos, init_pos, sel_idx, n):
    """Find shortest action sequence for given target positions."""
    best = None
    for perm in permutations(range(n)):
        path = []; cur = sel_idx
        for idx in perm:
            while cur != idx:
                path.append(5); cur = (cur+1)%n
            ix, iy = init_pos[idx]
            tx, ty = all_pos[idx]
            path.extend(compute_path(ix, iy, tx, ty))
        if best is None or len(path) < len(best):
            best = path
    return best

def verify(sol, target_li, sols):
    g = navigate_to_level(target_li, sols)
    if g is None: return False
    for a in sol:
        g.perform_action(ActionInput(id=AM[a]))
    if target_li < 7:
        return g.level_index == target_li + 1
    else:
        return g._state.name == 'WIN'

def verify_with_game_engine(sol, target_li, sols):
    """Verify using game engine's win check before executing actions."""
    g = navigate_to_level(target_li, sols)
    if g is None: return False
    
    # Save initial state
    init = {i: (sel.x, sel.y) for i, sel in enumerate(g.xefwpvwoh)}
    
    # Execute actions
    for a in sol:
        g.perform_action(ActionInput(id=AM[a]))
    
    if target_li < 7:
        return g.level_index == target_li + 1
    else:
        return g._state.name == 'WIN'

if __name__ == '__main__':
    with open('ar25_solutions.json') as f:
        sols = json.load(f)
    
    baselines = {6: 159, 7: 152, 8: 66}
    
    for level_num in [6, 7, 8]:
        target_li = level_num - 1
        key = f"L{level_num}"
        
        if key in sols and sols[key] is not None:
            print(f"\n{key}: already solved ({len(sols[key])} acts)")
            continue
        
        print(f"\n{'='*60}")
        print(f"SOLVING {key} (baseline {baselines[level_num]})")
        print(f"{'='*60}")
        
        g = navigate_to_level(target_li, sols)
        if g is None:
            print(f"Can't reach {key}")
            break
        
        n = len(g.xefwpvwoh)
        print(f"  {n} selectables, {len(g.mqedygxur)} targets, budget={g.zdrbnrjbr.fefqmpmfqu}")
        for i, s in enumerate(g.xefwpvwoh):
            info = get_info(s)
            kind = "VAXIS" if info['vax'] else ("HAXIS" if info['hax'] else "PIECE")
            marker = " <--" if s == g.llludejph else ""
            print(f"    [{i}] {s.name}@({s.x},{s.y}) sz={s.pixels.shape} {kind}{marker}")
        
        sol = solve_level(g, budget=baselines[level_num])
        
        if sol is not None:
            print(f"  Verifying {key}...")
            ok = verify(sol, target_li, sols)
            if ok:
                sols[key] = sol
                print(f"  {key} SOLVED + VERIFIED: {len(sol)} acts")
                with open('ar25_solutions.json', 'w') as f:
                    json.dump(sols, f, indent=2)
            else:
                print(f"  {key} VERIFY FAILED!")
                # Don't break, might be reflection mismatch
        else:
            print(f"  {key} UNSOLVED")
            break
    
    print("\nResults:")
    for k in ["L1","L2","L3","L4","L5","L6","L7","L8"]:
        if k in sols and sols[k] is not None:
            print(f"  {k}: {len(sols[k])} acts")
        else:
            print(f"  {k}: unsolved")

"""
tr87 solver — formal grammar rewriting game.

Mechanics:
- A3/A4 moves selector left/right through editable chains
- A1/A2 decrements/increments variant of entire selected chain (cycles mod 7)
- Win when applying rules to input produces the output row
- Selector wraps around total chain count

Modes:
- Basic (L1-L3): edit output row to match rules(input). Rules fixed.
- double_translation (L4): edit output to match rules(rules(input)).
- alter_rules (L5): edit rules so rules(input)==output (output fixed).
- alter_rules+tree_translation (L6): edit rules for tree expansion.
"""

import random
import sys
import os
import re

KJGICBTGRT = 7  # variants per symbol type (1..7)
VARIANT_SEEDS = [7, 7, 32, 18, 23, 11]
NXK_W = 5
NXK_H = 5
NXK_STEP = 7
IQR_W = 11


def variant(name): return int(name[-1])
def prefix(name): return name[:-1]
def cycle_v(name, steps): return prefix(name) + str((variant(name) + steps - 1) % KJGICBTGRT + 1)


def get_sprite_containing(nxk_dict, px, py):
    for (sx, sy), name in nxk_dict.items():
        if sx <= px < sx + NXK_W and sy <= py < sy + NXK_H:
            return name, (sx, sy)
    return None, None


def parse_tr87_level(source: str, level_num: int) -> dict:
    level_sections = re.split(r'#\s*Level\s+\d+', source)
    if level_num > len(level_sections) - 1:
        return {"error": "level_not_found"}

    level_src = level_sections[level_num]
    sprite_re = re.compile(r'sprites\["([^"]+)"\]\.clone\(\)\.set_position\((\d+),\s*(\d+)\)')
    placements = [(m.group(1), int(m.group(2)), int(m.group(3))) for m in sprite_re.finditer(level_src)]

    flags = {}
    for flag in ["double_translation", "alter_rules", "tree_translation"]:
        if f'"{flag}": True' in level_src:
            flags[flag] = True

    bg_y = next((y for n, x, y in placements if n == "background"), None)

    nxk_by_pos = {(x, y): name for name, x, y in placements if name.startswith("nxkictbbvzt")}
    iqr_positions = sorted([(x, y) for n, x, y in placements if n == "iqrduxrukrk"], key=lambda p: (p[1], p[0]))

    def chain_left(sx, sy):
        chain, x = [], sx
        while (s := nxk_by_pos.get((x, sy))):
            chain.insert(0, s); x -= NXK_STEP
        return chain

    def chain_right(sx, sy):
        chain, x = [], sx
        while (s := nxk_by_pos.get((x, sy))):
            chain.append(s); x += NXK_STEP
        return chain

    rules = []
    for ix, iy in iqr_positions:
        ln, lp = get_sprite_containing(nxk_by_pos, ix, iy)
        rn, rp = get_sprite_containing(nxk_by_pos, ix + IQR_W, iy)
        if ln and rn:
            lchain = chain_left(lp[0], lp[1])
            rchain = chain_right(rp[0], rp[1])
            if lchain and rchain:
                rules.append((lchain, rchain))

    if bg_y is None:
        return {"error": "no_bg", "rules": rules, "flags": flags}

    bottom_nxk = sorted([(name, x, y) for (x, y), name in nxk_by_pos.items() if y > bg_y], key=lambda p: (p[2], p[1]))
    ys = sorted(set(p[2] for p in bottom_nxk))
    bottom_rows = {y: [n for n, x, sy in bottom_nxk if sy == y] for y in ys}

    sorted_ys = sorted(bottom_rows.keys())
    return {
        "rules": rules,
        "flags": flags,
        "zvojhrjxxm": bottom_rows.get(sorted_ys[0], []) if sorted_ys else [],
        "ztgmtnnufb_initial": bottom_rows.get(sorted_ys[1], []) if len(sorted_ys) > 1 else [],
    }


def simulate_on_set_level(level_num: int, level_data: dict) -> dict:
    level_idx = level_num - 1
    flags = level_data["flags"]
    rules = level_data["rules"]
    zvojhrjxxm = list(level_data.get("zvojhrjxxm", []))
    ztgmtnnufb_raw = list(level_data.get("ztgmtnnufb_initial", []))
    var_seed = VARIANT_SEEDS[level_idx] if level_idx < len(VARIANT_SEEDS) else 0
    rng = random.Random(var_seed)

    if flags.get("alter_rules"):
        new_rules = []
        for lchain, rchain in rules:
            sl = rng.randint(0, 6)
            new_l = [cycle_v(s, sl) for s in lchain]
            sr = rng.randint(0, 6)
            new_r = [cycle_v(s, sr) for s in rchain]
            new_rules.append((new_l, new_r))
        return {"ztgmtnnufb": list(ztgmtnnufb_raw), "zvojhrjxxm": zvojhrjxxm, "rules": new_rules, "flags": flags}
    else:
        new_ztg = []
        for sp in ztgmtnnufb_raw:
            shift = rng.randint(0, 6)
            new_ztg.append(cycle_v(sp, shift))
        return {"ztgmtnnufb": new_ztg, "zvojhrjxxm": zvojhrjxxm, "rules": rules, "flags": flags}


def apply_rules_once(sequence: list, rules: list):
    i, result = 0, []
    while i < len(sequence):
        for l, r in rules:
            n = len(l)
            if i + n <= len(sequence) and sequence[i:i+n] == l:
                result.extend(r); i += n; break
        else:
            return None
    return result


def find_min_shift_between(chain_a: list, chain_b: list):
    """
    Find the uniform shift s such that all chain_a[i] shifted by s == chain_b[i].
    Returns (shift, cost) where cost = min(fwd, bwd).
    Returns None if not uniformly achievable.
    """
    if len(chain_a) != len(chain_b):
        return None
    shifts = set()
    for a, b in zip(chain_a, chain_b):
        s = (variant(b) - variant(a)) % KJGICBTGRT
        shifts.add(s)
    if len(shifts) != 1:
        return None
    s = shifts.pop()
    fwd = s
    bwd = KJGICBTGRT - s if s > 0 else 0
    cost = min(fwd, bwd)
    action = 2 if fwd <= bwd else 1  # A2=increment, A1=decrement
    return {"shift": s, "cost": cost, "action": action, "presses": cost}


def solve_basic(state: dict, log: bool) -> list:
    """L1-L3: edit output row to match rules(input)."""
    zv = state["zvojhrjxxm"]
    ztg = state["ztgmtnnufb"]
    rules = state["rules"]

    target = apply_rules_once(zv, rules)
    if target is None:
        if log: print("  [tr87] basic: no rule match")
        return []

    if log: print(f"  [tr87] basic target: {[s[-3:] for s in target]}")
    return gen_row_plan(ztg, target)


def solve_double(state: dict, log: bool) -> list:
    """L4: double_translation, edit output row."""
    zv = state["zvojhrjxxm"]
    ztg = state["ztgmtnnufb"]
    rules = state["rules"]

    mid = apply_rules_once(zv, rules)
    if mid is None:
        if log: print("  [tr87] double: no rule match pass1")
        return []
    target = apply_rules_once(mid, rules)
    if target is None:
        if log: print("  [tr87] double: no rule match pass2")
        return []

    if log: print(f"  [tr87] double target: {[s[-3:] for s in target]}")
    return gen_row_plan(ztg, target)


def gen_row_plan(current: list, target: list) -> list:
    """Generate A1/A2/A4 plan to transform current symbols -> target symbols."""
    if len(current) != len(target):
        return []
    plan = []
    sel = 0
    cur = list(current)
    for i in range(len(cur)):
        gv, tv = variant(cur[i]), variant(target[i])
        while sel < i:
            plan.append(4); sel += 1
        if gv == tv:
            continue
        fwd = (tv - gv) % KJGICBTGRT
        bwd = (gv - tv) % KJGICBTGRT
        plan.extend([2 if fwd <= bwd else 1] * min(fwd, bwd))
        cur[i] = target[i]
    return plan


def solve_alter_rules(state: dict, log: bool) -> list:
    """L5: alter_rules. Edit rule chains so rules(input)==output."""
    zv = state["zvojhrjxxm"]
    ztg = state["ztgmtnnufb"]
    rules = state["rules"]  # already shifted (game state)
    flags = state["flags"]

    # Find target rules by brute-force (8 chains, 7^8=5.7M combos is too slow for 6+ rules)
    # Instead: derive target analytically.
    # For non-tree: we need rules such that apply_rules(zv, rules) == ztg
    # For tree: apply_tree(zv, rules) == ztg

    # Strategy: find which rules should match which input tokens, then compute required chain shifts.
    if flags.get("tree_translation"):
        return solve_alter_tree(state, log)
    else:
        return solve_alter_basic(state, log)


def solve_alter_basic(state: dict, log: bool) -> list:
    """alter_rules without tree_translation (L5). Uses analytical approach."""
    return solve_alter_analytical(state, log)


def solve_alter_analytical(state: dict, log: bool) -> list:
    """Analytical alter_rules for larger rule sets."""
    zv = state["zvojhrjxxm"]
    ztg = state["ztgmtnnufb"]
    rules = state["rules"]

    # Try to assign each input token to a rule, collect constraints on shifts
    # Then check if constraints are satisfiable.
    n_rules = len(rules)

    from itertools import product
    # Only shift lchains, not rchains — find lchain shifts that parse input
    # Then for each assignment, compute required rchain shifts to produce ztg

    # Enumerate possible rule assignments for input sequence
    def find_assignments(seq, rules, shifts_l):
        """Try to parse seq using rules with given lchain shifts."""
        shifted_rules = []
        for i, (l, r) in enumerate(rules):
            sl = shifts_l[i]
            new_l = [cycle_v(s, sl) for s in l]
            shifted_rules.append(new_l)
        i, assignments = 0, []
        while i < len(seq):
            matched = False
            for ri, sl in enumerate(shifted_rules):
                n = len(sl)
                if i+n <= len(seq) and seq[i:i+n] == sl:
                    assignments.append(ri)
                    i += n; matched = True; break
            if not matched:
                return None
        return assignments

    # Brute-force lchain shifts only (7^n_rules combos)
    for shifts_l in product(range(KJGICBTGRT), repeat=n_rules):
        assignments = find_assignments(zv, rules, list(shifts_l))
        if assignments is None:
            continue
        # We have a valid parse. Now compute required rchain shifts to produce ztg.
        # Build output from rchains
        out_pos = 0
        valid = True
        shifts_r = [None] * n_rules
        out_chunks = []
        for ri in assignments:
            l, r = rules[ri]
            sl = shifts_l[ri]
            rlen = len(r)
            if out_pos + rlen > len(ztg):
                valid = False; break
            target_chunk = ztg[out_pos:out_pos+rlen]
            # Compute uniform shift for rchain
            sr_vals = set((variant(target_chunk[j]) - variant(r[j])) % KJGICBTGRT for j in range(rlen))
            if len(sr_vals) != 1:
                valid = False; break
            sr = sr_vals.pop()
            if shifts_r[ri] is not None and shifts_r[ri] != sr:
                valid = False; break
            shifts_r[ri] = sr
            out_chunks.append((ri, sl, sr))
            out_pos += rlen
        if not valid or out_pos != len(ztg):
            continue
        # Fill unassigned shifts
        for i in range(n_rules):
            if shifts_r[i] is None:
                shifts_r[i] = 0

        shifts = []
        for i in range(n_rules):
            shifts.extend([shifts_l[i], shifts_r[i]])

        plan = gen_chain_plan(rules, shifts)
        if log: print(f"  [tr87] alter_analytical: plan={len(plan)} actions")
        return plan

    if log: print("  [tr87] alter_analytical: no solution")
    return []


def solve_alter_tree(state: dict, log: bool) -> list:
    """alter_rules + tree_translation (L6). Analytical solver."""
    zv = state["zvojhrjxxm"]
    ztg = state["ztgmtnnufb"]
    rules = state["rules"]

    # Structure: A-rules consume input (A-type lchain) -> produce B elements
    # B-rules consume B elements (B-type lchain) -> produce C elements (output)
    # Win: for each input token, find matching A-rule, expand each rchain B-element
    # via matching B-rule, concatenated result == ztg
    #
    # Strategy:
    # 1. For each possible parse of input using A-rule lchains (find lchain shifts),
    # 2. For each A-rule used, determine what B-elements its rchain must produce
    #    (by looking at what B-rules produce what portion of ztg),
    # 3. Compute required sr_a (A-rule rchain shift) and (sl_b, sr_b) (B-rule shifts).
    # This avoids 7^12 brute-force.

    n_rules = len(rules)
    from itertools import product as iproduct

    def apply_tree_check(zv_seq, ztg_seq, shifted_rules):
        i, out_i = 0, 0
        while i < len(zv_seq):
            for l, r in shifted_rules:
                n = len(l)
                if i+n <= len(zv_seq) and zv_seq[i:i+n] == l:
                    for e in r:
                        for l2, r2 in shifted_rules:
                            if l2[0] == e:
                                if ztg_seq[out_i:out_i+len(r2)] != r2:
                                    return False
                                out_i += len(r2)
                                break
                        else:
                            return False
                    i += n; break
            else:
                return False
        return out_i == len(ztg_seq)

    # Enumerate lchain shifts for A-rules only (rules where lchain[0] starts with A)
    a_rule_indices = [i for i, (l, r) in enumerate(rules) if l[0][-2] == 'A']
    b_rule_indices = [i for i, (l, r) in enumerate(rules) if l[0][-2] == 'B']

    # Try all lchain shifts for A-rules to parse input
    for sl_a_tuple in iproduct(range(KJGICBTGRT), repeat=len(a_rule_indices)):
        sl_a = {a_rule_indices[k]: sl_a_tuple[k] for k in range(len(a_rule_indices))}

        # Try to parse input
        i, parse = 0, []
        valid = True
        while i < len(zv):
            matched = False
            for ri in a_rule_indices:
                l = rules[ri][0]
                sl = sl_a[ri]
                shifted_l = [cycle_v(s, sl) for s in l]
                n = len(shifted_l)
                if i+n <= len(zv) and zv[i:i+n] == shifted_l:
                    parse.append(ri); i += n; matched = True; break
            if not matched:
                valid = False; break
        if not valid:
            continue

        # Build output structure: which B-rules expand which output portion
        # For each A-rule in parse, we need to determine its rchain (B-elements) and
        # which B-rule expands each B-element to produce the corresponding ztg portion.
        # We derive constraints on (sr_a, sl_b, sr_b) analytically.

        # Try all rchain shifts for A-rules
        for sr_a_tuple in iproduct(range(KJGICBTGRT), repeat=len(a_rule_indices)):
            sr_a = {a_rule_indices[k]: sr_a_tuple[k] for k in range(len(a_rule_indices))}

            # For each used A-rule, compute shifted rchain
            # Then for each B-element, find which B-rule (and with what shift) produces the ztg portion
            out_pos = 0
            all_ok = True
            b_rule_shifts = {}  # b_rule_idx -> (sl_b, sr_b)

            for ri in parse:
                r = rules[ri][1]
                sr = sr_a[ri]
                shifted_r = [cycle_v(s, sr) for s in r]

                for b_elem in shifted_r:
                    # Find B-rule: lchain shifted to b_elem
                    found_b = False
                    for bri in b_rule_indices:
                        bl = rules[bri][0]
                        # Need: cycle_v(bl[0], sl_b) == b_elem
                        sl_b = (variant(b_elem) - variant(bl[0])) % KJGICBTGRT
                        # Check prefix compatibility
                        if cycle_v(bl[0], sl_b) != b_elem:
                            continue
                        # Check existing B-rule lchain shift constraint
                        if bri in b_rule_shifts and b_rule_shifts[bri][0] != sl_b:
                            continue

                        br = rules[bri][1]
                        br_len = len(br)
                        if out_pos + br_len > len(ztg):
                            continue
                        target_chunk = ztg[out_pos:out_pos+br_len]

                        # Compute sr_b: all br elements shift uniformly to target
                        sr_shifts_b = set((variant(tc) - variant(bc)) % KJGICBTGRT for bc, tc in zip(br, target_chunk))
                        if len(sr_shifts_b) != 1:
                            continue
                        sr_b = sr_shifts_b.pop()

                        if bri in b_rule_shifts and b_rule_shifts[bri][1] != sr_b:
                            continue

                        b_rule_shifts[bri] = (sl_b, sr_b)
                        out_pos += br_len
                        found_b = True
                        break

                    if not found_b:
                        all_ok = False; break
                if not all_ok:
                    break

            if not all_ok or out_pos != len(ztg):
                continue

            # Found solution! Build shifts array
            shifts = [0] * (n_rules * 2)
            for k, ri in enumerate(a_rule_indices):
                shifts[ri*2] = sl_a[ri]
                shifts[ri*2+1] = sr_a[ri]
            for bri, (sl_b, sr_b) in b_rule_shifts.items():
                shifts[bri*2] = sl_b
                shifts[bri*2+1] = sr_b

            plan = gen_chain_plan(rules, shifts)
            if log:
                print(f"  [tr87] alter_tree: plan={len(plan)} actions")
            return plan

    if log:
        print("  [tr87] alter_tree: no solution found")
    return []


def gen_chain_plan(rules: list, shifts) -> list:
    """
    Generate plan to apply per-chain shifts from current state.
    shifts: flat list [sl0, sr0, sl1, sr1, ...]
    Selector moves right (A4) through chains in order: l0,r0,l1,r1,...
    """
    n_chains = len(rules) * 2
    plan = []
    sel = 0

    for i in range(n_chains):
        rule_idx = i // 2
        is_r = (i % 2 == 1)
        chain = rules[rule_idx][1 if is_r else 0]
        shift = shifts[i]

        # Move selector to position i
        while sel < i:
            plan.append(4); sel += 1

        if shift == 0:
            continue

        fwd = shift
        bwd = KJGICBTGRT - shift
        if fwd <= bwd:
            plan.extend([2] * fwd)
        else:
            plan.extend([1] * bwd)

    return plan


def solve_tr87_level(level_num: int, source: str, log: bool = True) -> list:
    """Solve tr87 level level_num. Returns action list (1=A1, 2=A2, 3=A3, 4=A4)."""
    level_data = parse_tr87_level(source, level_num)
    if not level_data or "error" in level_data:
        if log: print(f"  [tr87] L{level_num}: parse failed: {level_data}")
        return []

    state = simulate_on_set_level(level_num, level_data)
    flags = state["flags"]

    if log:
        print(f"  [tr87] L{level_num}: input={[s[-3:] for s in state['zvojhrjxxm']]}")
        print(f"  [tr87] L{level_num}: output={[s[-3:] for s in state['ztgmtnnufb']]}")
        print(f"  [tr87] L{level_num}: rules={len(state['rules'])} flags={flags}")

    if flags.get("alter_rules"):
        plan = solve_alter_rules(state, log)
    elif flags.get("double_translation"):
        plan = solve_double(state, log)
    else:
        plan = solve_basic(state, log)

    if log: print(f"  [tr87] L{level_num}: plan={len(plan)} actions")
    return plan


if __name__ == "__main__":
    game_dir = os.path.join(os.path.dirname(__file__), "environment_files", "tr87", "cd924810")
    with open(os.path.join(game_dir, "tr87.py")) as f:
        source = f.read()

    level_num = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    plan = solve_tr87_level(level_num, source, log=True)
    print(f"\nFinal plan ({len(plan)} actions): {plan}")

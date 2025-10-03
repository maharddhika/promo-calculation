# any_n_for_fixed_price.py
from dataclasses import dataclass
from typing import List, Optional, Dict, Any, Tuple

@dataclass
class LineItem:
    sku: str
    unit_price: int  # smallest currency unit
    qty: int

@dataclass
class DiscountResult:
    total_discount: int
    per_item: List[Dict[str, Any]]  # one entry per input line with breakdown
    meta: Dict[str, Any]

def _round_nearest(x: float) -> int:
    return int(x + 0.5) if x >= 0 else int(x - 0.5)

def apply_any_n_for_fixed_price(
    items: List[LineItem],
    n: int,
    fixed_price: int,
    *,
    eligible_skus: Optional[List[str]] = None,
    cap_total: Optional[int] = None,
    max_groups: Optional[int] = None,
) -> DiscountResult:
    # --- Robust input coercion ---
    try:
        n = int(n)
    except Exception:
        raise ValueError("Parameter 'n' must be an integer")
    try:
        fixed_price = int(fixed_price)
    except Exception:
        raise ValueError("Parameter 'fixed_price' must be an integer")
    if max_groups is not None:
        try:
            max_groups = int(max_groups)
        except Exception:
            raise ValueError("Parameter 'max_groups' must be an integer when provided")
    if cap_total is not None:
        try:
            cap_total = int(cap_total)
        except Exception:
            raise ValueError("Parameter 'cap_total' must be an integer when provided")

    assert n >= 1, "n must be >= 1"
    assert fixed_price >= 0, "fixed_price must be non-negative"

    # Expand items into unit list for grouping
    unit_list: List[Tuple[int, int, str]] = []  # (unit_price, line_index, sku)
    for idx, li in enumerate(items):
        if eligible_skus is not None and li.sku not in eligible_skus:
            continue
        for _ in range(li.qty):
            unit_list.append((int(li.unit_price), idx, li.sku))

    if not unit_list:
        return DiscountResult(
            total_discount=0,
            per_item=[{
                "sku": li.sku,
                "qty": li.qty,
                "unit_price": li.unit_price,
                "eligible": (eligible_skus is None or li.sku in eligible_skus),
                "line_discount": 0
            } for li in items],
            meta={
                "n": n,
                "fixed_price": fixed_price,
                "eligible_skus": eligible_skus,
                "groups_formed": 0,
                "cap_total": cap_total,
                "max_groups": max_groups,
                "scaled": False
            }
        )

    unit_list.sort(key=lambda t: t[0], reverse=True)
    total_units: int = len(unit_list)
    groupable_units: int = (total_units // n) * n
    if max_groups is not None:
        groupable_units = min(groupable_units, max_groups * n)

    groupable_units = int(groupable_units)

    units_for_groups = unit_list[:groupable_units]
    groups = [units_for_groups[i:i+n] for i in range(0, len(units_for_groups), n)]

    # Prepare per-line discount accumulator
    line_discounts = [0 for _ in items]
    group_discounts = []
    for g in groups:
        group_sum = sum(u[0] for u in g)
        group_disc = max(group_sum - fixed_price, 0)
        group_discounts.append(group_disc)

        if group_disc == 0:
            continue

        for price, line_idx, _sku in g:
            share = group_disc * (price / group_sum) if group_sum > 0 else 0
            line_discounts[line_idx] += _round_nearest(share)

    running_total = sum(line_discounts)

    # Cap total if needed (proportional scaling over lines that got discount)
    scaled = False
    if cap_total is not None and running_total > cap_total:
        scaled = True
        scale = cap_total / running_total if running_total > 0 else 0
        running_total = 0
        for i, d in enumerate(line_discounts):
            scaled_d = _round_nearest(d * scale)
            line_discounts[i] = scaled_d
            running_total += scaled_d

    out = []
    for idx, li in enumerate(items):
        out.append({
            "sku": li.sku,
            "qty": li.qty,
            "unit_price": li.unit_price,
            "eligible": (eligible_skus is None or li.sku in eligible_skus),
            "line_discount": line_discounts[idx],
        })

    meta = {
        "n": n,
        "fixed_price": fixed_price,
        "eligible_skus": eligible_skus,
        "groups_formed": len(groups),
        "cap_total": cap_total,
        "max_groups": max_groups,
        "scaled": scaled,
        "group_discounts": group_discounts,
    }
    return DiscountResult(total_discount=sum(line_discounts), per_item=out, meta=meta)

# mix_match_cheapest_percent.py
from dataclasses import dataclass
from typing import List, Optional, Dict, Any, Tuple
import math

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

def _round_amount(x: float, mode: str = "nearest") -> int:
    if mode == "floor":
        return math.floor(x)
    if mode == "ceil":
        return math.ceil(x)
    return int(x + 0.5) if x >= 0 else int(x - 0.5)

def apply_mix_match_cheapest_percent(
    items: List[LineItem],
    n: int,
    bps: int,
    *,
    eligible_skus: Optional[List[str]] = None,
    cap_total: Optional[int] = None,
    max_groups: Optional[int] = None,
    rounding: str = "nearest",
) -> DiscountResult:
    """
    Mix & Match – percentage discount on the cheapest unit of each group:
      - For every group of n eligible units in the cart, apply 'bps' off to the group's cheapest unit.
      - Units are sorted by price desc and grouped sequentially by n to maximize benefit.
      - Discount per group = round(cheapest_price * bps/10000, rounding).
      - Allocation: discount goes entirely to the line owning that cheapest unit.

    Parameters:
      n: group size (>=2)
      bps: basis points for percentage (e.g., 5000 = 50%)
      eligible_skus: if provided, only these SKUs participate; otherwise all
      cap_total: optional cap on total discount
      max_groups: optional max groups to apply
      rounding: 'nearest' (default), 'floor', or 'ceil' for per-group discount rounding
    """
    # robust coercion
    n = int(n)
    bps = int(bps)
    assert n >= 2, "n must be >= 2"
    assert bps >= 0, "bps must be non-negative"

    if max_groups is not None:
        max_groups = int(max_groups)
    if cap_total is not None:
        cap_total = int(cap_total)

    # Expand to unit list
    units: List[Tuple[int, int, str]] = []  # (unit_price, line_index, sku)
    for idx, li in enumerate(items):
        if eligible_skus is not None and li.sku not in eligible_skus:
            continue
        for _ in range(li.qty):
            units.append((int(li.unit_price), idx, li.sku))

    # If nothing eligible -> zero result
    if not units:
        return DiscountResult(
            total_discount=0,
            per_item=[{
                "sku": li.sku, "qty": li.qty, "unit_price": li.unit_price,
                "eligible": (eligible_skus is None or li.sku in eligible_skus),
                "line_discount": 0
            } for li in items],
            meta={
                "n": n, "bps": bps, "eligible_skus": eligible_skus,
                "groups_formed": 0, "cap_total": cap_total, "max_groups": max_groups,
                "rounding": rounding, "scaled": False
            }
        )

    # Sort by price desc and group
    units.sort(key=lambda t: t[0], reverse=True)
    total_units = len(units)
    groupable_units = (total_units // n) * n
    if max_groups is not None:
        groupable_units = min(groupable_units, max_groups * n)
    groupable_units = int(groupable_units)

    use_units = units[:groupable_units]
    groups = [use_units[i:i+n] for i in range(0, len(use_units), n)]

    # Accumulate discounts per line
    line_discounts = [0 for _ in items]
    group_info = []
    for g in groups:
        cheapest_price, cheapest_line, cheapest_sku = g[-1]
        per_group_disc = _round_amount(cheapest_price * (bps / 10000.0), mode=rounding)
        if per_group_disc > 0:
            line_discounts[cheapest_line] += per_group_disc
        group_info.append({
            "cheapest_sku": cheapest_sku,
            "cheapest_price": int(cheapest_price),
            "discount_bps": bps,
            "group_discount": per_group_disc
        })

    running_total = sum(line_discounts)

    # Apply cap_total if needed
    scaled = False
    if cap_total is not None and running_total > cap_total:
        scaled = True
        scale = cap_total / running_total if running_total > 0 else 0
        running_total = 0
        for i, d in enumerate(line_discounts):
            scaled_d = _round_amount(d * scale, mode="nearest")
            line_discounts[i] = scaled_d
            running_total += scaled_d

    # Build per_item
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
        "bps": bps,
        "eligible_skus": eligible_skus,
        "groups_formed": len(groups),
        "cap_total": cap_total,
        "max_groups": max_groups,
        "rounding": rounding,
        "scaled": scaled,
        "groups": group_info,
    }
    return DiscountResult(total_discount=sum(line_discounts), per_item=out, meta=meta)

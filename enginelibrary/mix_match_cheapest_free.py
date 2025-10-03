# mix_match_cheapest_free.py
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

def apply_mix_match_cheapest_free(
    items: List[LineItem],
    n: int,
    *,
    eligible_skus: Optional[List[str]] = None,
    cap_total: Optional[int] = None,
    max_groups: Optional[int] = None,
) -> DiscountResult:
    try:
        n = int(n)
    except Exception:
        raise ValueError("Parameter 'n' must be an integer")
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

    assert n >= 2, "n must be >= 2 for 'cheapest free' logic"

    units: List[Tuple[int, int, str]] = []
    for idx, li in enumerate(items):
        if eligible_skus is not None and li.sku not in eligible_skus:
            continue
        for _ in range(li.qty):
            units.append((int(li.unit_price), idx, li.sku))

    if not units:
        return DiscountResult(
            total_discount=0,
            per_item=[{
                "sku": li.sku, "qty": li.qty, "unit_price": li.unit_price,
                "eligible": (eligible_skus is None or li.sku in eligible_skus),
                "line_discount": 0
            } for li in items],
            meta={
                "n": n,
                "eligible_skus": eligible_skus,
                "groups_formed": 0,
                "cap_total": cap_total,
                "max_groups": max_groups,
                "scaled": False
            }
        )

    units.sort(key=lambda t: t[0], reverse=True)
    total_units = len(units)
    groupable_units = (total_units // n) * n
    if max_groups is not None:
        groupable_units = min(groupable_units, max_groups * n)
    groupable_units = int(groupable_units)

    use_units = units[:groupable_units]
    groups = [use_units[i:i+n] for i in range(0, len(use_units), n)]

    line_discounts = [0 for _ in items]
    free_units_info = []
    for g in groups:
        cheapest_price, cheapest_line, cheapest_sku = g[-1]
        line_discounts[cheapest_line] += int(cheapest_price)
        free_units_info.append({
            "line_index": cheapest_line,
            "sku": cheapest_sku,
            "free_price": int(cheapest_price)
        })

    running_total = sum(line_discounts)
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
        "eligible_skus": eligible_skus,
        "groups_formed": len(groups),
        "cap_total": cap_total,
        "max_groups": max_groups,
        "scaled": scaled,
        "free_units": free_units_info,
    }
    return DiscountResult(total_discount=sum(line_discounts), per_item=out, meta=meta)

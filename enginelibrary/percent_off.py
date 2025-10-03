# percent_off.py
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict, Any
import math

@dataclass
class LineItem:
    sku: str
    unit_price: int  # in smallest currency unit (e.g., Rupiah)
    qty: int

@dataclass
class DiscountResult:
    total_discount: int
    per_item: List[Dict[str, Any]]  # one entry per input line with breakdown
    meta: Dict[str, Any]

def _round_amount(x: float, mode: str = "nearest") -> int:
    """
    Rounds a monetary float to integer (smallest currency unit), with modes:
    - 'floor': round down
    - 'ceil' : round up
    - 'nearest': standard round half away from zero
    """
    if mode == "floor":
        return math.floor(x)
    if mode == "ceil":
        return math.ceil(x)
    # default: nearest (half away from zero)
    return int(x + 0.5) if x >= 0 else int(x - 0.5)

def apply_percent_off(
    items: List[LineItem],
    bps: int,
    *,  # force keyword-only for options
    rounding: str = "nearest",
    cap_per_item: Optional[int] = None,
    cap_total: Optional[int] = None,
) -> DiscountResult:
    """
    Apply a single percent-off rate to each line, independently.
    - bps: basis points (e.g., 1500 = 15.00%)
    - cap_per_item: optional maximum discount per line item (applied to the whole line)
    - cap_total: optional maximum discount across all lines

    Formula (per line):
      raw_per_unit = unit_price * (bps / 10000)
      disc_per_unit = round(raw_per_unit, rounding)
      line_discount = min(disc_per_unit * qty, cap_per_item?)  # if provided

    Returns DiscountResult with per-line breakdown and total, respecting cap_total.
    """
    assert bps >= 0, "bps must be non-negative"
    out = []
    running_total = 0

    for li in items:
        raw_per_unit = li.unit_price * (bps / 10000.0)
        disc_per_unit = _round_amount(raw_per_unit, mode=rounding)
        line_discount = disc_per_unit * li.qty
        if cap_per_item is not None:
            line_discount = min(line_discount, cap_per_item)

        out.append({
            "sku": li.sku,
            "qty": li.qty,
            "unit_price": li.unit_price,
            "bps": bps,
            "disc_per_unit": disc_per_unit,
            "line_discount": line_discount,
        })
        running_total += line_discount

    if cap_total is not None and running_total > cap_total:
        # scale down proportionally to respect cap_total
        scale = cap_total / running_total if running_total > 0 else 0
        scaled_total = 0
        for rec in out:
            scaled = _round_amount(rec["line_discount"] * scale, mode="nearest")
            rec["line_discount_scaled"] = scaled
            scaled_total += scaled
        meta = {
            "bps": bps,
            "rounding": rounding,
            "cap_per_item": cap_per_item,
            "cap_total": cap_total,
            "scaled": True,
        }
        return DiscountResult(total_discount=scaled_total, per_item=out, meta=meta)

    meta = {
        "bps": bps,
        "rounding": rounding,
        "cap_per_item": cap_per_item,
        "cap_total": cap_total,
        "scaled": False,
    }
    return DiscountResult(total_discount=running_total, per_item=out, meta=meta)

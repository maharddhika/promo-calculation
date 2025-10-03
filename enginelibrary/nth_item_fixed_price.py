# nth_item_fixed_price.py
from dataclasses import dataclass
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
    per_item: List[Dict[str, Any]]
    meta: Dict[str, Any]

def _round_amount(x: float, mode: str = "nearest") -> int:
    if mode == "floor":
        return math.floor(x)
    if mode == "ceil":
        return math.ceil(x)
    return int(x + 0.5) if x >= 0 else int(x - 0.5)

def apply_nth_fixed_price(
    items: List[LineItem],
    n: int,
    fixed_price: int,
    *,
    cap_per_item: Optional[int] = None,
    cap_total: Optional[int] = None,
) -> DiscountResult:
    """
    Nth item fixed price: for every block of n units, 1 unit's price becomes `fixed_price`.
    Example: '2nd @ Rp1.000' -> n=2, fixed_price=1000.

    Per-line formula:
      discounted_units = floor(qty / n)
      per_unit_disc = max(unit_price - fixed_price, 0)
      line_discount = per_unit_disc * discounted_units
      if cap_per_item provided -> min(line_discount, cap_per_item)

    If cap_total is provided, proportionally scale discounts to respect the cap.
    """
    assert n >= 1, "n must be >= 1"
    assert fixed_price >= 0, "fixed_price must be non-negative"

    out: List[Dict[str, Any]] = []
    running_total = 0

    for li in items:
        discounted_units = li.qty // n
        per_unit_disc = max(li.unit_price - fixed_price, 0)
        line_discount = per_unit_disc * discounted_units

        if cap_per_item is not None:
            line_discount = min(line_discount, cap_per_item)

        out.append({
            "sku": li.sku,
            "qty": li.qty,
            "unit_price": li.unit_price,
            "n": n,
            "fixed_price": fixed_price,
            "discounted_units": discounted_units,
            "disc_per_unit": per_unit_disc,
            "line_discount": line_discount,
        })
        running_total += line_discount

    if cap_total is not None and running_total > cap_total:
        scale = cap_total / running_total if running_total > 0 else 0
        scaled_total = 0
        for rec in out:
            scaled = int(rec["line_discount"] * scale + 0.5)  # nearest
            rec["line_discount_scaled"] = scaled
            scaled_total += scaled
        meta = {
            "n": n,
            "fixed_price": fixed_price,
            "cap_per_item": cap_per_item,
            "cap_total": cap_total,
            "scaled": True,
        }
        return DiscountResult(total_discount=scaled_total, per_item=out, meta=meta)

    meta = {
        "n": n,
        "fixed_price": fixed_price,
        "cap_per_item": cap_per_item,
        "cap_total": cap_total,
        "scaled": False,
    }
    return DiscountResult(total_discount=running_total, per_item=out, meta=meta)

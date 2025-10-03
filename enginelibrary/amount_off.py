# amount_off.py
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict, Any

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

def apply_amount_off(
    items: List[LineItem],
    amount: int,
    *,
    cap_per_item: Optional[int] = None,
    cap_total: Optional[int] = None,
    allow_over_discount: bool = False,
) -> DiscountResult:
    """
    Flat discount amount per unit for each line.
      line_discount_raw = amount * qty
      If cap_per_item is provided: line_discount = min(line_discount_raw, cap_per_item)
      If allow_over_discount is False (default), line discount cannot exceed line subtotal (unit_price * qty).

    If cap_total is provided, total discount across lines is limited to cap_total by proportional scaling.
    """
    assert amount >= 0, "amount must be non-negative"
    out = []
    running_total = 0

    for li in items:
        line_subtotal = li.unit_price * li.qty
        line_discount = amount * li.qty
        if cap_per_item is not None:
            line_discount = min(line_discount, cap_per_item)
        if not allow_over_discount:
            # Do not exceed the line subtotal
            line_discount = min(line_discount, line_subtotal)

        out.append({
            "sku": li.sku,
            "qty": li.qty,
            "unit_price": li.unit_price,
            "amount_per_unit": amount,
            "line_subtotal": line_subtotal,
            "line_discount": line_discount,
        })
        running_total += line_discount

    if cap_total is not None and running_total > cap_total:
        # scale down proportionally to respect cap_total
        scale = cap_total / running_total if running_total > 0 else 0
        scaled_total = 0
        for rec in out:
            scaled = int(rec["line_discount"] * scale + 0.5)  # nearest integer
            rec["line_discount_scaled"] = scaled
            scaled_total += scaled
        meta = {
            "amount": amount,
            "cap_per_item": cap_per_item,
            "cap_total": cap_total,
            "allow_over_discount": allow_over_discount,
            "scaled": True,
        }
        return DiscountResult(total_discount=scaled_total, per_item=out, meta=meta)

    meta = {
        "amount": amount,
        "cap_per_item": cap_per_item,
        "cap_total": cap_total,
        "allow_over_discount": allow_over_discount,
        "scaled": False,
    }
    return DiscountResult(total_discount=running_total, per_item=out, meta=meta)

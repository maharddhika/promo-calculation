# fixed_bundle_price.py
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

@dataclass
class BundleDef:
    name: str
    components: List[Tuple[str, int]]  # list of (sku, required_qty) per bundle
    fixed_price: int                   # price for the whole bundle

def _round_nearest(x: float) -> int:
    return int(x + 0.5) if x >= 0 else int(x - 0.5)

def _find_line(items: List[LineItem], sku: str) -> Optional[int]:
    for i, li in enumerate(items):
        if li.sku == sku:
            return i
    return None

def apply_fixed_bundle_price(
    items: List[LineItem],
    bundles: List[BundleDef],
    *,
    cap_total: Optional[int] = None,
    max_bundles_per_def: Optional[int] = None,
) -> DiscountResult:
    # Prepare per-line discount accumulator
    line_discounts = [0 for _ in items]

    # Work on mutable remaining qty
    remaining = [li.qty for li in items]

    # Track meta
    formed: Dict[str, int] = {b.name: 0 for b in bundles}
    bundle_details = []

    for b in bundles:
        # How many bundles can we form given remaining stock?
        max_possible = float('inf')
        group_base = 0
        missing = False

        comp_data = []
        for sku, req in b.components:
            idx = _find_line(items, sku)
            if idx is None or req <= 0:
                missing = True
                max_possible = 0
                break
            avail = remaining[idx] // req if req > 0 else 0
            max_possible = min(max_possible, avail)
            group_base += items[idx].unit_price * req
            comp_data.append((idx, req))

        if missing or max_possible <= 0:
            continue

        if max_bundles_per_def is not None:
            max_possible = min(max_possible, max_bundles_per_def)

        per_bundle_disc = max(group_base - b.fixed_price, 0)
        if per_bundle_disc <= 0:
            continue

        for _ in range(int(max_possible)):
            group_sum = group_base
            if group_sum <= 0:
                continue
            for idx, req in comp_data:
                contrib = items[idx].unit_price * req
                share = per_bundle_disc * (contrib / group_sum)
                line_discounts[idx] += _round_nearest(share)
                remaining[idx] -= req
            formed[b.name] += 1
            bundle_details.append({"bundle": b.name, "discount": per_bundle_disc})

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

    per_item = []
    for i, li in enumerate(items):
        per_item.append({
            "sku": li.sku,
            "qty": li.qty,
            "unit_price": li.unit_price,
            "line_discount": line_discounts[i],
        })

    meta = {
        "formed_bundles": formed,
        "bundle_details": bundle_details,
        "cap_total": cap_total,
        "max_bundles_per_def": max_bundles_per_def,
        "scaled": scaled,
    }
    return DiscountResult(total_discount=sum(line_discounts), per_item=per_item, meta=meta)

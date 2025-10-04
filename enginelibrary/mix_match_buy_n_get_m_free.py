# enginelibrary/mix_match_buy_n_get_m_free.py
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
    per_item: List[Dict[str, Any]]
    meta: Dict[str, Any]

def _round_nearest(x: float) -> int:
    return int(x + 0.5) if x >= 0 else int(x - 0.5)

def apply_buy_n_get_m_free(
    items: List[LineItem],
    n: int,
    m: int,
    *,
    eligible_skus: Optional[List[str]] = None,
    cap_total: Optional[int] = None,
    max_groups: Optional[int] = None,
) -> DiscountResult:
    """
    Buy N Get M Free (Mix & Match, cheapest):
      - Ambil semua unit dari SKU yang eligible.
      - Urutkan unit by price desc, bentuk grup berukuran (n + m).
      - Di setiap grup, M unit termurah digratiskan (diskon = sum harga M termurah).
      - Alokasikan diskon ke line item pemilik unit gratis tsb.
      - cap_total: scaling proporsional atas total diskon.

    Contoh: B2G1 -> n=2, m=1 -> ukuran grup=3, 1 termurah gratis.
    """
    # koersi & validasi
    n = int(n); m = int(m)
    if max_groups is not None: max_groups = int(max_groups)
    if cap_total is not None:  cap_total  = int(cap_total)
    assert n >= 1 and m >= 1, "n dan m harus >= 1"
    group_size = n + m
    assert group_size >= 2, "ukuran grup minimal 2 unit"

    # expand ke level unit
    units: List[Tuple[int, int, str]] = []  # (unit_price, line_index, sku)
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
                "n": n, "m": m, "eligible_skus": eligible_skus,
                "groups_formed": 0, "cap_total": cap_total,
                "max_groups": max_groups, "scaled": False
            }
        )

    # sort desc dan bentuk grup
    units.sort(key=lambda t: t[0], reverse=True)
    total_units = len(units)
    groupable_units = (total_units // group_size) * group_size
    if max_groups is not None:
        groupable_units = min(groupable_units, max_groups * group_size)
    groupable_units = int(groupable_units)

    use_units = units[:groupable_units]
    groups = [use_units[i:i+group_size] for i in range(0, len(use_units), group_size)]

    # akumulasi diskon per line
    line_discounts = [0 for _ in items]
    free_units_info = []
    for g in groups:
        # g sudah dalam urutan desc; M termurah ada di ekor
        cheapest = g[-m:]                       # ambil M elemen terakhir
        for price, line_idx, sku in cheapest:
            line_discounts[line_idx] += int(price)
            free_units_info.append({
                "line_index": line_idx,
                "sku": sku,
                "free_price": int(price)
            })

    running_total = sum(line_discounts)
    scaled = False
    if cap_total is not None and running_total > cap_total:
        scaled = True
        scale = cap_total / running_total if running_total > 0 else 0
        running_total = 0
        for i, d in enumerate(line_discounts):
            sd = _round_nearest(d * scale)
            line_discounts[i] = sd
            running_total += sd

    per_item = []
    for idx, li in enumerate(items):
        per_item.append({
            "sku": li.sku,
            "qty": li.qty,
            "unit_price": li.unit_price,
            "eligible": (eligible_skus is None or li.sku in eligible_skus),
            "line_discount": line_discounts[idx],
        })

    meta = {
        "n": n,
        "m": m,
        "group_size": group_size,
        "eligible_skus": eligible_skus,
        "groups_formed": len(groups),
        "cap_total": cap_total,
        "max_groups": max_groups,
        "scaled": scaled,
        "free_units": free_units_info,
    }
    return DiscountResult(total_discount=sum(line_discounts), per_item=per_item, meta=meta)

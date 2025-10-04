# buy_n_get_m_free_cheapest.py
from dataclasses import dataclass
from typing import List, Optional, Dict, Any

@dataclass
class LineItem:
    sku: str
    unit_price: int  # smallest currency unit (e.g., rupiah)
    qty: int

@dataclass
class DiscountResult:
    total_discount: int
    per_item: List[Dict[str, Any]]  # breakdown per input line
    meta: Dict[str, Any]

def apply_buy_n_get_m_free_cheapest(
    items: List[LineItem],
    *,
    buy_n: int,                  # N (wajib)
    get_m: int,                  # M (wajib)
    eligible_skus: Optional[List[str]] = None,  # None = semua SKU eligible
    max_groups: Optional[int] = None,           # batasi jumlah kelompok (opsional)
    cap_total: Optional[int] = None             # batasi total diskon (opsional)
) -> DiscountResult:
    """
    Buy N Get M Free (Mix & Match, termurah gratis).
    Aturan:
      - Ambil SEMUA unit dari SKU yang eligible (mix-match group).
      - Urutkan unit eligible berdasarkan harga unit DESC.
      - Bentuk kelompok berukuran (N+M) berurutan dari list tersebut.
      - Pada setiap kelompok, N unit pertama dianggap "dibayar", M unit berikutnya (yang lebih murah)
        menjadi free → diskon = sum(harga unit gratis itu).
      - Kelipatan otomatis: jumlah kelompok = floor(total_eligible_units / (N+M)), dibatasi max_groups jika ada.
      - Diskon dialokasikan per-barisan sesuai unit gratis yang jatuh ke baris itu.
      - Jika cap_total ditetapkan dan total melebihi cap, diskon di-scale proporsional per-barisan.

    Return:
      DiscountResult(total_discount, per_item=[{sku, qty, unit_price, eligible, line_discount}], meta={...})
    """
    assert isinstance(buy_n, int) and buy_n > 0, "buy_n harus int > 0"
    assert isinstance(get_m, int) and get_m > 0, "get_m harus int > 0"

    # 1) Kumpulkan unit eligible (ekspansi per qty)
    units = []  # list of tuples (unit_price, line_index, sku)
    line_count = len(items)
    eligible_mask = []
    for idx, li in enumerate(items):
        elig = (eligible_skus is None) or (li.sku in (eligible_skus or []))
        eligible_mask.append(elig)
        if not elig or li.qty <= 0 or li.unit_price <= 0:
            continue
        for _ in range(li.qty):
            units.append((li.unit_price, idx, li.sku))

    group_size = buy_n + get_m
    if group_size <= 0 or len(units) < group_size:
        # Tidak cukup unit untuk membentuk grup
        return DiscountResult(
            total_discount=0,
            per_item=[{
                "sku": li.sku,
                "qty": li.qty,
                "unit_price": li.unit_price,
                "eligible": eligible_mask[i],
                "line_discount": 0
            } for i, li in enumerate(items)],
            meta={
                "buy_n": buy_n,
                "get_m": get_m,
                "eligible_skus": eligible_skus,
                "groups_formed": 0,
                "max_groups": max_groups,
                "cap_total": cap_total,
                "scaled": False,
                "free_units": []
            }
        )

    # 2) Urutkan unit eligible berdasar harga DESC (mahal → murah)
    units.sort(key=lambda t: t[0], reverse=True)

    # 3) Tentukan jumlah grup yang bisa dibentuk
    possible_groups = len(units) // group_size
    groups = possible_groups if max_groups is None else min(possible_groups, int(max_groups))

    # 4) Ambil M unit gratis pada tiap grup (posisi [buy_n : buy_n+get_m])
    free_units = []  # list of (unit_price, line_index, sku)
    for g in range(groups):
        start = g * group_size
        # Paid: units[start : start+buy_n]
        # Free: units[start+buy_n : start+buy_n+get_m]
        free_units.extend(units[start + buy_n : start + buy_n + get_m])

    # 5) Akumulasi diskon per baris
    line_discounts = [0] * line_count
    for price, idx, _sku in free_units:
        line_discounts[idx] += int(price)

    total = sum(line_discounts)

    # 6) Terapkan cap_total jika ada (scale proporsional per-line)
    scaled = False
    if cap_total is not None and total > int(cap_total):
        scaled = True
        cap = int(cap_total)
        if total > 0:
            # scale factor & rounding nearest (half up)
            def r(x: float) -> int:
                return int(x + 0.5) if x >= 0 else int(x - 0.5)
            factor = cap / total
            new_total = 0
            for i, d in enumerate(line_discounts):
                sd = r(d * factor)
                line_discounts[i] = sd
                new_total += sd
            total = new_total

    # 7) Build output
    per_item = []
    for i, li in enumerate(items):
        per_item.append({
            "sku": li.sku,
            "qty": li.qty,
            "unit_price": li.unit_price,
            "eligible": eligible_mask[i],
            "line_discount": line_discounts[i],
        })

    meta = {
        "buy_n": buy_n,
        "get_m": get_m,
        "eligible_skus": eligible_skus,
        "groups_formed": groups,
        "max_groups": max_groups,
        "cap_total": cap_total,
        "scaled": scaled,
        "free_units": [
            {"sku": sku, "unit_price": price} for (price, _idx, sku) in free_units
        ],
    }
    return DiscountResult(total_discount=total, per_item=per_item, meta=meta)

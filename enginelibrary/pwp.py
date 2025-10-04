# pwp.py
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import math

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

def _round_amount(x: float, mode: str = "nearest") -> int:
    if mode in ("floor", "down"): return math.floor(x)
    if mode in ("ceil", "up"):    return math.ceil(x)
    return int(x + 0.5) if x >= 0 else int(x - 0.5)

def apply_pwp(
    items: List[LineItem],
    *,
    trigger_sku: str,
    trigger_qty: int,           # jumlah A yang memicu
    reward_sku: str,            # SKU B yang didiskon khusus
    reward_per_trigger: int = 1,# limit B per A (mis: 1)
    fixed_price: Optional[int] = None,  # jika PWP harga khusus
    bps: Optional[int] = None,          # jika PWP diskon persen (basis points)
    rounding: str = "nearest",
    max_groups: Optional[int] = None,   # batasi kelipatan
    cap_total: Optional[int] = None     # batas total diskon
) -> DiscountResult:
    """
    Purchase With Purchase:
      - Total group = floor(total_trigger_units / trigger_qty)
      - desired_reward_units = group * reward_per_trigger
      - reward_units_from_invoice = min(desired, qty reward di invoice)
      - Diskon per unit reward:
          * fixed_price: max(unit_price - fixed_price, 0)
          * percent (bps): round(unit_price * bps/10000, rounding)
      - Diskon hanya dialokasikan pada baris reward_sku yang ada.
      - Opsi cap_total → scaling proporsional.
    """
    assert trigger_qty >= 1, "trigger_qty >= 1"
    assert reward_per_trigger >= 1, "reward_per_trigger >= 1"
    assert (fixed_price is not None) ^ (bps is not None), "Pilih salah satu: fixed_price ATAU bps"

    # validasi awal
    if (fixed_price is None) == (bps is None):  # keduanya None atau keduanya ada
        raise ValueError("Choose exactly ONE: fixed_price OR bps")

    if fixed_price is not None and fixed_price < 0:
        raise ValueError("fixed_price must be >= 0")
    if bps is not None and bps < 0:
        raise ValueError("bps must be >= 0")

    # 1) hitung kelipatan trigger → jatah reward
    total_trigger_units = sum(li.qty for li in items if li.sku == trigger_sku)
    groups = total_trigger_units // trigger_qty
    if max_groups is not None:
        groups = min(groups, int(max_groups))
    desired_reward_units = groups * reward_per_trigger

    # 2) reward yang benar2 ada di invoice
    total_reward_units = sum(li.qty for li in items if li.sku == reward_sku)
    reward_units_from_invoice = min(desired_reward_units, total_reward_units)

    # 3) alokasikan diskon ke baris reward
    out: List[Dict[str, Any]] = []
    running_total = 0
    remaining_to_apply = reward_units_from_invoice

    for li in items:
        applied_units = 0
        line_discount = 0

        if li.sku == reward_sku and remaining_to_apply > 0:
            apply_units = min(li.qty, remaining_to_apply)

            # --- sebelum patch (yang memicu error) ---
            # if fixed_price is not None:
            #     disc_per_unit = max(li.unit_price - int(fixed_price), 0)
            # else:
            #     disc_per_unit = _round_amount(li.unit_price * (int(bps)/10000.0), mode=rounding)

            # --- setelah patch (aman untuk type checker) ---
            if fixed_price is not None:
                fp: int = int(fixed_price)
                disc_per_unit = max(li.unit_price - fp, 0)
            elif bps is not None:
                bps_int: int = int(bps)
                disc_per_unit = _round_amount(li.unit_price * (bps_int / 10000.0), mode=rounding)
            else:
                # secara logika tidak akan terjadi kalau kamu tetap pakai assert XOR,
                # tapi kita tambahkan guard supaya Pylance dan runtime sama-sama aman.
                raise ValueError("Either 'fixed_price' or 'bps' must be provided for PWP")


            line_discount = disc_per_unit * apply_units
            applied_units = apply_units
            remaining_to_apply -= apply_units

        out.append({
            "sku": li.sku,
            "qty": li.qty,
            "unit_price": li.unit_price,
            "applied_reward_units": applied_units if li.sku == reward_sku else 0,
            "line_discount": line_discount
        })
        running_total += line_discount

    meta = {
        "mechanism": "PWP",
        "trigger_sku": trigger_sku,
        "trigger_qty": trigger_qty,
        "reward_sku": reward_sku,
        "reward_per_trigger": reward_per_trigger,
        "groups": groups,
        "desired_reward_units": desired_reward_units,
        "reward_units_from_invoice": reward_units_from_invoice,
        "mode": ("fixed_price" if fixed_price is not None else "percent"),
        "fixed_price": fixed_price,
        "bps": bps,
        "rounding": rounding,
        "max_groups": max_groups,
        "cap_total": cap_total,
        "scaled": False
    }

    # 4) cap_total → scaling proporsional (pola sama spt buy_x_get_y)
    if cap_total is not None and running_total > cap_total:
        scale = cap_total / running_total if running_total > 0 else 0
        scaled_total = 0
        for rec in out:
            scaled = _round_amount(rec["line_discount"] * scale, mode="nearest")
            rec["line_discount_scaled"] = scaled
            scaled_total += scaled
        meta["scaled"] = True
        return DiscountResult(total_discount=scaled_total, per_item=out, meta=meta)

    return DiscountResult(total_discount=running_total, per_item=out, meta=meta)

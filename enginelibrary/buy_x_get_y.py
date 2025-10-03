from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import math

@dataclass
class LineItem:
    sku: str
    unit_price: int
    qty: int

@dataclass
class DiscountResult:
    total_discount: int
    per_item: List[Dict[str, Any]]
    meta: Dict[str, Any]

def _round_amount(x: float, mode: str = "nearest") -> int:
    if mode in ("down", "floor"):
        return math.floor(x)
    if mode in ("up", "ceil"):
        return math.ceil(x)
    return int(x + 0.5) if x >= 0 else int(x - 0.5)

def apply_buy_x_get_y(
    items: List[LineItem],
    *,  # keyword-only
    trigger_sku: str,
    trigger_qty: int,
    reward_sku: str,
    reward_qty: int,
    reward_type: str = "free",          # "free" | "percent" | "amount"
    bps: Optional[int] = None,          # percent case
    amount: Optional[int] = None,       # amount case (per unit)
    rounding: str = "nearest",
    max_groups: Optional[int] = None,
    cap_total: Optional[int] = None,

    # Opsi saat reward tidak ada / kurang di invoice:
    auto_add_reward: bool = False,              # A) tambahkan baris reward gratis (hanya untuk reward_type="free")
    reward_as_credit_if_missing: bool = False,  # B) konversi ke basket credit (alokasi potongan)
    reward_price: Optional[int] = None          # perlu saat menghitung nilai kredit/percent pada reward yg hilang
) -> DiscountResult:
    """
    Buy X (trigger_sku, trigger_qty) get Y (reward_sku, reward_qty).
    - Kelipatan: groups = floor(total_trigger / trigger_qty).
    - desired_reward_units = groups * reward_qty.
    - reward_units_from_invoice = min(desired, qty reward di invoice).
    - missing_units = desired - reward_units_from_invoice.

    Perilaku jika reward kurang/hilang:
      A) auto_add_reward=True & reward_type='free'  -> meta['added_lines'] ditambah (unit_price=0; tidak mengubah total_discount)
      B) reward_as_credit_if_missing=True           -> total_discount ditambah sebesar nilai kredit dan dialokasikan proporsional ke line.
    """
    # total trigger & reward di subset items (engine sudah memberi subset eligible)
    total_trigger_units = sum(li.qty for li in items if li.sku == trigger_sku)
    total_reward_units  = sum(li.qty for li in items if li.sku == reward_sku)

    groups = total_trigger_units // max(1, int(trigger_qty))
    if max_groups is not None:
        groups = min(groups, int(max_groups))

    desired_reward_units = groups * int(reward_qty)
    reward_units_from_invoice = min(total_reward_units, desired_reward_units)
    missing_units = max(0, desired_reward_units - reward_units_from_invoice)

    # Diskon pada reward yg ADA di invoice
    out: List[Dict[str, Any]] = []
    running_total = 0
    remaining_reward_units = reward_units_from_invoice

    for li in items:
        line_disc = 0
        applied_units = 0
        if li.sku == reward_sku and remaining_reward_units > 0:
            apply_units = min(li.qty, remaining_reward_units)
            if reward_type == "free":
                disc_per_unit = li.unit_price
            elif reward_type == "percent":
                if bps is None:
                    raise ValueError("bps wajib untuk reward_type='percent'")
                disc_per_unit = _round_amount(li.unit_price * (bps / 10000.0), rounding)
            elif reward_type == "amount":
                if amount is None:
                    raise ValueError("amount wajib untuk reward_type='amount'")
                disc_per_unit = min(int(amount), li.unit_price)
            else:
                raise ValueError("reward_type harus 'free' | 'percent' | 'amount'")

            line_disc = disc_per_unit * apply_units
            applied_units = apply_units
            remaining_reward_units -= apply_units

        out.append({
            "sku": li.sku,
            "qty": li.qty,
            "unit_price": li.unit_price,
            "applied_reward_units": applied_units,
            "line_discount": line_disc
        })
        running_total += line_disc

    meta: Dict[str, Any] = {
        "trigger_sku": trigger_sku,
        "trigger_qty": trigger_qty,
        "reward_sku": reward_sku,
        "reward_qty": reward_qty,
        "groups": groups,
        "reward_units_from_invoice": reward_units_from_invoice,
        "reward_units_missing": missing_units,
        "reward_type": reward_type,
        "bps": bps,
        "amount": amount,
        "rounding": rounding,
        "cap_total": cap_total,
        "scaled": False,
        "added_lines": [],           # hanya di-isi untuk opsi A
        "credit_allocated": False,   # True kalau opsi B dipakai
        "credit_amount": 0
    }

    # Handle kekurangan reward
    if missing_units > 0:
        if auto_add_reward:
            if reward_type != "free":
                raise ValueError("auto_add_reward hanya untuk reward_type='free'.")
            # Tambahkan baris reward gratis. Tidak ada tambahan diskon (unit_price=0).
            meta["added_lines"].append({
                "sku": reward_sku,
                "qty": missing_units,
                "unit_price": 0
            })
            # running_total tidak berubah

        elif reward_as_credit_if_missing:
            # Hitung nilai kredit per unit yang hilang
            if reward_type == "free":
                if reward_price is None:
                    raise ValueError("reward_price wajib untuk kredit saat reward_type='free' & reward hilang.")
                per_unit_value = int(reward_price)
            elif reward_type == "percent":
                if reward_price is None or bps is None:
                    raise ValueError("reward_price & bps wajib untuk kredit saat reward_type='percent' & reward hilang.")
                per_unit_value = _round_amount(int(reward_price) * (bps / 10000.0), rounding)
            elif reward_type == "amount":
                if amount is None:
                    raise ValueError("amount wajib untuk kredit saat reward_type='amount'.")
                per_unit_value = int(amount)
            else:
                raise ValueError("reward_type tidak valid.")

            credit_total = per_unit_value * missing_units
            meta["credit_allocated"] = True
            meta["credit_amount"] = credit_total

            # Alokasikan kredit proporsional ke subtotal line pada subset items
            subtotals = [li.unit_price * li.qty for li in items]
            base = sum(subtotals)
            if base <= 0:
                out[0]["line_discount"] += credit_total
                running_total += credit_total
            else:
                allocated = 0
                for idx, rec in enumerate(out):
                    if idx == len(out) - 1:
                        share = credit_total - allocated
                    else:
                        share = _round_amount(credit_total * (subtotals[idx] / base), rounding)
                        allocated += share
                    rec["line_discount"] += share
                    running_total += share

    # cap_total scaling (proporsional)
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

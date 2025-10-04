
import json
from copy import deepcopy
from typing import List, Dict, Any, Tuple, Set, Optional

from enginelibrary.percent_off import LineItem as L_PO, apply_percent_off
from enginelibrary.amount_off import LineItem as L_AO, apply_amount_off
from enginelibrary.nth_percent_off import LineItem as L_NP, apply_nth_percent_off
from enginelibrary.nth_item_fixed_price import LineItem as L_NF, apply_nth_fixed_price
from enginelibrary.mix_match_cheapest_free import LineItem as L_MMF, apply_mix_match_cheapest_free
from enginelibrary.mix_match_cheapest_percent import LineItem as L_MMP, apply_mix_match_cheapest_percent
from enginelibrary.any_n_for_fixed_price import LineItem as L_AN, apply_any_n_for_fixed_price
from enginelibrary.fixed_bundle_price import LineItem as L_FB, BundleDef, apply_fixed_bundle_price
from enginelibrary.buy_x_get_y import LineItem as L_BXGY, apply_buy_x_get_y
from enginelibrary.pwp import LineItem as L_PWP, apply_pwp
from enginelibrary.mix_match_buy_n_get_m_free import LineItem as L_BNGMF, apply_buy_n_get_m_free


# -------- config normalizer (campaigns[] -> promotions[]) --------
def _merge_elig(parent: Optional[Dict[str, Any]], child: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not parent and not child:
        return None
    parent = parent or {}
    child = child or {}
    out = dict(parent)
    for k in ("skus", "categories"):
        p = set(parent.get(k) or [])
        c = set(child.get(k) or [])
        v = list(p.union(c))
        if v: out[k] = v
        elif k in out: out.pop(k, None)
    for k in ("mode", "min_basket", "min_basket_scope"):
        if k in child: out[k] = child[k]
    return out or None

def normalize_promo_config(cfg: Dict[str, Any]) -> Dict[str, Any]:
    if isinstance(cfg, dict) and "promotions" in cfg and isinstance(cfg["promotions"], list):
        return cfg
    if not isinstance(cfg, dict) or "campaigns" not in cfg:
        raise ValueError("Config harus punya 'campaigns' atau 'promotions'.")
    eval_mode = cfg.get("evaluation_mode", "sequential")
    flattened: List[Dict[str, Any]] = []
    for camp in cfg.get("campaigns", []):
        cid = camp["id"]
        c_mode = camp.get("mode", eval_mode)
        c_elig = camp.get("eligibility")
        c_allow = camp.get("allow_with") or []
        c_block = camp.get("block_with") or []
        c_prio  = int(camp.get("priority", 100))
        for mech in camp.get("mechanisms", []):
            promo = {
                "id": mech["id"],
                "type": mech["type"],
                "campaign_id": cid,
                "campaign_mode": mech.get("campaign_mode", c_mode),
                "params": mech.get("params", {}),
                "priority": int(mech.get("priority", c_prio)),
                "allow_with": list(set(c_allow + (mech.get("allow_with") or []))) or None,
                "block_with": list(set(c_block + (mech.get("block_with") or []))) or None,
                "eligibility": _merge_elig(c_elig, mech.get("eligibility")),
            }
            flattened.append(promo)
    return {"evaluation_mode": eval_mode, "promotions": flattened}

# -------- helpers --------
def _make_lineitems(items: List[Dict[str, Any]], LineCls):
    return [LineCls(sku=i["sku"], unit_price=int(i["unit_price"]), qty=int(i["qty"])) for i in items]

def _apply_one_promo(inv_items: List[Dict[str, Any]], promo: Dict[str, Any]):
    ptype = promo["type"]; params = promo.get("params", {})
    if ptype == "percent_off":
        return apply_percent_off(_make_lineitems(inv_items, L_PO), **params)
    if ptype == "amount_off":
        return apply_amount_off(_make_lineitems(inv_items, L_AO), **params)
    if ptype == "nth_percent_off":
        return apply_nth_percent_off(_make_lineitems(inv_items, L_NP), **params)
    if ptype == "nth_item_fixed_price":
        return apply_nth_fixed_price(_make_lineitems(inv_items, L_NF), **params)
    if ptype == "mix_match_cheapest_free":
        return apply_mix_match_cheapest_free(_make_lineitems(inv_items, L_MMF), **params)
    if ptype == "mix_match_cheapest_percent":
        return apply_mix_match_cheapest_percent(_make_lineitems(inv_items, L_MMP), **params)
    if ptype == "any_n_for_fixed_price":
        return apply_any_n_for_fixed_price(_make_lineitems(inv_items, L_AN), **params)
    if ptype == "buy_x_get_y":
        return apply_buy_x_get_y(_make_lineitems(inv_items, L_BXGY), **params)
    if ptype == "pwp":
        return apply_pwp(_make_lineitems(inv_items, L_PWP), **params)
    if ptype == "buy_n_get_m_free":  # Mix & Match, cheapest
        return apply_buy_n_get_m_free(
        _make_lineitems(inv_items, L_BNGMF),
        n=int(params["n"]),
        m=int(params["m"]),
        eligible_skus=params.get("eligible_skus"),
        cap_total=params.get("cap_total"),
        max_groups=params.get("max_groups"),
    )
    if ptype == "fixed_bundle_price":
        lis = _make_lineitems(inv_items, L_FB)
        bundles = [
            BundleDef(
                name=b["name"],
                components=[(sku, int(req)) for sku, req in b["components"]],
                fixed_price=int(b["fixed_price"])
            ) for b in promo["params"]["bundles"]
        ]
        kw = {k:v for k,v in params.items() if k != "bundles"}
        return apply_fixed_bundle_price(lis, bundles=bundles, **kw)
    raise ValueError(f"Unknown promo type: {ptype}")

def _apply_discount_back(inv_items: List[Dict[str, Any]], per_item_res: Dict[str, Any], index_map: List[int]):
    out = deepcopy(inv_items)
    for local_idx, rec in enumerate(per_item_res["per_item"]):
        global_idx = index_map[local_idx]
        prev = out[global_idx].get("discount", 0)
        add = int(rec.get("line_discount_scaled", rec.get("line_discount", 0)))
        out[global_idx]["discount"] = int(prev + add)
    return out

def _gross(items: List[Dict[str, Any]]):
    return sum(int(i["unit_price"])*int(i["qty"]) for i in items)

# -------- eligibility --------
def _filter_indexes(items: List[Dict[str, Any]], eligibility: Dict[str, Any]) -> List[int]:
    mode = eligibility.get("mode", "or")
    skus = set(eligibility.get("skus") or [])
    cats = set(eligibility.get("categories") or eligibility.get("category") or [])
    idxs = []
    for idx, it in enumerate(items):
        conds = []
        if skus: conds.append(it.get("sku") in skus)
        if cats: conds.append(it.get("category") in cats)
        ok = True if not conds else (any(conds) if mode == "or" else all(conds))
        if ok: idxs.append(idx)
    return idxs

def _compute_eligible_indexes(items: List[Dict[str, Any]], eligibility: Optional[Dict[str, Any]]) -> List[int]:
    if not eligibility: return list(range(len(items)))
    min_basket = eligibility.get("min_basket")
    scope = eligibility.get("min_basket_scope", "basket")
    if min_basket is not None:
        if scope == "eligible_only":
            tmp = _filter_indexes(items, eligibility)
            amount = _gross([items[i] for i in tmp])
        else:
            amount = _gross(items)
        if amount < int(min_basket): return []
    return _filter_indexes(items, eligibility)

# -------- compatibility & priority --------
def _keyset(promo: Dict[str, Any]) -> Set[str]:
    return {promo.get("id", ""), promo.get("type", "")}

def _is_compatible(candidate: Dict[str, Any], applied: List[Dict[str, Any]]) -> Tuple[bool, Optional[str]]:
    cand_block = set(candidate.get("block_with") or [])
    cand_allow = set(candidate.get("allow_with") or [])
    applied_keys = set().union(*[_keyset(a) for a in applied]) if applied else set()
    if cand_block and (applied_keys & cand_block): return False, "blocked_by_candidate_rule"
    for a in applied:
        a_block = set(a.get("block_with") or [])
        if a_block and (_keyset(candidate) & a_block): return False, f"blocked_by_{a.get('id','applied')}"
    if cand_allow and applied and not (applied_keys & cand_allow): return False, "no_required_allow_match"
    return True, None

def _sorted_promos_by_priority(promos: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    ordered = sorted(enumerate(promos), key=lambda t: (int(t[1].get("priority", 100)), t[0]))
    return [p for _, p in ordered]

# -------- apply promo with eligibility --------
def _apply_promo_with_eligibility(working_items: List[Dict[str, Any]], promo: Dict[str, Any]):
    eligibility = promo.get("eligibility")
    idxs = _compute_eligible_indexes(working_items, eligibility)
    if not idxs:
        return {"applied": False, "skipped_reason": "ineligible",
                "result": {"total_discount": 0, "per_item": [], "meta": {"eligible_indexes": []}},
                "final_items": working_items}
    subset = [working_items[i] for i in idxs]
    res = _apply_one_promo(subset, promo)
    mapped_items = _apply_discount_back(working_items, {"per_item": res.per_item}, idxs)
    
    # Handle auto-add reward lines from library (e.g., buy_x_get_y)
    try:
        added = res.meta.get("added_lines") if hasattr(res, "meta") else None
    except Exception:
        added = None
    if added:
        for add in added:
            # free item: unit_price=0; tidak mempengaruhi gross atau total_discount
            mapped_items.append({
                "sku": add.get("sku"),
                "unit_price": int(add.get("unit_price", 0)),
                "qty": int(add.get("qty", 0))
            })

    return {"applied": True, "skipped_reason": None,
            "result": {"total_discount": res.total_discount, "per_item": res.per_item, "meta": res.meta | {"eligible_indexes": idxs}},
            "final_items": mapped_items}

# -------- campaign execution --------
def _group_by_campaign(promos):
    groups = {}
    for p in promos:
        cid = p.get("campaign_id", p["id"])
        if cid not in groups:
            groups[cid] = {"campaign_id": cid, "promos": [], "campaign_mode": p.get("campaign_mode")}
        if p.get("campaign_mode") and not groups[cid]["campaign_mode"]:
            groups[cid]["campaign_mode"] = p["campaign_mode"]
        groups[cid]["promos"].append(p)
    return list(groups.values())

def _run_campaign_sequential(items, campaign):
    order = _sorted_promos_by_priority(campaign["promos"])
    working = deepcopy(items); results = []; applied_promos = []
    for promo in order:
        ok, reason = _is_compatible(promo, applied_promos)
        if not ok:
            results.append({"promo_id": promo["id"], "type": promo["type"], "skipped": True, "skip_reason": reason})
            continue
        r = _apply_promo_with_eligibility(working, promo)
        rec = {"promo_id": promo["id"], "type": promo["type"], "skipped": not r["applied"],
               "skip_reason": r["skipped_reason"], "result": r["result"]}
        results.append(rec)
        if r["applied"]: applied_promos.append(promo)
        working = deepcopy(r["final_items"])
    return {"campaign_id": campaign["campaign_id"], "campaign_mode": "sequential",
            "promos": results, "final_items": working}

def _run_campaign_best_of(items, campaign):
    best = None; results = []
    for promo in campaign["promos"]:
        r = _apply_promo_with_eligibility(items, promo)
        rec = {"promo_id": promo["id"], "type": promo["type"], "skipped": not r["applied"],
               "skip_reason": r["skipped_reason"], "result": r["result"]}
        results.append(rec)
        if r["applied"]:
            if (best is None) or (r["result"]["total_discount"] > best["result"]["total_discount"]):
                best = rec
    if best is None:
        working = items; chosen = []
    else:
        working = _apply_discount_back(items, {"per_item": best["result"]["per_item"]},
                                       best["result"]["meta"]["eligible_indexes"])
        chosen = [best]
    return {"campaign_id": campaign["campaign_id"], "campaign_mode": "best_of",
            "promos": chosen if chosen else results, "final_items": working}

# -------- public API --------
def run_engine(invoice_json_path="data_invoice.json", promo_json_path="promo_params.json"):
    invoice = json.load(open(invoice_json_path, "r", encoding="utf-8"))
    raw_cfg = json.load(open(promo_json_path, "r", encoding="utf-8"))
    promo_cfg = normalize_promo_config(raw_cfg)

    items = deepcopy(invoice["items"])
    evaluation_mode = promo_cfg.get("evaluation_mode", "sequential")
    campaigns = _group_by_campaign(promo_cfg.get("promotions", []))

    campaign_outputs = []; working_items = deepcopy(items)
    for camp in campaigns:
        mode = camp.get("campaign_mode") or evaluation_mode
        if mode == "sequential":
            out = _run_campaign_sequential(working_items, camp)
        elif mode in ("best_of", "parallel"):
            out = _run_campaign_best_of(working_items, camp)
        else:
            raise ValueError("campaign_mode harus 'sequential' atau 'best_of'/'parallel'.")
        campaign_outputs.append(out); working_items = deepcopy(out["final_items"])

    gross_amount = _gross(items)
    total_discount = sum(li.get("discount", 0) for li in working_items)
    net_amount = gross_amount - total_discount

    return {
        "invoice_id": invoice.get("invoice_id"),
        "currency": invoice.get("currency", "IDR"),
        "evaluation_mode_global": evaluation_mode,
        "campaign_results": campaign_outputs,
        "summary": {"gross_amount": gross_amount, "total_discount": total_discount, "net_amount": net_amount},
        "final_items": working_items
    }

if __name__ == "__main__":
    out = run_engine()
    print(json.dumps(out, indent=2, ensure_ascii=False))

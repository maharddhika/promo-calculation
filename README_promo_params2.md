1. percent_off
Deskripsi singkat: Diskon persen untuk setiap baris item; dukung pembulatan & cap per item / total.
{
  "type": "percent_off",
  "params": {
    "bps": 1500,
    "rounding": "nearest",
    "cap_per_item": null,
    "cap_total": null
  }
}

--> bps: basis points (1500 = 15.00%).
--> rounding: "nearest" | "floor" | "ceil"
--> cap_per_item: maksimum diskon per baris (integer / null).
--> cap_total: maksimum diskon total (integer / null).

2. amount_off
Deskripsi singkat: Potongan nominal per unit; bisa batasi per item / total; cegah over-discount.
{
  "type": "amount_off",
  "params": {
    "amount": 1500,
    "cap_per_item": null,
    "cap_total": null,
    "allow_over_discount": false
  }
}
--> amount: potongan per unit.
--> allow_over_discount: jika false, potongan per baris tidak melebihi subtotal baris.
--> cap_per_item, cap_total: opsional.

3. nth_percent_off
Deskripsi singkat: Setiap blok n unit, 1 unit dapat diskon bps.
{
  "type": "nth_percent_off",
  "params": {
    "n": 2,
    "bps": 5000,
    "rounding": "nearest",
    "cap_per_item": null,
    "cap_total": null
  }
}
--> n ≥ 1; contoh “2nd at 50%” → n=2, bps=5000.
--> rounding, cap_per_item, cap_total: opsional.

4. nth_item_fixed_price
Deskripsi singkat: Setiap blok n unit, 1 unit berharga fixed_price.
{
  "type": "nth_item_fixed_price",
  "params": {
    "n": 2,
    "fixed_price": 1000,
    "cap_per_item": null,
    "cap_total": null
  }
}

5. buy_x_get_y
Deskripsi singkat: Beli X (SKU/qty) dapat Y (SKU/qty) dengan tipe reward: free/percent/amount.
Mendukung kelipatan, cap_total, dan perilaku saat reward tidak ada di invoice (auto-add atau kredit).
{
  "type": "buy_x_get_y",
  "params": {
    "trigger_sku": "A",
    "trigger_qty": 2,
    "reward_sku": "B",
    "reward_qty": 1,
    "reward_type": "free",               // "free" | "percent" | "amount"
    "bps": null,                         // wajib jika reward_type="percent"
    "amount": null,                      // wajib jika reward_type="amount"
    "rounding": "nearest",
    "max_groups": null,                  // batasi kelipatan
    "cap_total": null,

    "auto_add_reward": false,            // hanya utk reward_type="free"
    "reward_as_credit_if_missing": false,
    "reward_price": null                 // dibutuhkan untuk kredit saat reward hilang
  }
}
--> Kelipatan: groups = floor(total_trigger/trigger_qty) → desired_reward = groups*reward_qty.
--> reward_type="free"|"percent"|"amount"; jika "percent" perlu bps, jika "amount" perlu amount.
--> Jika reward kurang/hilang:
--> auto_add_reward=true → tambahkan baris reward harga 0 (khusus free).
--> reward_as_credit_if_missing=true → konversi jadi basket credit (butuh reward_price dan parameter terkait).
--> cap_total melakukan scaling proporsional jika terlampaui.

6. any_n_for_fixed_price
Deskripsi singkat: Ambil bebas n unit (dari daftar SKU eligible), total harganya menjadi fixed_price per grup.
{
  "type": "any_n_for_fixed_price",
  "params": {
    "n": 3,
    "fixed_price": 25000,
    "eligible_skus": ["A","B","C"],
    "cap_total": null,
    "max_groups": null
  }
}
--> Unit diurutkan dari harga tertinggi untuk memaksimalkan manfaat; diskon dialokasikan proporsional per baris.
--> eligible_skus: jika null, semua SKU ikut; jika list, hanya SKU tersebut.
--> cap_total, max_groups: opsional.

7. mix_match_cheapest_free
Deskripsi singkat: Setiap grup n unit eligible, unit termurah gratis.
{
  "type": "mix_match_cheapest_free",
  "params": {
    "n": 2,
    "eligible_skus": ["A","B","C"],
    "cap_total": null,
    "max_groups": null
  }
}
--> n ≥ 2; pemilihan unit diurutkan desc; tiap grup, harga termurah jadi diskon penuh; dukung cap & max_groups.

8. mix_match_cheapest_percent
Deskripsi singkat: Setiap grup n unit eligible, unit termurah mendapat diskon bps.
{
  "type": "mix_match_cheapest_percent",
  "params": {
    "n": 3,
    "bps": 3000,
    "eligible_skus": ["A","B","C"],
    "cap_total": null,
    "max_groups": null,
    "rounding": "nearest"
  }
}
--> Diskon per grup = round(cheapest_price * bps/10000) dan dialokasikan penuh ke baris unit termurah.
--> Dukung rounding, cap_total, max_groups.

9. fixed_bundle_price
Deskripsi singkat: Harga tetap untuk paket berisi beberapa komponen SKU+qty; diskon dialokasikan proporsional.
{
  "type": "fixed_bundle_price",
  "params": {
    "bundles": [
      {
        "name": "Paket A+B",
        "components": [
          { "sku": "A", "qty": 1 },
          { "sku": "B", "qty": 1 }
        ],
        "fixed_price": 12000
      }
    ],
    "cap_total": null,
    "max_bundles_per_def": null
  }
}
--> Setiap BundleDef memiliki name, daftar components (sku & required_qty), dan fixed_price.
--> Engine menghitung berapa bundle yang bisa terbentuk dari stok invoice, lalu alokasikan diskon proporsional per komponen; mendukung cap_total & max_bundles_per_def.


Tips Validasi & Satuan

Persentase: bps (10000 = 100%).
null = parameter tidak diaktifkan.
Untuk mekanisme dengan eligible_skus, pastikan SKU di invoice sesuai agar ikut perhitungan.

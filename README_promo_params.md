# 📘 Guide: Menyusun `promo_params.json` untuk Promo Engine

## 🎯 Tujuan
File `promo_params.json` menyimpan **parameter setiap mekanisme promo** yang akan dieksekusi oleh engine.  
Setiap objek promo memiliki `type`, `params`, serta metadata opsional seperti `id` dan `name`.

Format dasar:
```json
[
  {
    "id": "PROMO001",
    "name": "Nama Promo",
    "type": "<mechanism_type>",
    "params": { /* parameter sesuai tipe mekanisme */ }
  }
]
```

---

## 🧩 Daftar Mekanisme dan Contoh Konfigurasi

### 1️⃣ Percent Off
Diskon persentase untuk setiap item.

```json
{
  "type": "percent_off",
  "params": {
    "bps": 1500,
    "rounding": "nearest",
    "cap_per_item": null,
    "cap_total": null
  }
}
```
**Penjelasan:**
- `bps`: basis points (1500 = 15%).  
- `rounding`: "nearest" | "floor" | "ceil".  
- `cap_per_item`: batas diskon per item.  
- `cap_total`: batas diskon total.

---

### 2️⃣ Amount Off
Potongan nominal tetap per unit.

```json
{
  "type": "amount_off",
  "params": {
    "amount": 1500,
    "cap_per_item": null,
    "cap_total": null,
    "allow_over_discount": false
  }
}
```
**Penjelasan:**
- `amount`: potongan per unit.  
- `allow_over_discount`: jika false, diskon tidak boleh melebihi harga item.  
- `cap_per_item`, `cap_total`: opsional.

---

### 3️⃣ Nth Percent Off
Setiap blok `n` unit, 1 unit mendapat diskon persentase.

```json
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
```
**Penjelasan:**
- `n`: setiap `n` unit, satu mendapat diskon.  
- `bps`: persen diskon (5000 = 50%).

---

### 4️⃣ Nth Item Fixed Price
Setiap blok `n` unit, 1 unit dijual dengan harga tetap.

```json
{
  "type": "nth_item_fixed_price",
  "params": {
    "n": 2,
    "fixed_price": 1000,
    "cap_per_item": null,
    "cap_total": null
  }
}
```
**Penjelasan:**
- `n`: setiap n unit.  
- `fixed_price`: harga tetap untuk 1 unit dalam blok.

---

### 5️⃣ Buy X Get Y
Beli X SKU, dapat Y SKU gratis atau diskon.

```json
{
  "type": "buy_x_get_y",
  "params": {
    "trigger_sku": "A",
    "trigger_qty": 2,
    "reward_sku": "B",
    "reward_qty": 1,
    "reward_type": "free",
    "bps": null,
    "amount": null,
    "rounding": "nearest",
    "max_groups": null,
    "cap_total": null,
    "auto_add_reward": false,
    "reward_as_credit_if_missing": false,
    "reward_price": null
  }
}
```
**Penjelasan:**
- `trigger_sku`, `trigger_qty`: SKU pemicu promo.
- `reward_sku`, `reward_qty`: SKU hadiah.
- `reward_type`: jenis reward ("free", "percent", atau "amount").
- Jika `reward_type`="percent", wajib isi `bps`; jika "amount", wajib isi `amount`.
- Jika reward tidak ada di invoice:
  - `auto_add_reward`: tambahkan baris hadiah (hanya jika free).
  - `reward_as_credit_if_missing`: jadikan kredit diskon ke basket.
- `cap_total`: batas diskon total.

---

### 6️⃣ Any N for Fixed Price
Beli N item apa saja dari SKU tertentu dengan harga tetap per grup.

```json
{
  "type": "any_n_for_fixed_price",
  "params": {
    "n": 3,
    "fixed_price": 25000,
    "eligible_skus": ["A", "B", "C"],
    "cap_total": null,
    "max_groups": null
  }
}
```
**Penjelasan:**
- `n`: jumlah unit per grup.  
- `fixed_price`: harga total grup.  
- `eligible_skus`: SKU yang ikut promo.  
- `cap_total`, `max_groups`: opsional.

---

### 7️⃣ Mix & Match – Cheapest Free
Dari setiap grup `n` unit, unit termurah gratis.

```json
{
  "type": "mix_match_cheapest_free",
  "params": {
    "n": 2,
    "eligible_skus": ["A", "B", "C"],
    "cap_total": null,
    "max_groups": null
  }
}
```
**Penjelasan:**
- `n`: ukuran grup (≥2).  
- `eligible_skus`: SKU yang berpartisipasi.  
- `cap_total`, `max_groups`: opsional.

---

### 8️⃣ Mix & Match – Cheapest Percent Off
Dari setiap grup `n` unit, unit termurah diskon sekian persen.

```json
{
  "type": "mix_match_cheapest_percent",
  "params": {
    "n": 3,
    "bps": 3000,
    "eligible_skus": ["A", "B", "C"],
    "cap_total": null,
    "max_groups": null,
    "rounding": "nearest"
  }
}
```
**Penjelasan:**
- `bps`: persen diskon (3000 = 30%).  
- Diskon diterapkan hanya ke unit termurah di grup.

---

### 9️⃣ Fixed Bundle Price
Gabungan SKU dijual dengan harga tetap.

```json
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
```
**Penjelasan:**
- `bundles`: daftar paket; setiap paket berisi `name`, daftar `components` (sku & qty), dan `fixed_price`.  
- Engine akan membagi diskon proporsional ke tiap komponen.  
- `cap_total`, `max_bundles_per_def`: opsional.

---

## 📄 Contoh File Lengkap
File contoh berisi semua mekanisme tersedia di:
📦 [promo_params.json](sandbox:/mnt/data/promo_params.json)

---

## ✅ Tips Validasi
- Harga dan jumlah harus integer.  
- Persentase gunakan basis points (bps).  
- `null` = parameter tidak diaktifkan.  
- Pastikan `eligible_skus` sesuai dengan SKU di `data_invoice.json`.  
- Gunakan `id` unik untuk setiap promo.  
- File dapat berisi banyak promo (array).

---

Dengan format ini, `promo_params.json` siap digunakan di seluruh mekanisme promo engine.

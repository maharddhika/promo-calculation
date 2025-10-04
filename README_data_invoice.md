# 📘 Guide: Menyusun `data_invoice.json` untuk Promo Engine

## 🎯 Tujuan
`data_invoice.json` adalah representasi isi keranjang/nota yang akan diproses oleh mekanisme promo.  
Formatnya sederhana dan konsisten dengan struktur `LineItem(sku, unit_price, qty)` yang dipakai semua fungsi engine.

---

## 🧱 1. Skema Minimal (wajib)
Setiap baris adalah sebuah item:

```json
[
  { "sku": "A", "unit_price": 10000, "qty": 2 }
]
```

**Aturan:**
- `sku`: string, case-sensitive (gunakan kode SKU sesuai sistem).
- `unit_price`: integer dalam satuan terkecil (mis. Rupiah per unit).
- `qty`: integer ≥ 1.

Engine hanya butuh 3 field ini. Field tambahan diabaikan dalam perhitungan.

---

## 🧩 2. Field Opsional (tidak wajib tapi berguna)
Bisa menambahkan untuk audit/UX:

```json
[
  {
    "sku": "A",
    "name": "Air Mineral 600ml",
    "unit_price": 5000,
    "qty": 3,
    "category": "Beverage",
    "uom": "pcs",
    "meta": { "brand": "XYZ" }
  }
]
```

---

## ⚙️ 3. Praktik Terbaik
- `unit_price`: harga per unit, **belum diskon promo**.
- `qty`: positif (>=1).
- SKU duplikat boleh dipisah (harga beda) atau digabung (jika harga sama).
- Gunakan integer Rupiah, tanpa titik/koma.
- Gunakan snake_case di nama field.

---

## 🧾 4. Contoh Sesuai Mekanisme

### a) Percent / Amount Off
```json
[
  { "sku": "A", "unit_price": 10000, "qty": 2 },
  { "sku": "B", "unit_price": 8000, "qty": 1 }
]
```

### b) Nth Percent / Fixed Price
```json
[
  { "sku": "A", "unit_price": 10000, "qty": 5 }
]
```

### c) Buy X Get Y
```json
[
  { "sku": "A", "unit_price": 10000, "qty": 4 },
  { "sku": "B", "unit_price": 5000,  "qty": 1 }
]
```

### d) Any N For Fixed Price
```json
[
  { "sku": "A", "unit_price": 12000, "qty": 1 },
  { "sku": "B", "unit_price": 10000, "qty": 1 },
  { "sku": "C", "unit_price": 9000,  "qty": 1 }
]
```

### e) Mix & Match (Cheapest Free / Percent)
```json
[
  { "sku": "A", "unit_price": 15000, "qty": 1 },
  { "sku": "B", "unit_price": 12000, "qty": 1 },
  { "sku": "C", "unit_price": 8000,  "qty": 1 }
]
```

### f) Fixed Bundle Price
```json
[
  { "sku": "A", "unit_price": 10000, "qty": 2 },
  { "sku": "B", "unit_price": 8000,  "qty": 2 },
  { "sku": "C", "unit_price": 6000,  "qty": 1 }
]
```

---

## 🚫 5. Anti-Pattern (hindari)
❌ `unit_price` float/desimal  
❌ `qty` nol atau negatif  
❌ `unit_price` berisi total harga baris  
❌ SKU reward tidak ada padahal ingin diskon langsung

---

## 🧩 6. Template Siap Pakai
```json
[
  { "sku": "A", "unit_price": 10000, "qty": 2, "name": "Produk A" },
  { "sku": "B", "unit_price": 8000,  "qty": 1, "name": "Produk B" },
  { "sku": "C", "unit_price": 5000,  "qty": 3, "name": "Produk C" }
]
```

---

## ✅ 7. Checklist Validasi Cepat
- [ ] `sku`, `unit_price` (integer), `qty` (≥1) valid  
- [ ] Nominal Rupiah tanpa desimal  
- [ ] Item trigger/reward sesuai kebutuhan promo ada di invoice  
- [ ] SKU eligible sudah sesuai daftar promo  
- [ ] SKU duplikat digabung hanya jika `unit_price` sama

---

Dengan struktur ini, `data_invoice.json` siap dipakai langsung oleh semua mekanisme dalam engine promo-calculation.

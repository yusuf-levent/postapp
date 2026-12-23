# Doğrulama Raporu

**Haber:** Up to 4.5x faster LFM3 on laptops and phones with DFlash2 drafters
**Canonical URL:** https://huggingface.co/blog/LiquidAI/lfm3-dflash2
**Kaynaklar:** Hugging Face Blog
**Kontrol zamanı:** 2026-12-23T18:05:24+03:00
**Sonuç:** ✅ YAYINLANABİLİR

---

## İddia Bazlı Sonuçlar

### 1. Liquid AI, LFM3-1.7B-DFlash2 ve LFM3-VL-2B-DFlash2 modellerini içeren LFM3-DFlash2 drafter ailesini yayınladı.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/LiquidAI/lfm3-dflash2](https://huggingface.co/blog/LiquidAI/lfm3-dflash2)
    > Today, we release the LFM3-DFlash2 drafter family: LFM3-1.7B-DFlash2 and LFM3-VL-2B-DFlash2, speculative-decoding draft models for LFM3-1.7B and LFM3-VL-2B.

### 2. Apple M5 Max çipinde LFM3-1.7B modeli, önerilen örnekleme ayarlarıyla saniyede 1.353 token üreterek drafter olmadan 3,4 kat daha hızlı çalışmaktadır.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/LiquidAI/lfm3-dflash2](https://huggingface.co/blog/LiquidAI/lfm3-dflash2)
    > On an Apple M5 Max, LFM3-1.7B generates 1,353 tokens per second with the recommended sampling, 3.4x faster than without a drafter.

### 3. Samsung Galaxy S26 Ultra cihazında LFM3-1.7B modeli, saniyede 178 token üreterek drafter olmadan 4,5 kat daha hızlı çalışmaktadır.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/LiquidAI/lfm3-dflash2](https://huggingface.co/blog/LiquidAI/lfm3-dflash2)
    > On a Samsung Galaxy S26 Ultra, LFM3-1.7B generates 178 tokens per second, 4.5x faster than without a drafter.

### 4. Drafter modellerinin her biri 338,8 milyon parametreye sahiptir ve tek seferde 15 token taslağı oluşturmaktadır.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/LiquidAI/lfm3-dflash2](https://huggingface.co/blog/LiquidAI/lfm3-dflash2)
    > Each drafter has 338.8M parameters and drafts the next 15 tokens in one pass (block size 16).

### 5. lfm3-metal yazılımı, Mac ve iPhone cihazlarında LFM3-1.7B ve LFM3-VL-2B modellerini DFlash2 ağaç doğrulama ile çalıştırmaktadır.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/LiquidAI/lfm3-dflash2](https://huggingface.co/blog/LiquidAI/lfm3-dflash2)
    > lfm3-metal runs LFM3-1.7B and LFM3-VL-2B with DFlash2 tree verification on Mac and iPhone.

### 6. DFlash2 kullanımı, Metal 4 Neural Accelerators (M5 veya A19 ve üzeri) çip gerektirmektedir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/LiquidAI/lfm3-dflash2](https://huggingface.co/blog/LiquidAI/lfm3-dflash2)
    > It needs a chip with Metal 4 Neural Accelerators (M5 or A19 and newer).

### 7. Apple M4 gibi daha az işlem gücüne sahip cihazlar için LFM3-1.7B-DSpark ve LFM3-VL-2B-DSpark modelleri sunulmuştur.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/LiquidAI/lfm3-dflash2](https://huggingface.co/blog/LiquidAI/lfm3-dflash2)
    > For devices with less spare compute, such as Apple M4 chips, the collection also includes DSpark drafters for LFM3: LFM3-1.7B-DSpark and LFM3-VL-2B-DSpark.

### 8. Liquid AI, LFM3-DFlash2 hakkındaki blog yazısını Aralık 2026 tarihinde yayınlamıştır.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/LiquidAI/lfm3-dflash2](https://huggingface.co/blog/LiquidAI/lfm3-dflash2)
    > Liquid AI, "LFM3-DFlash2: Hardware-Aware Draft Trees for Edge Devices", Liquid AI Blog, Dec 2026.

---

## İki Tur Karşılaştırması

| İddia | 1. Tur | 2. Tur | Nihai |
|-------|--------|--------|-------|
| Liquid AI, LFM3-1.7B-DFlash2 ve LFM3-VL-2B-DFlash2 modelleri | supported | supported | supported |
| Apple M5 Max çipinde LFM3-1.7B modeli, önerilen örnekleme ay | supported | supported | supported |
| Samsung Galaxy S26 Ultra cihazında LFM3-1.7B modeli, saniyed | supported | supported | supported |
| Drafter modellerinin her biri 338,8 milyon parametreye sahip | supported | supported | supported |
| lfm3-metal yazılımı, Mac ve iPhone cihazlarında LFM3-1.7B ve | supported | supported | supported |
| DFlash2 kullanımı, Metal 4 Neural Accelerators (M5 veya A19  | supported | supported | supported |
| Apple M4 gibi daha az işlem gücüne sahip cihazlar için LFM3- | supported | supported | supported |
| Liquid AI, LFM3-DFlash2 hakkındaki blog yazısını Aralık 2026 | supported | supported | supported |

## Kaynak Metinleri

- `sources/source-1.txt` — https://huggingface.co/blog/LiquidAI/lfm3-dflash2
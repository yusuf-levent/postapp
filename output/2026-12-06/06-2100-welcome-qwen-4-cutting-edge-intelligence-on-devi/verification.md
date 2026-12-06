# Doğrulama Raporu

**Haber:** Welcome Qwen 4: Cutting-edge intelligence on-device
**Canonical URL:** https://huggingface.co/blog/qwen4
**Kaynaklar:** Hugging Face Blog
**Kontrol zamanı:** 2026-12-06T21:12:58+03:00
**Sonuç:** ✅ YAYINLANABİLİR

---

## İddia Bazlı Sonuçlar

### 1. Alibaba Qwen Ekibi tarafından geliştirilen Qwen4-35B-A3B modeli Hugging Face üzerinde yayınlanmıştır.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/qwen4](https://huggingface.co/blog/qwen4)
    > Qwen4-35B-A3B by the Alibaba Qwen Team is out on Hugging Face!

### 2. Model yaklaşık 35 milyar ana parametreye, token başına yaklaşık 3.8 milyar aktif parametreye ve katman başına yaklaşık 20.5 milyar N-gram Embedding parametresine (toplamda yaklaşık 56 milyar) sahiptir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/qwen4](https://huggingface.co/blog/qwen4)
    > It is a natively multimodal Mixture-of-Experts (MoE) model with ~35B main parameters and ~3.8B active parameters per token and ~20.5B Per-Layer N-gram Embedding (PLE) parameters (~56B total).

### 3. Model, metin, görsel ve video girdilerini native (yerel) olarak desteklemekte olup 1M token bağlam penceresine sahiptir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/qwen4](https://huggingface.co/blog/qwen4)
    > It supports native text, image, and video inputs, a 1M token context window, and is licensed under Apache-2.0.

### 4. Model, Apache-2.0 lisansı ile lisanslanmıştır.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/qwen4](https://huggingface.co/blog/qwen4)
    > It supports native text, image, and video inputs, a 1M token context window, and is licensed under Apache-2.0.

### 5. Llama.cpp desteği kapsamında Q4_K_M 4-bit, Q6_K 6-bit ve Q8_0 8-bit olmak üzere 3 farklı the Hub üzerinde yayınlanmıştır.
- **Karar:** ⚠️ `not_found`
- **Kanıt:** yok

### 6. Apple Silicon M5 üzerinde Q4 kuantizasyonu ile MTP (Multi-Token Prediction) kullanıldığında üretim hızı %22 artmıştır.
- **Karar:** ⚠️ `not_found`
- **Kanıt:** yok

### 7. vLLM testlerinde, tek bir istek saniyede yaklaşık 330 token üretirken, sunucu 64 eşzamanlı istek üzerinden saniyede yaklaşık 2,660 çıktı tokeni sürdürmüştür.
- **Karar:** ⚠️ `not_found`
- **Kanıt:** yok

### 8. SGLang testlerinde, tek bir istek saniyede yaklaşık 260 token üretirken, sunucu saniyede yaklaşık 2,180 çıktı tokeni sürdürmüştür.
- **Karar:** ⚠️ `not_found`
- **Kanıt:** yok

---

## İki Tur Karşılaştırması

| İddia | 1. Tur | 2. Tur | Nihai |
|-------|--------|--------|-------|
| Alibaba Qwen Ekibi tarafından geliştirilen Qwen4-35B-A3B mod | supported | supported | supported |
| Model yaklaşık 35 milyar ana parametreye, token başına yakla | supported | supported | supported |
| Model, metin, görsel ve video girdilerini native (yerel) ola | supported | supported | supported |
| Model, Apache-2.0 lisansı ile lisanslanmıştır. | supported | supported | supported |
| Llama.cpp desteği kapsamında Q4_K_M 4-bit, Q6_K 6-bit ve Q8_ | not_found | not_found | not_found |
| Apple Silicon M5 üzerinde Q4 kuantizasyonu ile MTP (Multi-To | not_found | not_found | not_found |
| vLLM testlerinde, tek bir istek saniyede yaklaşık 330 token  | not_found | not_found | not_found |
| SGLang testlerinde, tek bir istek saniyede yaklaşık 260 toke | not_found | not_found | not_found |

## Kaynak Metinleri

- `sources/source-1.txt` — https://huggingface.co/blog/qwen4
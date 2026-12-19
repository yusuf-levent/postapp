# Doğrulama Raporu

**Haber:** From better models to faster inference with Etched
**Canonical URL:** https://openai.com/index/faster-inference-with-etched
**Kaynaklar:** OpenAI News
**Kontrol zamanı:** 2026-12-19T09:02:58+03:00
**Sonuç:** ✅ YAYINLANABİLİR

---

## İddia Bazlı Sonuçlar

### 1. OpenAI ve Etched, OpenAI modellerinin Etched donanımı için otomatik olarak çıkarım yazılımı geliştirdiğini ve optimize ettiğini duyurdu.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://openai.com/index/faster-inference-with-etched](https://openai.com/index/faster-inference-with-etched)
    > OpenAI and Etched collaborated to demonstrate how our models can dramatically accelerate this process, automatically developing and optimizing inference software for an architecture absent from the models’ training data in a matter of hours.

### 2. OpenAI modelleri, Etched'in programlama modeli ve mimarisi dokümantasyonunu kullanarak 28 saat içinde Kimi-K3 Gated MLA çekirdeğini oluşturup roofline performansının %97'sine optimize etti.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://openai.com/index/faster-inference-with-etched](https://openai.com/index/faster-inference-with-etched)
    > Given documentation for Etched’s programming model and architecture, our models created a numerically accurate Kimi-K3 Gated MLA kernel and optimized it to 97% of roofline in 28 hours.

### 3. OpenAI modelleri, Kimi-K3-2.8T ve DeepSeek-V3.1 modellerinin Etched donanımı üzerindeki çıkarım performansını prefill ve decode aşamalarında iyileştirdi.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://openai.com/index/faster-inference-with-etched](https://openai.com/index/faster-inference-with-etched)
    > OpenAI models were also able to improve inference performance of already optimized models like Kimi-K3-2.8T and DeepSeek-V3.1 on Etched hardware, across both prefill and decode.

### 4. OpenAI modelleri, uzman mühendisler ve yapay zeka ajanları tarafından optimize edilmiş bir Kimi-K3 uygulamasının prefill verimliliğini 30 saat içinde çip başına %14,2 oranında artırdı.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://openai.com/index/faster-inference-with-etched](https://openai.com/index/faster-inference-with-etched)
    > Starting from a Kimi-K3 implementation already optimized by both expert kernel engineers and AI agents, our models increased prefill throughput per chip by 14.2% in 30 hours.

### 5. OpenAI modelleri tarafından optimize edilen Kimi-K3 sürümü, orijinaliyle karşılaştırıldığında 0,999'un üzerinde kosinüs benzerliği skoru elde etti.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://openai.com/index/faster-inference-with-etched](https://openai.com/index/faster-inference-with-etched)
    > The optimized version produced nearly identical outputs to the original, scoring above 0.999 on cosine similarity.

### 6. OpenAI, DeepSeek-V3.1 671B modeli için decode performansını C=1'de %27, C=16'da %49 ve C=256'da %116 oranında artırdığını belirtti.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://openai.com/index/faster-inference-with-etched](https://openai.com/index/faster-inference-with-etched)
    > For DeepSeek-V3.1 671B, we improved decode performance across concurrencies C=1 (27%), C=16 (49%), and C=256 (116%).

### 7. OpenAI, Kimi KDA Decode çekirdeğinde 8 eşzamanlılık (concurrency) seviyesinde mühendis tarafından optimize edilmiş temel sürüme göre %21,25 performans artışı gözlemledi.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://openai.com/index/faster-inference-with-etched](https://openai.com/index/faster-inference-with-etched)
    > For the Kimi KDA Decode kernel at concurrency 8, we saw a 21.25% improvement over the engineer-optimized baseline.

### 8. OpenAI, Etched ile iş birliğinin devam edeceğini ve Etched'in seri üretime geçiş sürecinde ilk nesil sistemlerinde en iyi performansı elde etmeyi hedeflediklerini açıkladı.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://openai.com/index/faster-inference-with-etched](https://openai.com/index/faster-inference-with-etched)
    > We’re excited to continue collaborating with Etched to unlock the best possible performance on their first-gen system as they scale into mass production.

---

## İki Tur Karşılaştırması

| İddia | 1. Tur | 2. Tur | Nihai |
|-------|--------|--------|-------|
| OpenAI ve Etched, OpenAI modellerinin Etched donanımı için o | supported | supported | supported |
| OpenAI modelleri, Etched'in programlama modeli ve mimarisi d | supported | supported | supported |
| OpenAI modelleri, Kimi-K3-2.8T ve DeepSeek-V3.1 modellerinin | supported | supported | supported |
| OpenAI modelleri, uzman mühendisler ve yapay zeka ajanları t | supported | supported | supported |
| OpenAI modelleri tarafından optimize edilen Kimi-K3 sürümü,  | supported | supported | supported |
| OpenAI, DeepSeek-V3.1 671B modeli için decode performansını  | supported | supported | supported |
| OpenAI, Kimi KDA Decode çekirdeğinde 8 eşzamanlılık (concurr | supported | supported | supported |
| OpenAI, Etched ile iş birliğinin devam edeceğini ve Etched'i | supported | supported | supported |

## Kaynak Metinleri

- `sources/source-1.txt` — https://openai.com/index/faster-inference-with-etched
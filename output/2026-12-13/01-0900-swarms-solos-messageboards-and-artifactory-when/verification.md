# Doğrulama Raporu

**Haber:** Swarms, Solos, Messageboards, and Artifactory: When does it help to let a swarm talk?
**Canonical URL:** https://huggingface.co/blog/training-swarms-part-2
**Kaynaklar:** Hugging Face Blog
**Kontrol zamanı:** 2026-12-13T09:04:26+03:00
**Sonuç:** ✅ YAYINLANABİLİR

---

## İddia Bazlı Sonuçlar

### 1. Serinin ilk bölümünde, dört küçük ajanın her biri birer sayı almış ve eğitim, bu ajanların sayılarını paylaşarak sıralı bir liste döndürmelerine yardımcı olmuştur.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/training-swarms-part-2](https://huggingface.co/blog/training-swarms-part-2)
    > In Part 1, each of four small agents received one number, and training helped them share their numbers and return a sorted list.

### 2. HiddenBench sonuçlarına göre, ajanların mesaj gönderdiği 'blackboard' iletişim protokolü %36,9 başarı oranı elde etmiştir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/training-swarms-part-2](https://huggingface.co/blog/training-swarms-part-2)
    > Across those decisions, the ordinary blackboard, where agents send messages, scored 36.9%.

### 3. HiddenBench sonuçlarına göre, 'fact-forwarding' protokolünü kullanan ajanlar %95,9 başarı oranı elde etmiştir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/training-swarms-part-2](https://huggingface.co/blog/training-swarms-part-2)
    > In the fact-forwarding protocol, the agents were told the facts were split and asked to pass along their own evidence. They scored 95.9%, about 31 percentage points above independent pass@n
  - [https://huggingface.co/blog/training-swarms-part-2](https://huggingface.co/blog/training-swarms-part-2)
    > In the fact-forwarding protocol, the agents were told the facts were split and asked to pass along their own evidence. They scored 95.9%

### 4. HiddenBench testlerinde, eşit bütçeyle tüm gerçeklere sahip tek bir ajan %94,2 başarı oranı göstermiştir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/training-swarms-part-2](https://huggingface.co/blog/training-swarms-part-2)
    > For another point of comparison, a single agent given all the facts at equal budget scored 94.2%.

### 5. He ve diğerlerinin altı farklı benchmark üzerindeki testlerinde, ajanların aynı bilgilere sahip olduğu durumlarda tartışma, paylaşımlı kara tahta ve koordinatör ajan yöntemleri, Qwen3.5-9B modelinin token eşleşmeli oylama sonucuna eşit veya altında kalmıştır.
- **Karar:** ⚠️ `not_found`
- **Kanıt:** yok

### 6. General Reasoning’in ön Avalon-M1 raporuna göre, AIME 2026 problemini çözen bir ajan, sekiz çalışana kadar bir organizasyonun kullanabileceği kadar çıktı token'ı ile çalışmıştır.
- **Karar:** ⚠️ `not_found`
- **Kanıt:** yok

### 7. General Reasoning’in Avalon-M1 raporundaki testlerde hem tekil ajan hem de organizasyon %96,7 başarı oranına ulaşmıştır.
- **Karar:** ⚠️ `not_found`
- **Kanıt:** yok

### 8. Swarm değerlendirme betiğinin ilk kullanımında 2,50 GB boyutunda bir model indirilmektedir.
- **Karar:** ⚠️ `not_found`
- **Kanıt:** yok

---

## İki Tur Karşılaştırması

| İddia | 1. Tur | 2. Tur | Nihai |
|-------|--------|--------|-------|
| Serinin ilk bölümünde, dört küçük ajanın her biri birer sayı | supported | supported | supported |
| HiddenBench sonuçlarına göre, ajanların mesaj gönderdiği 'bl | supported | supported | supported |
| HiddenBench sonuçlarına göre, 'fact-forwarding' protokolünü  | supported | supported | supported |
| HiddenBench testlerinde, eşit bütçeyle tüm gerçeklere sahip  | supported | supported | supported |
| He ve diğerlerinin altı farklı benchmark üzerindeki testleri | not_found | not_found | not_found |
| General Reasoning’in ön Avalon-M1 raporuna göre, AIME 2026 p | not_found | not_found | not_found |
| General Reasoning’in Avalon-M1 raporundaki testlerde hem tek | not_found | not_found | not_found |
| Swarm değerlendirme betiğinin ilk kullanımında 2,50 GB boyut | not_found | not_found | not_found |

## Kaynak Metinleri

- `sources/source-1.txt` — https://huggingface.co/blog/training-swarms-part-2
# Doğrulama Raporu

**Haber:** Ash drives a real robot arm from an 8 GB Jetson, with skills learned in simulation
**Canonical URL:** https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm
**Kaynaklar:** Hugging Face Blog
**Kontrol zamanı:** 2026-12-16T12:03:42+03:00
**Sonuç:** ✅ YAYINLANABİLİR

---

## İddia Bazlı Sonuçlar

### 1. Ash-Droid, 8 GB Jetson Orin Nano Super donanımı üzerinde çalışabilen 1,51 milyar parametreli bir modeldir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm](https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm)
    > Ash-Droid has 1.51B parameters, 58% fewer, and runs there.
  - [https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm](https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm)
    > Here it is, driving a real arm from a Jetson Orin Nano Super (8 GB), on tasks it learned in simulation.

### 2. Ash-Droid modeli, SO-101 adlı açık kaynaklı robot kolu üzerinde kalem toplama ve birine atıştırmalık verme görevlerini gerçekleştirmektedir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm](https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm)
    > We fine-tuned Ash-Droid for the SO-101, a low-cost open-source robot arm. It picks up a pen and puts it in a mug. It hands a snack bar to a person.

### 3. Ash-Droid modeli, TensorRT kullanılarak Jetson Orin Nano Super üzerinde karar başına 230 ms işlem süresine sahiptir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm](https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm)
    > As we reported in our first post, Ash-Droid on that board takes 230 ms per decision with TensorRT.

### 4. Ash-Droid'in çalıştığı Jetson Orin Nano Super kartı, işlem sırasında yaklaşık 21 Watt güç tüketmektedir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm](https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm)
    > The whole board draws about 21 W while doing it

### 5. Ash-Droid modeli, orijinal π0.5 modeline göre %58 daha az, yani 1,51 milyar parametreye sahiptir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm](https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm)
    > Ash-Droid has 1.51B parameters, 58% fewer, and runs there.
  - [https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm](https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm)
    > The original π0.5 has 3.62B parameters and does not fit in the memory of the Jetson Orin Nano Super (8 GB), with stock PyTorch or with TensorRT. Ash-Droid has 1.51B parameters, 58% fewer, and runs there.

### 6. Ash-Droid eğitim verileri, MuJoCo fizik motoru kullanılarak oluşturulan simülasyonlar ve NVIDIA Cosmos ile fotogerçekçi hale getirilen videolardan elde edilmiştir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm](https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm)
    > We built a custom simulation on MuJoCo, an open-source physics engine, that reproduces the arm, the mat, the objects and the front camera.
  - [https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm](https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm)
    > We re-rendered the episodes into photorealistic video with NVIDIA Cosmos

### 7. NVIDIA RTX 5080 GPU üzerinde yapılan testlerde Ash-Droid, orijinal π0.5 modeline göre 1,7 kat daha hızlı karar süresi sergilemiştir.
- **Karar:** ⚠️ `not_found`
- **Kanıt:** yok

### 8. Multiverse Computing, Ash-Droid ve Ash-Libero modellerinin temel sürümlerinin Hugging Face platformunda erişilebilir olduğunu belirtmiştir.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm](https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm)
    > Both base models are on Hugging Face: Ash-Droid and Ash-Libero.

---

## İki Tur Karşılaştırması

| İddia | 1. Tur | 2. Tur | Nihai |
|-------|--------|--------|-------|
| Ash-Droid, 8 GB Jetson Orin Nano Super donanımı üzerinde çal | supported | supported | supported |
| Ash-Droid modeli, SO-101 adlı açık kaynaklı robot kolu üzeri | supported | supported | supported |
| Ash-Droid modeli, TensorRT kullanılarak Jetson Orin Nano Sup | supported | supported | supported |
| Ash-Droid'in çalıştığı Jetson Orin Nano Super kartı, işlem s | supported | supported | supported |
| Ash-Droid modeli, orijinal π0.5 modeline göre %58 daha az, y | supported | supported | supported |
| Ash-Droid eğitim verileri, MuJoCo fizik motoru kullanılarak  | supported | supported | supported |
| NVIDIA RTX 5080 GPU üzerinde yapılan testlerde Ash-Droid, or | not_found | not_found | not_found |
| Multiverse Computing, Ash-Droid ve Ash-Libero modellerinin t | supported | supported | supported |

## Kaynak Metinleri

- `sources/source-1.txt` — https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm
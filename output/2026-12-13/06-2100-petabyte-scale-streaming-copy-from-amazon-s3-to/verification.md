# Doğrulama Raporu

**Haber:** Petabyte-scale streaming copy from Amazon S3 to Hugging Face Buckets
**Canonical URL:** https://huggingface.co/blog/hf-s3ream
**Kaynaklar:** Hugging Face Blog
**Kontrol zamanı:** 2026-12-13T21:03:31+03:00
**Sonuç:** ✅ YAYINLANABİLİR

---

## İddia Bazlı Sonuçlar

### 1. hf-s3ream is an open source tool that copies data from an AWS S3 bucket into a Hugging Face Storage Bucket.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/hf-s3ream](https://huggingface.co/blog/hf-s3ream)
    > Today we introduce hf-s3ream, a tool that copies data from an AWS S3 bucket into a Hugging Face Storage Bucket.
  - [https://huggingface.co/blog/hf-s3ream](https://huggingface.co/blog/hf-s3ream)
    > It is open source, and it is the tool we suggest to partners who bring large datasets from S3.
  - [https://huggingface.co/blog/hf-s3ream](https://huggingface.co/blog/hf-s3ream)
    > hf-s3ream is built for large datasets: many terabytes, and hundreds of thousands of files. It is open source, and it is the tool we suggest to partners who bring large datasets from S3.

### 2. hf-s3ream runs on HF Jobs, which are billed by the minute.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/hf-s3ream](https://huggingface.co/blog/hf-s3ream)
    > The copy itself runs on HF Jobs, billed by the minute.

### 3. In the largest test, hf-s3ream copied more than 1,000 TiB across 11.7 million files in less than 6 hours for less than $1 of Jobs per TiB.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/hf-s3ream](https://huggingface.co/blog/hf-s3ream)
    > In our largest test, hf-s3ream copied more than 1,000 TiB across 11.7 million files in less than 6 hours, for less than $1 of Jobs per TiB.

### 4. The hf CLI version 2.4 or later is required to install the hf-s3ream extension from the terminal.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/hf-s3ream](https://huggingface.co/blog/hf-s3ream)
    > # if you don't have the hf CLI yet (version 2.4 or later):
  - [https://huggingface.co/blog/hf-s3ream](https://huggingface.co/blog/hf-s3ream)
    > # if you don't have the hf CLI yet (version 2.4 or later):
curl -LsSf https://hf.co/cli/install.sh | bash
# add the hf-s3ream extension
hf extensions install glutamatt/hf-s3ream

### 5. On 10 December 2026, the author copied one million gigabytes (1,017 TiB) of model checkpoints from an S3 bucket into a Hugging Face Bucket in 5 hours and 40 minutes.
- **Karar:** ⚠️ `not_found`
- **Kanıt:** yok

### 6. Public sources like the buckets of the AWS Open Data registry do not require any AWS key.
- **Karar:** ✅ `supported`
- **Kanıtlar:**
  - [https://huggingface.co/blog/hf-s3ream](https://huggingface.co/blog/hf-s3ream)
    > A public source needs no AWS key at all, for example the buckets of the AWS Open Data registry.

---

## İki Tur Karşılaştırması

| İddia | 1. Tur | 2. Tur | Nihai |
|-------|--------|--------|-------|
| hf-s3ream is an open source tool that copies data from an AW | supported | supported | supported |
| hf-s3ream runs on HF Jobs, which are billed by the minute. | supported | supported | supported |
| In the largest test, hf-s3ream copied more than 1,000 TiB ac | supported | supported | supported |
| The hf CLI version 2.4 or later is required to install the h | supported | supported | supported |
| On 10 December 2026, the author copied one million gigabytes | not_found | not_found | not_found |
| Public sources like the buckets of the AWS Open Data registr | supported | supported | supported |

## Kaynak Metinleri

- `sources/source-1.txt` — https://huggingface.co/blog/hf-s3ream
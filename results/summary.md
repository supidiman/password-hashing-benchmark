# Hash Lab - Sonuc ozeti

Cihaz: hashcat v8.1.0 | NVIDIA GeForce RTX 5050 Laptop GPU

## Deney 1 - Hiz

| Algoritma | Grup | hashcat -b (H/s) | Bizim dosya (H/s) |
|---|---|---:|---:|
| NTLM (Windows) | fast | 52,707,542,579 | 11,695,306,448 |
| MD5 | fast | 26,505,258,342 | 9,736,768,231 |
| SHA-1 | fast | 9,001,799,432 | 4,955,409,850 |
| SHA-256 | fast | 3,423,436,041 | 2,408,435,743 |
| SHA-256 + salt | salted | 3,428,166,426 | 2,217,539,973 |
| SHA-512 | fast | 1,178,644,455 | 945,930,462 |
| PBKDF2-SHA256 (10k it.) | slow | 1,373,423 | 139,345 |
| scrypt (N=2^14) | slow | 6,970 | 6,538 |
| bcrypt (cost 10) | slow | 32,981 | 1,062 |
| Argon2id (64 MiB, t=3) | slow | 488 | 489 |

## Deney 2 - Kirma

| Algoritma | Toplam | yaygin | kelime+sayi | kisa_rastgele | orta_rastgele | guclu |
|---|---:|---:|---:|---:|---:|---:|
| MD5 | %74 | %100 | %98 | %100 | %0 | %0 |
| SHA-1 | %74 | %100 | %98 | %100 | %0 | %0 |
| NTLM (Windows) | %74 | %100 | %98 | %100 | %0 | %0 |
| SHA-256 | %74 | %100 | %98 | %100 | %0 | %0 |
| SHA-512 | %74 | %100 | %98 | %100 | %0 | %0 |
| SHA-256 + salt | %74 | %100 | %96 | %100 | %0 | %0 |
| PBKDF2-SHA256 (10k it.) | %32 | %87 | %4 | %0 | %0 | %0 |
| bcrypt (cost 10) | %9 | %26 | %0 | %0 | %0 | %0 |
| scrypt (N=2^14) | %35 | %100 | %0 | %0 | %0 | %0 |
| Argon2id (64 MiB, t=3) | %26 | %73 | %0 | %0 | %0 | %0 |

## Deney 3 - Tum uzayi tarama suresi

### MD5

| Karakter seti | 6 kar. | 8 kar. | 10 kar. | 12 kar. | 14 kar. |
|---|---|---|---|---|---|
| rakam (10) | < 1 sn | < 1 sn | 1 sn | 2 dk | 3 saat |
| küçük harf (26) | < 1 sn | 21 sn | 4 saat | 113 gün | 210 yıl |
| küçük+rakam (36) | < 1 sn | 5 dk | 4 gün | 15 yıl | 20 bin yıl |
| harf+rakam (62) | 6 sn | 6 saat | 3 yıl | 11 bin yıl | 40 milyon yıl |
| tüm klavye (95) | 1 dk | 8 gün | 195 yıl | 2 milyon yıl | > evrenin yaşı |

### bcrypt (cost 10)

| Karakter seti | 6 kar. | 8 kar. | 10 kar. | 12 kar. | 14 kar. |
|---|---|---|---|---|---|
| rakam (10) | 16 dk | 1 gün | 109 gün | 30 yıl | 3 bin yıl |
| küçük harf (26) | 3 gün | 6 yıl | 4 bin yıl | 3 milyon yıl | 2 milyar yıl |
| küçük+rakam (36) | 24 gün | 84 yıl | 109 bin yıl | 141 milyon yıl | > evrenin yaşı |
| harf+rakam (62) | 2 yıl | 7 bin yıl | 25 milyon yıl | > evrenin yaşı | > evrenin yaşı |
| tüm klavye (95) | 22 yıl | 198 bin yıl | 2 milyar yıl | > evrenin yaşı | > evrenin yaşı |

### Argon2id (64 MiB, t=3)

| Karakter seti | 6 kar. | 8 kar. | 10 kar. | 12 kar. | 14 kar. |
|---|---|---|---|---|---|
| rakam (10) | 34 dk | 2 gün | 237 gün | 65 yıl | 6 bin yıl |
| küçük harf (26) | 7 gün | 14 yıl | 9 bin yıl | 6 milyon yıl | 4 milyar yıl |
| küçük+rakam (36) | 52 gün | 183 yıl | 237 bin yıl | 307 milyon yıl | > evrenin yaşı |
| harf+rakam (62) | 4 yıl | 14 bin yıl | 54 milyon yıl | > evrenin yaşı | > evrenin yaşı |
| tüm klavye (95) | 48 yıl | 430 bin yıl | 4 milyar yıl | > evrenin yaşı | > evrenin yaşı |

## Deney 4 - bcrypt cost

| cost | deneme/sn |
|---:|---:|
| 5 | 8,245.2 |
| 6 | 4,192.5 |
| 7 | 2,109.2 |
| 8 | 1,058.5 |
| 9 | 530.0 |
| 10 | 265.8 |
| 11 | 132.8 |
| 12 | 66.5 |

## Deney 5 - Tuz

- 200 kullanici, tuzsuz SHA-256'da 192 farkli hash; 14 kullanici ayni hash'i baskalariyla paylasiyor.

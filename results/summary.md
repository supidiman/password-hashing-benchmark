# Hash Lab - Results summary

Device: hashcat v8.1.0 | NVIDIA GeForce RTX 5050 Laptop GPU

## Experiment 1 - Throughput

| Algorithm | Group | hashcat -b (H/s) | Our file (H/s) |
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

## Experiment 2 - Cracking

| Algorithm | Total | yaygin | kelime+sayi | kisa_rastgele | orta_rastgele | guclu |
|---|---:|---:|---:|---:|---:|---:|
| MD5 | 74% | 100% | 98% | 100% | 0% | 0% |
| SHA-1 | 74% | 100% | 98% | 100% | 0% | 0% |
| NTLM (Windows) | 74% | 100% | 98% | 100% | 0% | 0% |
| SHA-256 | 74% | 100% | 98% | 100% | 0% | 0% |
| SHA-512 | 74% | 100% | 98% | 100% | 0% | 0% |
| SHA-256 + salt | 74% | 100% | 96% | 100% | 0% | 0% |
| PBKDF2-SHA256 (10k it.) | 32% | 87% | 4% | 0% | 0% | 0% |
| bcrypt (cost 10) | 9% | 26% | 0% | 0% | 0% | 0% |
| scrypt (N=2^14) | 35% | 100% | 0% | 0% | 0% | 0% |
| Argon2id (64 MiB, t=3) | 26% | 73% | 0% | 0% | 0% | 0% |

## Experiment 3 - Time to exhaust the keyspace

### MD5

| Charset | 6 ch | 8 ch | 10 ch | 12 ch | 14 ch |
|---|---|---|---|---|---|
| digits (10) | < 1 s | < 1 s | 1 s | 2 min | 3 h |
| lower (26) | < 1 s | 21 s | 4 h | 113 days | 210 yr |
| lower+dig (36) | < 1 s | 5 min | 4 days | 15 yr | 20 k yr |
| alnum (62) | 6 s | 6 h | 3 yr | 11 k yr | 40 million yr |
| all ASCII (95) | 1 min | 8 days | 195 yr | 2 million yr | > age of universe |

### bcrypt (cost 10)

| Charset | 6 ch | 8 ch | 10 ch | 12 ch | 14 ch |
|---|---|---|---|---|---|
| digits (10) | 16 min | 1 days | 109 days | 30 yr | 3 k yr |
| lower (26) | 3 days | 6 yr | 4 k yr | 3 million yr | 2 billion yr |
| lower+dig (36) | 24 days | 84 yr | 109 k yr | 141 million yr | > age of universe |
| alnum (62) | 2 yr | 7 k yr | 25 million yr | > age of universe | > age of universe |
| all ASCII (95) | 22 yr | 198 k yr | 2 billion yr | > age of universe | > age of universe |

### Argon2id (64 MiB, t=3)

| Charset | 6 ch | 8 ch | 10 ch | 12 ch | 14 ch |
|---|---|---|---|---|---|
| digits (10) | 34 min | 2 days | 237 days | 65 yr | 6 k yr |
| lower (26) | 7 days | 14 yr | 9 k yr | 6 million yr | 4 billion yr |
| lower+dig (36) | 52 days | 183 yr | 237 k yr | 307 million yr | > age of universe |
| alnum (62) | 4 yr | 14 k yr | 54 million yr | > age of universe | > age of universe |
| all ASCII (95) | 48 yr | 430 k yr | 4 billion yr | > age of universe | > age of universe |

## Experiment 4 - bcrypt cost

| cost | cand/s |
|---:|---:|
| 5 | 8,245.2 |
| 6 | 4,192.5 |
| 7 | 2,109.2 |
| 8 | 1,058.5 |
| 9 | 530.0 |
| 10 | 265.8 |
| 11 | 132.8 |
| 12 | 66.5 |

## Experiment 5 - Salt

- 200 users, 192 distinct SHA-256 hashes when unsalted; 14 users share a hash with someone else.

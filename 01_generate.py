"""
Deney 0: Sahte kullanici veritabani uret.

N_USERS kullanici icin farkli guc kategorilerinde parolalar secer ve her
algoritma ile hash'ler. Sonuclar:
  data/users.csv              -> user_id, category, password   (GROUND TRUTH, sadece analiz icin)
  data/hashes_<algo>.txt      -> satir i = kullanici i'nin hash'i (hashcat formatinda)
  data/bcrypt_cost_<c>.txt    -> Deney 4 icin farkli bcrypt maliyetleriyle birkac hash

Kullanim:
  python 01_generate.py --wordlist wordlists/rockyou.txt
  python 01_generate.py --algos md5,sha256,bcrypt --users 100
"""
import argparse
import csv
import random
import string
import time

import config as C
from hashformats import HASHERS, h_bcrypt


def load_words(path, limit):
    words = []
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            w = line.rstrip("\r\n")
            if w and w.isprintable() and len(w) <= 32:
                words.append(w)
            if len(words) >= limit:
                break
    return words


def make_passwords(n, base_words, tr_words, rng):
    # "yaygin": populer listenin basindan Zipf benzeri secim -> tekrarlar olusur (tuz deneyi icin)
    popular = tr_words + base_words[:1000]
    weights = [1.0 / (i + 1) ** 0.8 for i in range(len(popular))]
    alpha = [w for w in base_words[:3000] + tr_words if w.isalpha() and w.isascii() and 4 <= len(w) <= 10]

    def kelime_sayi():
        w = rng.choice(alpha)
        r = rng.random()
        if r < 0.30:
            return w + str(rng.randint(1950, 2010))          # galatasaray1905 tipi
        if r < 0.55:
            return w + str(rng.randint(0, 99)).zfill(2)       # ahmet07
        if r < 0.70:
            return w + "123"
        if r < 0.85:
            return w.capitalize() + str(rng.randint(0, 9))   # Ankara1
        return w + "!"

    def rand_str(k, alphabet):
        return "".join(rng.choice(alphabet) for _ in range(k))

    gens = {
        "yaygin": lambda: rng.choices(popular, weights)[0],
        "kelime+sayi": kelime_sayi,
        "kisa_rastgele": lambda: rand_str(6, string.ascii_lowercase + string.digits),
        "orta_rastgele": lambda: rand_str(8, string.ascii_letters + string.digits),
        "guclu": lambda: rand_str(rng.randint(14, 18),
                                  string.ascii_letters + string.digits + string.punctuation),
    }

    rows = []
    cats = list(C.CATEGORIES)
    counts = {c: round(n * p) for c, p in C.CATEGORIES.items()}
    counts[cats[0]] += n - sum(counts.values())
    for cat in cats:
        for _ in range(counts[cat]):
            rows.append([cat, gens[cat]()])
    rng.shuffle(rows)
    return [[i, c, p] for i, (c, p) in enumerate(rows)]


def main():
    ap = argparse.ArgumentParser()
    default_wl = C.WORDLISTS / "rockyou.txt"
    if not default_wl.exists():
        default_wl = C.WORDLISTS / "demo_top.txt"
    ap.add_argument("--wordlist", default=str(default_wl))
    ap.add_argument("--users", type=int, default=C.N_USERS)
    ap.add_argument("--algos", default=",".join(C.ALGORITHMS))
    ap.add_argument("--seed", type=int, default=C.RANDOM_SEED)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    base = load_words(args.wordlist, 50_000)
    tr = load_words(C.WORDLISTS / "turkce_yaygin.txt", 10_000)
    print(f"[+] sozluk: {args.wordlist} ({len(base)} kelime okundu) + {len(tr)} Turkce parola")

    users = make_passwords(args.users, base, tr, rng)
    with open(C.DATA / "users.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["user_id", "category", "password"])
        w.writerows(users)
    print(f"[+] {len(users)} kullanici -> data/users.csv")

    for algo in args.algos.split(","):
        algo = algo.strip()
        t0 = time.perf_counter()
        fn = HASHERS[algo]
        try:
            lines = [fn(pw) for _, _, pw in users]
        except ImportError as e:
            print(f"[!] {algo}: kutuphane eksik ({e}); 'pip install -r requirements.txt'")
            continue
        (C.DATA / f"hashes_{algo}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        dt = time.perf_counter() - t0
        print(f"[+] {algo:9s} {len(lines)} hash  ({dt:6.2f} s, kullanici basina {1000 * dt / len(lines):7.2f} ms)")

    # Deney 4: bcrypt maliyet serisi (kirilmasi imkansiz parolalarla, sadece hiz olcumu icin)
    if "bcrypt" in args.algos:
        for cost in C.BCRYPT_COST_SERIES:
            pws = ["".join(rng.choice(string.ascii_letters) for _ in range(20)) for _ in range(4)]
            (C.DATA / f"bcrypt_cost_{cost}.txt").write_text(
                "\n".join(h_bcrypt(p, cost) for p in pws) + "\n")
        print(f"[+] bcrypt maliyet serisi: {C.BCRYPT_COST_SERIES}")


if __name__ == "__main__":
    main()

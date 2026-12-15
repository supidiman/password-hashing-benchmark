"""
Deney 2: Gercekci saldiri - ayni kullanici veritabanini her algoritmada kirmaya calis.

Her algoritma icin AYNI saldiri zinciri, her faz icin AYNI sure butcesi:
  F1 sozluk        : -a 0  sozluk
  F2 sozluk+kural  : -a 0  sozluk -r best66.rule        (Ahmet -> ahmet1, AHMET, temha ...)
  F3 hibrit        : -a 6  sozluk + ?d?d?d?d (1-4 rakam)  (galatasaray + 1905)
  F4 maske         : -a 3  6 karakter [a-z0-9]            (kisa rastgele parolalar)

Cikti: results/crack_<algo>.json  -> fazlar, her kullanicinin kirilma ani, hiz bilgisi
       results/cracked_<algo>.txt -> hashcat outfile (zaman:hash:parola)

Kullanim:
  python 03_crack.py                       # tum algoritmalar, faz basina 120 sn
  python 03_crack.py --algos md5,bcrypt --runtime 60
  python 03_crack.py --extra "-w 3"
"""
import argparse
import csv
import json
import shlex
import subprocess
import time

import config as C

MASK6 = ["-1", "?l?d", "?1?1?1?1?1?1"]


def build_dict(wordlist):
    """Turkce liste + ana sozluk -> tek, tekrarsiz sozluk dosyasi."""
    out = C.DATA / "combined_dict.txt"
    seen, words = set(), []
    for src in (C.WORDLISTS / "turkce_yaygin.txt", wordlist):
        with open(src, encoding="utf-8", errors="ignore") as f:
            for line in f:
                w = line.rstrip("\r\n")
                if w and w not in seen:
                    seen.add(w)
                    words.append(w)
    out.write_text("\n".join(words) + "\n", encoding="utf-8")
    return out, len(words)


def phases(dict_path):
    rules = C.rules_file()
    ph = [("F1 sözlük", ["-a", "0", str(dict_path)])]
    if rules:
        ph.append(("F2 sözlük+kural", ["-a", "0", str(dict_path), "-r", str(rules)]))
    else:
        print("[!] best66/best64.rule bulunamadi, F2 atlaniyor")
    ph.append(("F3 hibrit", ["-a", "6", str(dict_path), "?d?d?d?d", "--increment"]))
    ph.append(("F4 maske (6 kar.)", ["-a", "3"] + MASK6))
    return ph


def run_phase(algo, mode, hashfile, attack, runtime, extra, pot, outfile):
    cmd = [C.HASHCAT, "-m", str(mode), str(hashfile)] + attack + [
        "--runtime", str(runtime), "--potfile-path", str(pot),
        "-o", str(outfile), "--outfile-format", "1,2,5",
        "--status", "--status-json", "--status-timer", "5",
        "--session", f"hashlab_{algo}", "--restore-disable", "--quiet",
    ] + extra
    t0 = time.time()
    p = subprocess.run(cmd, cwd=C.hashcat_dir(), capture_output=True, text=True,
                       errors="replace", timeout=runtime + 900, stdin=subprocess.DEVNULL)
    t1 = time.time()
    last = None
    for line in p.stdout.splitlines():
        if line.startswith("{"):
            try:
                last = json.loads(line)
            except json.JSONDecodeError:
                pass
    info = {"start": t0, "end": t1, "returncode": p.returncode}
    if last:
        info["speed_hs"] = sum(d.get("speed", 0) for d in last.get("devices", []))
        prog = last.get("progress", [0, 1])
        info["progress_pct"] = 100.0 * prog[0] / max(prog[1], 1)
        info["status_code"] = last.get("status")
    elif p.returncode not in (0, 1):
        info["error"] = (p.stderr.strip().splitlines() or p.stdout.strip().splitlines() or ["?"])[-1]
    return info


def parse_outfile(outfile, hash_to_users):
    """ts:hash:plain satirlarini kullanicilara esle (parola ':' icerebilir)."""
    cracked = {}
    if not outfile.exists():
        return cracked
    for line in outfile.read_text(encoding="utf-8", errors="replace").splitlines():
        ts, _, rest = line.partition(":")
        idx = -1
        while True:
            idx = rest.find(":", idx + 1)
            if idx < 0:
                break
            h = rest[:idx]
            if h in hash_to_users or h.lower() in hash_to_users:
                for u in hash_to_users.get(h, hash_to_users.get(h.lower(), [])):
                    cracked.setdefault(u, float(ts))
                break
    return cracked


def crack_algo(algo, dict_path, runtime, extra, users):
    mode, name, _ = C.ALGORITHMS[algo]
    hashfile = C.DATA / f"hashes_{algo}.txt"
    if not hashfile.exists():
        print(f"[!] {hashfile.name} yok, once 01_generate.py")
        return
    lines = hashfile.read_text(encoding="utf-8").splitlines()
    hash_to_users = {}
    for i, h in enumerate(lines):
        hash_to_users.setdefault(h, []).append(i)

    pot = C.RESULTS / f"pot_{algo}.pot"
    outfile = C.RESULTS / f"cracked_{algo}.txt"
    for f in (pot, outfile):
        f.unlink(missing_ok=True)

    print(f"\n=== {name} (-m {mode}) ===")
    log = []
    for pname, attack in phases(dict_path):
        info = run_phase(algo, mode, hashfile, attack, runtime, extra, pot, outfile)
        info["name"] = pname
        log.append(info)
        n = len(parse_outfile(outfile, hash_to_users))
        msg = f"  {pname:16s} {info['end'] - info['start']:6.1f} sn  -> toplam kirilan {n}/{len(lines)}"
        if "speed_hs" in info:
            msg += f"   ({info['speed_hs']:,.0f} H/s, %{info['progress_pct']:.1f} tarandi)"
        if "error" in info:
            msg += f"   HATA: {info['error'][:120]}"
        print(msg, flush=True)
        if n == len(lines):
            break
        if "error" in info:
            if "34000" in info["error"] or "module" in info["error"]:
                print("  [!] Bu hashcat surumu bu algoritmayi desteklemiyor (Argon2 icin >= 7.0)")
            break

    cracked = parse_outfile(outfile, hash_to_users)
    t_start = log[0]["start"]
    result = {
        "algo": algo, "mode": mode, "name": name, "n_users": len(lines), "runtime_per_phase": runtime,
        "phases": [{**p, "start": p["start"] - t_start, "end": p["end"] - t_start} for p in log],
        "cracked": {str(u): max(0.0, t - t_start) for u, t in cracked.items()},
    }
    (C.RESULTS / f"crack_{algo}.json").write_text(json.dumps(result, indent=1), encoding="utf-8")

    by_cat = {}
    for u in users:
        c = u["category"]
        tot, ok = by_cat.get(c, (0, 0))
        by_cat[c] = (tot + 1, ok + (int(u["user_id"]) in cracked))
    print("  kategori bazinda: " + ", ".join(f"{c} {ok}/{tot}" for c, (tot, ok) in by_cat.items()))


def main():
    ap = argparse.ArgumentParser()
    default_wl = C.WORDLISTS / "rockyou.txt"
    if not default_wl.exists():
        default_wl = C.WORDLISTS / "demo_top.txt"
    ap.add_argument("--wordlist", default=str(default_wl))
    ap.add_argument("--algos", default=",".join(C.ALGORITHMS))
    ap.add_argument("--runtime", type=int, default=C.PHASE_RUNTIME, help="faz basina saniye")
    ap.add_argument("--extra", default="", help='hashcat\'e ek parametreler, or. "-w 3"')
    args = ap.parse_args()

    with open(C.DATA / "users.csv", encoding="utf-8") as f:
        users = list(csv.DictReader(f))
    dict_path, n = build_dict(args.wordlist)
    print(f"[+] sozluk: {n:,} kelime | faz basina {args.runtime} sn | {len(users)} kullanici")
    for algo in args.algos.split(","):
        crack_algo(algo.strip(), dict_path, args.runtime, shlex.split(args.extra), users)


if __name__ == "__main__":
    main()

"""
Deney 1: Hiz olcumu.

 (a) hashcat -b           : hashcat'in kendi standart benchmark'i (kendi varsayilan
                            parametreleriyle, or. bcrypt cost 5)
 (b) gercek dosya olcumu  : BIZIM hash dosyalarimiz uzerinde (bizim parametrelerimizle,
                            200 kullanici / 200 tuz) kisa bir brute-force calistirip
                            gercek hizi okur. Analizde bu kullanilir.
 (c) bcrypt maliyet serisi (Deney 4): cost 5..12 icin hiz

Cikti: results/benchmark.csv, results/bcrypt_cost.csv, results/device.txt

Kullanim:
  python 02_benchmark.py
  python 02_benchmark.py --algos md5,bcrypt --extra "-w 3"
"""
import argparse
import csv
import shlex
import subprocess

import config as C


def run(args, timeout=900):
    cmd = [C.HASHCAT] + args
    if args and args[0] not in ("-I", "--version"):
        cmd += ["--session", "hashlab_bench", "--restore-disable"]
    # stdin=DEVNULL: hashcat asla klavyeden cevap beklemesin (aksi halde arka planda takilir)
    p = subprocess.run(cmd, cwd=C.hashcat_dir(), capture_output=True, text=True,
                       timeout=timeout, errors="replace", stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout, p.stderr


def device_info(extra=()):
    """Cihaz adlari; --extra icinde -d verildiyse sadece secilen cihazlar."""
    import re
    extra = list(extra)
    sel = None
    for i, a in enumerate(extra):
        if a in ("-d", "--backend-devices") and i + 1 < len(extra):
            sel = {int(x) for x in extra[i + 1].split(",") if x.strip().isdigit()}
    _, out, _ = run(["-I"], timeout=120)
    names, cur = [], None
    for l in out.splitlines():
        s = l.strip()
        m = re.match(r"Backend Device ID #0*(\d+)", s)
        if m:
            cur = int(m.group(1))
        elif cur is not None and s.startswith("Name"):
            if sel is None or cur in sel:
                names.append(s.split(":", 1)[1].strip())
            cur = None
    names = list(dict.fromkeys(names))  # CUDA + OpenCL ayni GPU'yu iki kez gosterebilir
    ver = run(["--version"], timeout=60)[1].strip()
    return ver, names


def bench(mode, extra):
    code, out, err = run(["-b", "-m", str(mode), "--machine-readable", "--quiet"] + extra)
    speed = 0.0
    for line in out.splitlines():
        if line.startswith("#") or line.count(":") < 5:
            continue
        # device_id:mode:core_mhz:mem_mhz:exec_ms:speed_hs
        try:
            speed += float(line.strip().split(":")[-1])
        except ValueError:
            pass
    return speed, (err.strip().splitlines() or [""])[-1] if speed == 0 else ""


def probe(hashfile, mode, seconds, extra):
    """Gercek hash dosyasi uzerinde kisa brute-force; (hiz H/s, tuz sayisi) dondurur."""
    import json
    code, out, err = run(["-m", str(mode), str(hashfile), "-a", "3", "?a?a?a?a?a?a?a?a",
                          "--runtime", str(seconds), "--status", "--status-json",
                          "--status-timer", "5", "--potfile-disable", "--quiet"] + extra,
                         timeout=seconds + 600)
    last = None
    for line in out.splitlines():
        if line.startswith("{"):
            try:
                last = json.loads(line)
            except json.JSONDecodeError:
                pass
    if not last:
        return 0.0, 0
    speed = sum(d.get("speed", 0) for d in last.get("devices", []))
    return float(speed), int(last.get("recovered_salts", [0, 1])[1])


def stats(xs):
    import statistics
    xs = [x for x in xs if x]
    if not xs:
        return 0.0, 0.0
    return statistics.mean(xs), (statistics.stdev(xs) if len(xs) > 1 else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--algos", default=",".join(C.ALGORITHMS))
    ap.add_argument("--extra", default="", help='hashcat\'e ek parametreler, or. "-w 3 -D 2"')
    ap.add_argument("--probe-seconds", type=int, default=30)
    ap.add_argument("--repeats", type=int, default=1, help="her olcum kac kez tekrarlansin (kitap bolumu icin 10)")
    ap.add_argument("--skip-b", action="store_true", help="hashcat -b adimini atla (onceki degerler korunur)")
    args = ap.parse_args()
    extra = shlex.split(args.extra)
    algos = [a.strip() for a in args.algos.split(",")]

    ver, devs = device_info(extra)
    print(f"[+] hashcat {ver} | cihaz(lar): {', '.join(devs) or '?'} | tekrar: {args.repeats}")
    (C.RESULTS / "device.txt").write_text(f"hashcat {ver}\n" + "\n".join(devs) + "\n", encoding="utf-8")

    old_b = {}
    if (C.RESULTS / "benchmark.csv").exists():
        for r in csv.DictReader(open(C.RESULTS / "benchmark.csv", encoding="utf-8")):
            old_b[r["algo"]] = r.get("bench_hs", "")

    # hashcat -b: bir kez (hashcat'in kendi referans olcumu)
    bench_hs = {}
    for algo in algos:
        mode, name, _ = C.ALGORITHMS[algo]
        if args.skip_b:
            bench_hs[algo] = old_b.get(algo, "")
            continue
        sp, err = bench(mode, extra)
        bench_hs[algo] = sp or ""
        print(f"[.] {name:26s} hashcat -b: " + (f"{sp:,.0f} H/s" if sp else f"yok ({err[:100]})"), flush=True)

    # gercek dosya olcumu: tekrarli, algoritmalar her turda sirayla (isinma/termal etkisi dagilsin)
    runs = []  # algo, rep, real_hs, salts
    salts_of = {}
    for rep in range(1, args.repeats + 1):
        print(f"[.] tur {rep}/{args.repeats}", flush=True)
        for algo in algos:
            mode, name, _ = C.ALGORITHMS[algo]
            hf = C.DATA / f"hashes_{algo}.txt"
            if not hf.exists():
                continue
            sp, salts = probe(hf, mode, args.probe_seconds, extra)
            salts_of[algo] = salts or salts_of.get(algo, 1)
            runs.append([algo, rep, sp, salts])
            print(f"    {name:26s} {sp:>18,.0f} H/s" if sp else f"    {name:26s} OLCULEMEDI", flush=True)
        if "bcrypt" in algos:
            for cost in C.BCRYPT_COST_SERIES:
                hf = C.DATA / f"bcrypt_cost_{cost}.txt"
                if hf.exists():
                    sp, salts = probe(hf, 3200, args.probe_seconds, extra)
                    runs.append([f"bcrypt_cost_{cost}", rep, sp / max(salts, 1), 1])
                    print(f"    bcrypt cost {cost:2d}          {sp / max(salts, 1):>18,.1f} aday/sn (tek hash)", flush=True)

    with open(C.RESULTS / "benchmark_runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["algo", "rep", "real_hs", "salts"])
        w.writerows(runs)

    rows = []
    for algo in algos:
        mode, name, group = C.ALGORITHMS[algo]
        m, sd = stats([r[2] for r in runs if r[0] == algo])
        salts = salts_of.get(algo, 1)
        n = sum(1 for r in runs if r[0] == algo and r[2])
        rows.append([algo, mode, name, group, bench_hs.get(algo, ""), m or "", sd if m else "",
                     n, salts, (m / max(salts, 1)) if m else ""])
    with open(C.RESULTS / "benchmark.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["algo", "mode", "name", "group", "bench_hs", "real_hs", "real_sd", "n",
                    "salts", "candidates_per_s"])
        w.writerows(rows)

    print("\n[+] ozet (ortalama +- standart sapma):")
    for r in rows:
        if r[5]:
            print(f"    {r[2]:26s} {r[5]:>18,.0f} +- {r[6]:,.0f} H/s  (n={r[7]})")
    print("[+] results/benchmark.csv, results/benchmark_runs.csv yazildi")

    if "bcrypt" in algos:
        crow = []
        for cost in C.BCRYPT_COST_SERIES:
            m, sd = stats([r[2] for r in runs if r[0] == f"bcrypt_cost_{cost}"])
            if m:
                crow.append([cost, m, sd])
        with open(C.RESULTS / "bcrypt_cost.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["cost", "candidates_per_s", "sd"])
            w.writerows(crow)
        print("[+] results/bcrypt_cost.csv yazildi")


if __name__ == "__main__":
    main()

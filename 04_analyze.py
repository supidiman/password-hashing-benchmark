"""
Analyze experiment results -> figures (figures/) + summary (results/summary.md).

  fig1_hiz.png            : cracking throughput per algorithm (log scale)
  fig2_kirma_egrisi.png   : share of users cracked over time
  fig3_kategori.png       : algorithm x password category -> crack rate (heatmap)
  fig4_kirma_suresi.png   : length x charset -> time to exhaust the keyspace (MD5 vs bcrypt vs Argon2id)
  fig5_bcrypt_cost.png    : bcrypt cost +1 -> throughput halves
  fig6_tuz.png            : unsalted vs salted database

Usage: python 04_analyze.py
Filenames are kept for continuity; all labels are in English.
"""
import csv
import json
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import config as C

GROUP_COLOR = {"fast": "#d9534f", "salted": "#f0ad4e", "slow": "#2e8b57"}
GROUP_LABEL = {"fast": "Fast general-purpose hash", "salted": "Salted but fast", "slow": "Memory-/CPU-hard KDF"}
CAT_LABEL = {"yaygin": "common", "kelime+sayi": "word+digits", "kisa_rastgele": "short-random\n(6, a-z0-9)",
             "orta_rastgele": "medium-random\n(8, A-z0-9)", "guclu": "strong\n(14+, all)"}
CAT_ORDER = list(C.CATEGORIES)

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "font.size": 11,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
})


def human_time(s):
    if s is None or s != s:
        return "-"
    if s < 1:
        return "< 1 s"
    for limit, div, name in [(60, 1, "s"), (3600, 60, "min"), (86400, 3600, "h"), (86400 * 365, 86400, "days")]:
        if s < limit:
            return f"{s / div:.0f} {name}"
    y = s / (86400 * 365)
    if y > 1.38e10:
        return "> age of universe"
    for big, word in [(1e9, "billion"), (1e6, "million"), (1e3, "k")]:
        if y >= big:
            return f"{y / big:.0f} {word} yr"
    return f"{y:.0f} yr"


def load_bench():
    p = C.RESULTS / "benchmark.csv"
    if not p.exists():
        return []
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    for r in rows:
        r["real_hs"] = float(r["real_hs"]) if r["real_hs"] else None
        r["bench_hs"] = float(r["bench_hs"]) if r["bench_hs"] else None
        r["salts"] = int(r["salts"]) if r["salts"] else 1
    return rows


def device_name():
    p = C.RESULTS / "device.txt"
    return p.read_text(encoding="utf-8").strip().replace("\n", " | ") if p.exists() else ""


# ---------------------------------------------------------------- fig1
def fig_speed(bench):
    rows = [r for r in bench if r["real_hs"]]
    if not rows:
        return
    rows.sort(key=lambda r: r["real_hs"])
    fig, ax = plt.subplots(figsize=(9, 0.5 * len(rows) + 1.5))
    y = np.arange(len(rows))
    ax.barh(y, [r["real_hs"] for r in rows], color=[GROUP_COLOR[r["group"]] for r in rows])
    ax.set_yticks(y, [r["name"] for r in rows])
    ax.set_xscale("log")
    ax.set_xlabel("Password candidates tried per second (single hash, log scale)")
    for yi, r in zip(y, rows):
        ax.text(r["real_hs"] * 1.15, yi, f"{r['real_hs']:,.0f}", va="center", fontsize=9)
    ax.set_xlim(right=max(r["real_hs"] for r in rows) * 40)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in GROUP_COLOR.values()]
    ax.legend(handles, GROUP_LABEL.values(), loc="lower right", fontsize=9)
    ax.set_title("Cracking throughput by algorithm on the same hardware\n" + device_name(), fontsize=11)
    fig.savefig(C.FIGURES / "fig1_hiz.png")
    plt.close(fig)


# ---------------------------------------------------------------- crack results
def load_cracks():
    out = {}
    for algo in C.ALGORITHMS:
        p = C.RESULTS / f"crack_{algo}.json"
        if p.exists():
            out[algo] = json.loads(p.read_text(encoding="utf-8"))
    return out


def fig_curve(cracks):
    if not cracks:
        return
    fig, ax = plt.subplots(figsize=(10, 5.5))
    tmax = 0
    for algo, r in cracks.items():
        n = r["n_users"]
        times = sorted(r["cracked"].values())
        end = r["phases"][-1]["end"]
        tmax = max(tmax, end)
        xs = [0] + [t for t in times for _ in (0, 1)] + [end]
        ys = [0]
        c = 0
        for _ in times:
            ys += [100 * c / n]
            c += 1
            ys += [100 * c / n]
        ys += [100 * c / n]
        group = C.ALGORITHMS[algo][2]
        ls = {"fast": "-", "salted": "--", "slow": ":"}[group]
        ax.plot(xs, ys, ls, lw=2, label=f"{r['name']}  ({100 * c / n:.0f}%)")
    ref = max(cracks.values(), key=lambda r: r["phases"][-1]["end"])  # tum butceyi kullanan (en yavas) algoritma
    for p in ref["phases"]:
        ax.axvspan(p["start"], p["end"], color="gray", alpha=0.06 if ref["phases"].index(p) % 2 else 0.0)
        _plab = {"F1": "dictionary", "F2": "+ rules", "F3": "hybrid", "F4": "mask (6 ch)"}.get(
            p["name"][:2], p["name"].split(" ", 1)[-1])
        ax.text((p["start"] + p["end"]) / 2, 104, _plab, fontsize=8, color="gray", ha="center")
    ax.set_xlabel("Elapsed time (s). Equal budget per attack stage; fast hashes finish stages early")
    ax.set_ylabel("Users cracked (%)")
    ax.set_ylim(0, 108)
    ax.legend(fontsize=8, loc="center right")
    ax.set_title(f"Same {ref['n_users']}-user database, same attack: how many passwords fell?", pad=18)
    fig.savefig(C.FIGURES / "fig2_kirma_egrisi.png")
    plt.close(fig)


def category_matrix(cracks, users):
    algos = list(cracks)
    M = np.zeros((len(algos), len(CAT_ORDER)))
    tot = Counter(u["category"] for u in users)
    for i, a in enumerate(algos):
        got = Counter(users[int(u)]["category"] for u in cracks[a]["cracked"])
        for j, c in enumerate(CAT_ORDER):
            M[i, j] = 100 * got[c] / max(tot[c], 1)
    return algos, M, tot


def fig_category(cracks, users):
    if not cracks:
        return
    algos, M, tot = category_matrix(cracks, users)
    fig, ax = plt.subplots(figsize=(9, 0.55 * len(algos) + 1.8))
    im = ax.imshow(M, cmap="RdYlGn_r", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(CAT_ORDER)), [f"{CAT_LABEL.get(c, c)}\n(n={tot[c]})" for c in CAT_ORDER], fontsize=9)
    ax.set_yticks(range(len(algos)), [cracks[a]["name"] for a in algos], fontsize=9)
    ax.grid(False)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f"{M[i, j]:.0f}%", ha="center", va="center", fontsize=9,
                    color="white" if M[i, j] > 75 or M[i, j] < 15 else "black")
    fig.colorbar(im, ax=ax, label="Crack rate (%)")
    ax.set_title("Crack rate: algorithm x password type")
    fig.savefig(C.FIGURES / "fig3_kategori.png")
    plt.close(fig)


# ---------------------------------------------------------------- fig4
CHARSETS = [("digits (10)", 10), ("lower (26)", 26), ("lower+dig (36)", 36),
            ("alnum (62)", 62), ("all ASCII (95)", 95)]
LENGTHS = list(range(6, 15, 2))


def fig_ttc(bench):
    by = {r["algo"]: r for r in bench if r["real_hs"]}
    picks = [a for a in ("md5", "bcrypt", "argon2id") if a in by]
    if not picks:
        return None
    fig, axes = plt.subplots(1, len(picks), figsize=(6.2 * len(picks), 4.6))
    axes = np.atleast_1d(axes)
    table = {}
    for ax, a in zip(axes, picks):
        rate = by[a]["real_hs"]
        T = np.array([[cs ** L / rate for L in LENGTHS] for _, cs in CHARSETS])  # tum uzay (en kotu durum)
        table[a] = T
        im = ax.imshow(np.log10(T + 1e-9), cmap="RdYlGn", vmin=0, vmax=12, aspect="auto")
        ax.set_xticks(range(len(LENGTHS)), [f"{L} ch" for L in LENGTHS])
        ax.set_yticks(range(len(CHARSETS)), [n for n, _ in CHARSETS] if ax is axes[0] else [""] * len(CHARSETS))
        ax.grid(False)
        for i in range(T.shape[0]):
            for j in range(T.shape[1]):
                ax.text(j, i, human_time(T[i, j]), ha="center", va="center", fontsize=8)
        ax.set_title(f"{by[a]['name']}\n({rate:,.0f} cand/s)", fontsize=10)
    fig.suptitle("Worst-case time to exhaust the FULL keyspace (single device, single hash)", fontsize=12, y=1.06)
    fig.savefig(C.FIGURES / "fig4_kirma_suresi.png")
    plt.close(fig)
    return table


# ---------------------------------------------------------------- fig5
def fig_cost():
    p = C.RESULTS / "bcrypt_cost.csv"
    if not p.exists():
        return None
    rows = [(int(r["cost"]), float(r["candidates_per_s"])) for r in csv.DictReader(open(p))]
    rows = [r for r in rows if r[1] > 0]
    if not rows:
        return None
    cs, sp = zip(*rows)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(cs, sp, "o-", lw=2, color=GROUP_COLOR["slow"], label="measured")
    ideal = [sp[0] / 2 ** (c - cs[0]) for c in cs]
    ax.plot(cs, ideal, "--", color="gray", label="ideal: each +1 cost = 2x slower")
    ax.set_yscale("log")
    ax.set_xlabel("bcrypt cost (log2 of rounds)")
    ax.set_ylabel("Candidates / s (single hash)")
    for c, s in rows:
        ax.annotate(f"{s:,.0f}", (c, s), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8)
    ax.legend()
    ax.set_title("Cost parameter: the defender can tune the attacker's throughput")
    fig.savefig(C.FIGURES / "fig5_bcrypt_cost.png")
    plt.close(fig)
    return rows


# ---------------------------------------------------------------- fig6
def fig_salt(users, bench):
    hu = (C.DATA / "hashes_sha256.txt")
    hs = (C.DATA / "hashes_sha256s.txt")
    if not (hu.exists() and hs.exists()):
        return None
    unsalted = hu.read_text().splitlines()
    salted = hs.read_text().splitlines()
    cnt = Counter(unsalted)
    shared = [(h, k) for h, k in cnt.most_common() if k > 1]
    pw_of = {}
    for u, h in zip(users, unsalted):
        pw_of[h] = u["password"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1.4, 1]})
    top = shared[:8]
    if top:
        a1.barh(range(len(top)), [k for _, k in top], color=GROUP_COLOR["fast"])
        a1.set_yticks(range(len(top)), [f"{h[:10]}...  ({pw_of[h]})" for h, _ in top], fontsize=8, family="monospace")
        a1.invert_yaxis()
        a1.set_xlabel("Number of users with this hash")
    a1.set_title(f"Unsalted SHA-256: {len(unsalted)} users, only {len(cnt)} distinct hashes\n"
                 f"{sum(k for _, k in shared)} users share a hash with someone else", fontsize=10)
    by = {r["algo"]: r for r in bench if r["real_hs"]}
    if "sha256" in by and "sha256s" in by:
        u_rate = by["sha256"]["real_hs"]                    # 1 tuz: her aday tum DB'ye karsi
        s_rate = by["sha256s"]["real_hs"] / by["sha256s"]["salts"]
        a2.bar(["Unsalted", "Salted"], [u_rate, s_rate], color=[GROUP_COLOR["fast"], GROUP_COLOR["salted"]])
        a2.set_yscale("log")
        a2.set_ylabel("Candidates/s against the whole DB")
        for x, v in enumerate([u_rate, s_rate]):
            a2.text(x, v * 1.2, f"{v:,.0f}", ha="center", fontsize=9)
        a2.set_ylim(top=u_rate * 6)
        a2.set_title(f"Salting slows the attack by the number of users ({len(salted)}x)\n"
                     f"and makes precomputed (rainbow) tables useless", fontsize=10)
    fig.savefig(C.FIGURES / "fig6_tuz.png")
    plt.close(fig)
    return len(unsalted), len(cnt), sum(k for _, k in shared)


# ---------------------------------------------------------------- summary
def write_summary(bench, cracks, users, ttc, cost, salt):
    L = ["# Hash Lab - Results summary", "", f"Device: {device_name()}", ""]
    if bench:
        L += ["## Experiment 1 - Throughput", "", "| Algorithm | Group | hashcat -b (H/s) | Our file (H/s) |", "|---|---|---:|---:|"]
        for r in sorted(bench, key=lambda r: -(r["real_hs"] or 0)):
            if not (r["real_hs"] or r["bench_hs"]):
                L.append(f"| {r['name']} | {r['group']} | n/a | n/a |")
                continue
            L.append(f"| {r['name']} | {r['group']} | {r['bench_hs'] or 0:,.0f} | {r['real_hs'] or 0:,.0f} |")
        L.append("")
    if cracks:
        algos, M, tot = category_matrix(cracks, users)
        L += ["## Experiment 2 - Cracking", "", "| Algorithm | Total | " + " | ".join(CAT_ORDER) + " |",
              "|---|---:|" + "---:|" * len(CAT_ORDER)]
        for i, a in enumerate(algos):
            r = cracks[a]
            L.append(f"| {r['name']} | {100 * len(r['cracked']) / r['n_users']:.0f}% | "
                     + " | ".join(f"{v:.0f}%" for v in M[i]) + " |")
        L.append("")
    if ttc:
        L += ["## Experiment 3 - Time to exhaust the keyspace", ""]
        for a, T in ttc.items():
            L += [f"### {C.ALGORITHMS[a][1]}", "", "| Charset | " + " | ".join(f"{x} ch" for x in LENGTHS) + " |",
                  "|---|" + "---|" * len(LENGTHS)]
            for (n, _), row in zip(CHARSETS, T):
                L.append(f"| {n} | " + " | ".join(human_time(v) for v in row) + " |")
            L.append("")
    if cost:
        L += ["## Experiment 4 - bcrypt cost", "", "| cost | cand/s |", "|---:|---:|"]
        L += [f"| {c} | {s:,.1f} |" for c, s in cost] + [""]
    if salt:
        L += ["## Experiment 5 - Salt", "", f"- {salt[0]} users, {salt[1]} distinct SHA-256 hashes when unsalted; "
              f"{salt[2]} users share a hash with someone else.", ""]
    (C.RESULTS / "summary.md").write_text("\n".join(L), encoding="utf-8")


def main():
    users = list(csv.DictReader(open(C.DATA / "users.csv", encoding="utf-8")))
    bench = load_bench()
    cracks = load_cracks()
    fig_speed(bench)
    fig_curve(cracks)
    fig_category(cracks, users)
    ttc = fig_ttc(bench)
    cost = fig_cost()
    salt = fig_salt(users, bench)
    write_summary(bench, cracks, users, ttc, cost, salt)
    print("[+] figures -> figures/, summary -> results/summary.md")
    for p in sorted(C.FIGURES.glob("*.png")):
        print("   ", p.name)


if __name__ == "__main__":
    main()

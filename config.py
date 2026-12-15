"""
Hash Lab - ortak ayarlar.

Hashcat yolunu burada ya da HASHCAT ortam degiskeniyle ver:
  Windows:  set HASHCAT=C:\\tools\\hashcat-7.1.2\\hashcat.exe
  Linux:    export HASHCAT=/usr/bin/hashcat
"""
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"          # uretilen hash'ler, parolalar (ground truth)
RESULTS = ROOT / "results"    # benchmark ve kirma sonuclari (CSV/JSON)
FIGURES = ROOT / "figures"    # sunum icin grafikler
WORDLISTS = ROOT / "wordlists"

for d in (DATA, RESULTS, FIGURES):
    d.mkdir(exist_ok=True)

# --- Hashcat -----------------------------------------------------------------
HASHCAT = os.environ.get("HASHCAT") or shutil.which("hashcat") or shutil.which("hashcat.exe") or "hashcat"


def hashcat_dir() -> Path:
    """Windows'ta hashcat kendi klasorunden calistirilmak ister (OpenCL/ klasoru icin)."""
    p = Path(HASHCAT)
    if p.is_file():
        return p.resolve().parent
    found = shutil.which(HASHCAT)
    return Path(found).resolve().parent if found else ROOT


def rules_file(names=("best66.rule", "best64.rule")) -> Path | None:
    """hashcat 7+ 'best66.rule', eski surumler 'best64.rule' kullanir."""
    for name in names:
        for d in (hashcat_dir() / "rules", Path("/usr/share/hashcat/rules"), WORDLISTS):
            if (d / name).exists():
                return d / name
    return None


# --- Algoritmalar --------------------------------------------------------------
# key -> (hashcat modu, sunumdaki isim, grup)
#   grup: "fast" = genel amacli hizli hash (parola icin YANLIS secim)
#         "salted" = tuzlu ama hala hizli
#         "slow" = parola icin tasarlanmis, maliyet parametreli KDF
ALGORITHMS = {
    "md5":       (0,     "MD5",                     "fast"),
    "sha1":      (100,   "SHA-1",                   "fast"),
    "ntlm":      (1000,  "NTLM (Windows)",          "fast"),
    "sha256":    (1400,  "SHA-256",                 "fast"),
    "sha512":    (1700,  "SHA-512",                 "fast"),
    "sha256s":   (1410,  "SHA-256 + salt",          "salted"),
    "pbkdf2":    (10900, "PBKDF2-SHA256 (10k it.)", "slow"),
    "bcrypt":    (3200,  "bcrypt (cost 10)",        "slow"),
    "scrypt":    (8900,  "scrypt (N=2^14)",         "slow"),
    "argon2id":  (34000, "Argon2id (64 MiB, t=3)",  "slow"),  # hashcat >= 7.0 gerekir
}

# Yavas algoritmalarin parametreleri (01_generate.py bunlari kullanir)
PBKDF2_ITER = 10_000
BCRYPT_COST = 10
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**14, 8, 1
ARGON2_M_KIB, ARGON2_T, ARGON2_P = 65536, 3, 1

# bcrypt maliyet olcekleme deneyi (Deney 4)
BCRYPT_COST_SERIES = [5, 6, 7, 8, 9, 10, 11, 12]

# --- Kullanici veri seti --------------------------------------------------------
N_USERS = 200
RANDOM_SEED = 374  # CENG374 :)

# Parola kategorileri ve oranlari (toplam 1.0)
CATEGORIES = {
    "yaygin":        0.35,  # sozlukte birebir var (123456, galatasaray ...)
    "kelime+sayi":   0.25,  # sozluk kelimesi + 2-4 rakam / ufak degisiklik -> kurallarla dusar
    "kisa_rastgele": 0.15,  # 6 karakter, kucuk harf + rakam -> mask saldirisiyla dusar
    "orta_rastgele": 0.15,  # 8 karakter, buyuk/kucuk/rakam
    "guclu":         0.10,  # 14+ karakter, tum yazilabilir karakterler
}

# Kirma fazlari (her biri icin sure butcesi, saniye)
PHASE_RUNTIME = int(os.environ.get("PHASE_RUNTIME", "120"))

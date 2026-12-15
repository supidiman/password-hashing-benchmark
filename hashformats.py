"""
Her algoritma icin parola -> hashcat'in bekledigi satir formati.
Sadece kendi urettigimiz test parolalari icin kullanilir.
"""
import base64
import hashlib
import os
import struct

import config as C


# ---- MD4 (NTLM icin). OpenSSL 3'te md4 kapali olabildigi icin saf Python. ----
def _md4(data: bytes) -> bytes:
    def lrot(x, n):
        x &= 0xFFFFFFFF
        return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF

    F = lambda x, y, z: (x & y) | (~x & z)
    G = lambda x, y, z: (x & y) | (x & z) | (y & z)
    H = lambda x, y, z: x ^ y ^ z

    msg = bytearray(data)
    ml = (8 * len(data)) & 0xFFFFFFFFFFFFFFFF
    msg.append(0x80)
    while len(msg) % 64 != 56:
        msg.append(0)
    msg += struct.pack("<Q", ml)

    a, b, c, d = 0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476
    for off in range(0, len(msg), 64):
        X = list(struct.unpack("<16I", msg[off:off + 64]))
        aa, bb, cc, dd = a, b, c, d
        for i in range(16):
            k = i
            s = (3, 7, 11, 19)[i % 4]
            if i % 4 == 0: a = lrot(a + F(b, c, d) + X[k], s)
            elif i % 4 == 1: d = lrot(d + F(a, b, c) + X[k], s)
            elif i % 4 == 2: c = lrot(c + F(d, a, b) + X[k], s)
            else: b = lrot(b + F(c, d, a) + X[k], s)
        for i in range(16):
            k = (i % 4) * 4 + i // 4
            s = (3, 5, 9, 13)[i % 4]
            if i % 4 == 0: a = lrot(a + G(b, c, d) + X[k] + 0x5A827999, s)
            elif i % 4 == 1: d = lrot(d + G(a, b, c) + X[k] + 0x5A827999, s)
            elif i % 4 == 2: c = lrot(c + G(d, a, b) + X[k] + 0x5A827999, s)
            else: b = lrot(b + G(c, d, a) + X[k] + 0x5A827999, s)
        order = [0, 8, 4, 12, 2, 10, 6, 14, 1, 9, 5, 13, 3, 11, 7, 15]
        for i in range(16):
            k = order[i]
            s = (3, 9, 11, 15)[i % 4]
            if i % 4 == 0: a = lrot(a + H(b, c, d) + X[k] + 0x6ED9EBA1, s)
            elif i % 4 == 1: d = lrot(d + H(a, b, c) + X[k] + 0x6ED9EBA1, s)
            elif i % 4 == 2: c = lrot(c + H(d, a, b) + X[k] + 0x6ED9EBA1, s)
            else: b = lrot(b + H(c, d, a) + X[k] + 0x6ED9EBA1, s)
        a, b, c, d = [(v + w) & 0xFFFFFFFF for v, w in zip((a, b, c, d), (aa, bb, cc, dd))]
    return struct.pack("<4I", a, b, c, d)


def _b64(b: bytes) -> str:
    return base64.b64encode(b).decode()


# ---- formatlar ----------------------------------------------------------------
def h_md5(pw: str) -> str:
    return hashlib.md5(pw.encode()).hexdigest()


def h_sha1(pw: str) -> str:
    return hashlib.sha1(pw.encode()).hexdigest()


def h_sha256(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def h_sha512(pw: str) -> str:
    return hashlib.sha512(pw.encode()).hexdigest()


def h_ntlm(pw: str) -> str:
    return _md4(pw.encode("utf-16-le")).hex()


def h_sha256s(pw: str) -> str:
    # hashcat -m 1410: sha256($pass.$salt) -> "hash:salt"
    salt = os.urandom(8).hex()
    return f"{hashlib.sha256((pw + salt).encode()).hexdigest()}:{salt}"


def h_pbkdf2(pw: str, iterations: int = C.PBKDF2_ITER) -> str:
    # hashcat -m 10900: sha256:iter:b64(salt):b64(dk)
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, iterations, 32)
    return f"sha256:{iterations}:{_b64(salt)}:{_b64(dk)}"


def h_bcrypt(pw: str, cost: int = C.BCRYPT_COST) -> str:
    import bcrypt
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt(cost)).decode()


def h_scrypt(pw: str) -> str:
    # hashcat -m 8900: SCRYPT:N:r:p:b64(salt):b64(dk)
    salt = os.urandom(16)
    dk = hashlib.scrypt(pw.encode(), salt=salt, n=C.SCRYPT_N, r=C.SCRYPT_R, p=C.SCRYPT_P,
                        maxmem=256 * 1024 * 1024, dklen=32)
    return f"SCRYPT:{C.SCRYPT_N}:{C.SCRYPT_R}:{C.SCRYPT_P}:{_b64(salt)}:{_b64(dk)}"


def h_argon2id(pw: str) -> str:
    # hashcat -m 34000: standart PHC formati $argon2id$v=19$m=..,t=..,p=..$salt$hash
    from argon2 import PasswordHasher
    ph = PasswordHasher(time_cost=C.ARGON2_T, memory_cost=C.ARGON2_M_KIB,
                        parallelism=C.ARGON2_P, hash_len=32, salt_len=16)
    return ph.hash(pw)


HASHERS = {
    "md5": h_md5, "sha1": h_sha1, "ntlm": h_ntlm, "sha256": h_sha256, "sha512": h_sha512,
    "sha256s": h_sha256s, "pbkdf2": h_pbkdf2, "bcrypt": h_bcrypt, "scrypt": h_scrypt,
    "argon2id": h_argon2id,
}


if __name__ == "__main__":
    # bilinen test vektorleri
    assert h_ntlm("password") == "8846f7eaee8fb117ad06bdd830b7586c", h_ntlm("password")
    assert h_md5("password") == "5f4dcc3b5aa765d61d8327deb882cf99"
    print("format testleri OK")

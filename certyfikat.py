"""Jednorazowy certyfikat TLS dla zdalnego zarządzania serwerem (0.3.0.21).

Moduł ssl z Pythona szyfruje połączenie, ale nie umie sam zrobić certyfikatu, a serwer ma działać na samym Pythonie, bez
dodatkowych bibliotek i programów. Tu powstaje więc klucz (krzywa P-256) i podpisany nim samym certyfikat. Serwer robi nowe przy
każdym starcie. Kto naprawdę jest po drugiej stronie, sprawdza hasło administratora (zarzadzanie.py), a nie ten certyfikat.
"""
import base64
import hashlib
import os
import secrets
import ssl
import tempfile

# krzywa P-256 (NIST FIPS 186-4)
P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
     0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)


def _add(a, b):
    """Suma punktów krzywej (None = punkt w nieskończoności)."""
    if a is None or b is None:
        return a or b
    if a[0] == b[0]:
        if (a[1] + b[1]) % P == 0:
            return None
        slope = (3 * a[0] * a[0] - 3) * pow(2 * a[1], -1, P)
    else:
        slope = (b[1] - a[1]) * pow(b[0] - a[0], -1, P)
    x = (slope * slope - a[0] - b[0]) % P
    return x, (slope * (a[0] - x) - a[1]) % P


def _multiply(k, point=G):
    out = None
    while k:
        if k & 1:
            out = _add(out, point)
        point = _add(point, point)
        k >>= 1
    return out


def _sign(d, data):
    """Podpis ECDSA z SHA-256: (r, s)."""
    digest = int.from_bytes(hashlib.sha256(data).digest(), "big")
    while True:
        k = secrets.randbelow(N - 1) + 1
        r = _multiply(k)[0] % N
        s = pow(k, -1, N) * (digest + r * d) % N
        if r and s:
            return r, s


# --- zapis DER ---------------------------------------------------------------
def _der(tag, *parts):
    body = b"".join(parts)
    size = len(body)
    if size < 128:
        return bytes([tag, size]) + body
    length = size.to_bytes((size.bit_length() + 7) // 8, "big")
    return bytes([tag, 0x80 | len(length)]) + length + body


def _seq(*parts):
    return _der(0x30, *parts)


def _int(value):
    return _der(0x02, value.to_bytes(value.bit_length() // 8 + 1, "big"))


def _bits(data):
    return _der(0x03, b"\0", data)


P256 = bytes.fromhex("06082a8648ce3d030107")                  # OID prime256v1
EC_KEY = bytes.fromhex("06072a8648ce3d0201")                  # OID id-ecPublicKey
ECDSA_SHA256 = _seq(bytes.fromhex("06082a8648ce3d040302"))    # OID ecdsa-with-SHA256
COMMON_NAME = bytes.fromhex("0603550403")                     # OID commonName


def _pem(kind, data):
    text = base64.encodebytes(data).decode().replace("\n", "")
    lines = "\n".join(text[i:i + 64] for i in range(0, len(text), 64))
    return f"-----BEGIN {kind}-----\n{lines}\n-----END {kind}-----\n"


def new_certificate():
    """Nowy klucz i certyfikat jako tekst PEM."""
    d = secrets.randbelow(N - 1) + 1
    x, y = _multiply(d)
    public = b"\4" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
    name = _seq(_der(0x31, _seq(COMMON_NAME, _der(0x0c, b"Miski LL"))))
    dates = _seq(_der(0x17, b"250101000000Z"), _der(0x17, b"491231235959Z"))
    body = _seq(_der(0xa0, _int(2)), _int(secrets.randbits(120) + 1), ECDSA_SHA256, name, dates, name,
                _seq(_seq(EC_KEY, P256), _bits(public)))
    r, s = _sign(d, body)
    key = _seq(_int(1), _der(0x04, d.to_bytes(32, "big")), _der(0xa0, P256), _der(0xa1, _bits(public)))
    return _pem("EC PRIVATE KEY", key) + _pem("CERTIFICATE", _seq(body, ECDSA_SHA256, _bits(_seq(_int(r), _int(s)))))


def server_context():
    """(SSLContext serwera z nowym certyfikatem, skrót SHA-256 tego certyfikatu)."""
    pem = new_certificate()
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    # ssl czyta klucz tylko z pliku: leży tam przez chwilę, w pliku dostępnym tylko dla konta serwera
    handle, path = tempfile.mkstemp(prefix="miski-ll-")
    try:
        with os.fdopen(handle, "w") as f:
            f.write(pem)
        context.load_cert_chain(path)
    finally:
        os.remove(path)
    return context, hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem[pem.index("-----BEGIN CERT"):])).digest()

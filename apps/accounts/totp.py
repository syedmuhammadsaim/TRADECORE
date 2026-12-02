import base64
import hashlib
import hmac
import secrets
import struct
import time


def generate_totp_secret(length: int = 20) -> str:
    raw = secrets.token_bytes(length)
    return base64.b32encode(raw).decode('ascii').rstrip('=')


def get_totp_token(secret: str, interval: int = 30, offset: int = 0) -> str:
    padded = secret.upper() + '=' * ((8 - len(secret) % 8) % 8)
    key = base64.b32decode(padded, casefold=True)
    counter = int(time.time() // interval) + offset
    msg = struct.pack('>Q', counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    pos = digest[-1] & 0x0F
    code = struct.unpack('>I', digest[pos:pos + 4])[0] & 0x7FFFFFFF
    return f"{code % 1000000:06d}"


def verify_totp_token(secret: str, token: str, window: int = 1) -> bool:
    if not secret or not token:
        return False
    token = token.strip()
    if not token.isdigit() or len(token) != 6:
        return False
    for offset in range(-window, window + 1):
        if secrets.compare_digest(get_totp_token(secret, offset=offset), token):
            return True
    return False


def generate_backup_codes(count: int = 6) -> list:
    return [f"{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}" for _ in range(count)]

"""FRIDAY's door: password hashes and session tokens, in plain Python (no web framework here).

You built the same door in the Week 8 solo lab, lab-s2v2-door ("Versus: FRIDAY's front door"). This file is that door's
password part, with the real round count. server/server.py puts it behind the web routes.
"""
import hashlib
import hmac
import secrets

ROUNDS = 600_000        # PBKDF2 rounds: what OWASP asks for with SHA-256. The tests turn it down so they run fast.
MIN_PASSWORD = 15       # deck s2-w8-d4, reel blender: at least 15 characters when a password is the only lock
SESSION_DAYS = 7        # deck s2-w8-d4, note cookie-flags: Max-Age=604800 is 7 days


def hash_password(password, salt=None):
    """Returns "salt_hex$hash_hex": a random salt and a slow, salted hash of the password. Never the password."""
    # TODO 1 (deck s2-w8-d4, fill check-pw, and your lab-s2v2-door): make the salt and the slow hash.
    #   salt = secrets.token_bytes(16) when no salt was given, like the lab's hash_password.
    #   The lab wrote PBKDF2 out by hand so it could run in the browser. Here Python's own does it:
    #       digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ROUNDS)
    #   Return salt.hex() + "$" + digest.hex(), exactly the lab's shape.
    if salt is None:
        salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ROUNDS)
    return salt.hex() + "$" + digest.hex()


def check_password(password, stored):
    """True when password blends into the same hash as the stored one."""
    # TODO 1, second half (deck s2-w8-d4, fill check-pw): split stored at "$", turn the salt back into bytes with
    #   bytes.fromhex(salt_hex), blend the typed password with hash_password(password, salt), and compare the two
    #   strings with hmac.compare_digest, never with ==.
    salt_hex, _ = stored.split("$", 1)
    salt = bytes.fromhex(salt_hex)
    candidate = hash_password(password, salt)
    return hmac.compare_digest(candidate, stored)


def new_token():
    """A wristband: 32 random bytes as 43 URL-safe characters (deck s2-w8-d4, note cookie-flags)."""
    return secrets.token_urlsafe(32)

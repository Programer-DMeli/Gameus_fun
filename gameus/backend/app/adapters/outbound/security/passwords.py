"""Hash de contraseñas y compatibilidad con las cuentas previas al hash."""
import hashlib
import hmac
import secrets


PASSWORD_SCHEME = "pbkdf2_sha256"
PASSWORD_ITERATIONS = 600_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_ITERATIONS)
    return f"{PASSWORD_SCHEME}${PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"


def is_legacy_password(stored: str) -> bool:
    return not stored.startswith(f"{PASSWORD_SCHEME}$")


def verify_password(password: str, stored: str) -> bool:
    if is_legacy_password(stored):
        return hmac.compare_digest(password.encode(), stored.encode())
    try:
        _, iterations, salt, expected = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations))
        return hmac.compare_digest(digest.hex(), expected)
    except ValueError:
        return False


class Pbkdf2Passwords:
    hash = staticmethod(hash_password)
    verify = staticmethod(verify_password)
    needs_upgrade = staticmethod(is_legacy_password)

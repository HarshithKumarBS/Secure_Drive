import base64
import hashlib
from cryptography.fernet import Fernet

def derive_fernet_key(password: str) -> bytes:
    hashed = hashlib.sha256(password.encode()).digest()
    return base64.urlsafe_b64encode(hashed)

def encrypt_key(file_key: bytes, master_password: str) -> bytes:
    f = Fernet(derive_fernet_key(master_password))
    return f.encrypt(file_key)

def decrypt_key(encrypted_file_key: bytes, master_password: str) -> bytes:
    f = Fernet(derive_fernet_key(master_password))
    return f.decrypt(encrypted_file_key)

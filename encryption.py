import secrets

class OneTimePad:
    @staticmethod
    def generate_key(length):
        return secrets.token_bytes(length)

    @staticmethod
    def encrypt(data, key):
        if isinstance(data, str):
            data = data.encode("utf-8")
        return bytes([p ^ k for p, k in zip(data, key)])

    @staticmethod
    def decrypt(ciphertext, key):
        # return bytes (do NOT decode)
        return bytes([c ^ k for c, k in zip(ciphertext, key)])

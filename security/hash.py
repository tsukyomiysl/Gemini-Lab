from pwdlib import PasswordHash
hasher = PasswordHash.recommended()

def hash_password(password : str) -> str:
    password_hash = hasher.hash(password)
    return password_hash

def verify_password(plain_password : str, current_password_hash: str) ->bool:
    is_valid = hasher.verify(plain_password, current_password_hash)
    return is_valid

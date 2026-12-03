import os, hashlib, hmac, secrets
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
SECRET_KEY=os.getenv('AIRLYTICS_SECRET_KEY','development-only-change-this-secret-before-deployment')
ALGORITHM='HS256'
def hash_password(password: str) -> str:
    salt=secrets.token_hex(16)
    digest=hashlib.pbkdf2_hmac('sha256',password.encode(),salt.encode(),240000).hex()
    return f'{salt}${digest}'
def verify_password(password: str, stored: str) -> bool:
    try:
        salt,digest=stored.split('$',1)
        check=hashlib.pbkdf2_hmac('sha256',password.encode(),salt.encode(),240000).hex()
        return hmac.compare_digest(check,digest)
    except Exception: return False
def create_token(user_id: int) -> str:
    expire=datetime.now(timezone.utc)+timedelta(hours=24)
    return jwt.encode({'sub':str(user_id),'exp':expire},SECRET_KEY,algorithm=ALGORITHM)
def decode_token(token: str):
    try: return jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
    except JWTError: return None

# app/auth_service.py
# 비밀번호 해싱과 JWT 토큰 발급/검증을 담당하는 파일입니다.

import os
from datetime import datetime, timedelta
from typing import Optional
# JWT 토큰 생성 및 검증에 사용합니다.
from jose import JWTError, jwt
# 비밀번호 해싱 컨텍스트를 제공합니다.
from passlib.context import CryptContext

# 토큰 서명에 사용하는 비밀 키입니다.
# 운영 환경에서는 반드시 .env 파일에서 강력한 랜덤 문자열로 설정하세요.
SECRET_KEY = os.getenv("SECRET_KEY", "coffee-secret-key-please-change-in-production")
ALGORITHM = "HS256"
# 토큰 유효 시간입니다. (24시간)
ACCESS_TOKEN_EXPIRE_HOURS = 24

# bcrypt 알고리즘으로 비밀번호를 해싱하는 컨텍스트입니다.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# 평문 비밀번호를 bcrypt 해시로 변환하여 반환합니다.
def hash_password(password: str) -> str:
    return pwd_context.hash(password)


# 입력된 평문 비밀번호가 저장된 해시와 일치하는지 확인합니다.
def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# 사용자 ID와 아이디를 담은 JWT 액세스 토큰을 생성합니다.
def create_access_token(user_id: int, username: str) -> str:
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    # sub 필드에 사용자 ID를 문자열로 저장합니다 (JWT 표준 관례).
    payload = {"sub": str(user_id), "username": username, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


# JWT 토큰을 검증하고 페이로드 딕셔너리를 반환합니다.
# 유효하지 않은 토큰이면 None을 반환합니다.
def decode_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None

# app/schemas.py
# FastAPI 요청·응답 데이터 구조를 Pydantic으로 정의하는 파일입니다.

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict


# ── 챗봇 / 장바구니 스키마 ────────────────────────────────────────

# 사용자가 챗봇에 보내는 요청 데이터 구조입니다.
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="사용자 입력 메시지")
    top_k: int = Field(default=3, ge=1, le=5, description="추천 메뉴 개수")


# 장바구니에 담을 때 사용하는 요청 데이터 구조입니다.
class CartAddRequest(BaseModel):
    menu_id: int = Field(..., description="메뉴 ID")
    temperature: str = Field(default="ice", description="온도 옵션")
    quantity: int = Field(default=1, ge=1, le=20, description="수량")
    option_note: str = Field(default="", description="추가 옵션")


# ── 회원 인증 스키마 ─────────────────────────────────────────────

# 회원가입 요청 데이터입니다.
class UserCreate(BaseModel):
    username: str = Field(..., min_length=2, max_length=50, description="아이디")
    email: str = Field(..., description="이메일")
    password: str = Field(..., min_length=4, max_length=100, description="비밀번호")


# 로그인 요청 데이터입니다.
class UserLogin(BaseModel):
    username: str = Field(..., min_length=1, description="아이디")
    password: str = Field(..., min_length=1, description="비밀번호")


# 회원 정보 응답 데이터입니다.
# from_attributes=True 는 SQLAlchemy ORM 객체를 Pydantic이 직접 읽을 수 있게 합니다.
class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    created_at: datetime


# 로그인·회원가입 성공 시 반환하는 토큰 응답입니다.
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ── 주문 내역 스키마 ─────────────────────────────────────────────

# 주문 내 개별 메뉴 항목 응답입니다.
class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    menu_name: str
    temperature: str
    quantity: int
    price: int
    subtotal: int
    option_note: str


# 주문 전체 응답입니다. items 필드로 OrderItemOut 목록을 포함합니다.
class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    total_amount: int
    status: str
    created_at: datetime
    items: List[OrderItemOut]

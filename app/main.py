# app/main.py
# FastAPI 애플리케이션 진입점입니다.
# 라우터(엔드포인트)를 정의하고 서비스 함수를 연결합니다.

from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, Request, Depends, HTTPException, Header
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

# 요청·응답 스키마를 불러옵니다.
from app.schemas import (
    ChatRequest, CartAddRequest,
    UserCreate, UserLogin, TokenResponse,
    OrderOut,
)
# 메뉴 데이터와 주문 처리 함수를 불러옵니다.
from app.menu_data import COFFEE_MENU, TASTE_KEYWORDS
from app.order_service import CART, add_to_cart, cart_total, clear_cart, extract_quantity, extract_temperature, find_menus
# PyTorch 의도 분류 함수를 불러옵니다.
from app.torch_model import predict_intent
# OpenAI 응답 생성 함수를 불러옵니다.
from app.openai_service import generate_chat_answer, is_openai_ready
# DB 세션·모델·CRUD 함수를 불러옵니다.
from app.database import get_db, SessionLocal
from app.models import Base
from app.crud import (
    get_user_by_username, get_user_by_email, create_user,
    seed_menus, create_order, get_orders_by_user,
)
# 비밀번호 검증과 JWT 함수를 불러옵니다.
from app.auth_service import verify_password, create_access_token, decode_token

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="Coffee Order AI Chatbot",
    description="FastAPI + OpenAI + PyTorch + SQLAlchemy 커피 주문 챗봇",
    version="2.0.0",
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


# 앱 시작 시 DB 테이블을 생성하고 메뉴 시드 데이터를 삽입합니다.
@app.on_event("startup")
def startup():
    from app.database import engine
    # Base에 등록된 모든 모델의 테이블을 생성합니다. 이미 있으면 건너뜁니다.
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # 메뉴 테이블이 비어 있을 때만 초기 데이터를 삽입합니다.
        seed_menus(db, COFFEE_MENU)
    finally:
        db.close()


# Authorization 헤더에서 JWT 토큰을 읽어 페이로드를 반환하는 의존성 함수입니다.
# 로그인하지 않은 요청도 허용할 때 사용합니다 (Optional 인증).
def get_optional_user(authorization: Optional[str] = Header(None)) -> Optional[dict]:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.split(" ", 1)[1]
    return decode_token(token)


# ── 기본 페이지 ──────────────────────────────────────────────────

@app.get("/")
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "app_title": "Coffee Order AI"})


@app.get("/api/health")
def health():
    return {"status": "ok", "openai_ready": is_openai_ready()}


@app.get("/api/menu")
def menu():
    return {"menus": COFFEE_MENU, "taste_keywords": TASTE_KEYWORDS}


# ── 회원 인증 API ────────────────────────────────────────────────

# 회원가입 엔드포인트입니다.
# 아이디·이메일 중복을 확인하고 DB에 저장 후 JWT 토큰을 반환합니다.
@app.post("/api/auth/register", response_model=TokenResponse)
def register(data: UserCreate, db: Session = Depends(get_db)):
    if get_user_by_username(db, data.username):
        raise HTTPException(status_code=400, detail="이미 사용 중인 아이디입니다.")
    if get_user_by_email(db, data.email):
        raise HTTPException(status_code=400, detail="이미 등록된 이메일입니다.")
    user = create_user(db, data.username, data.email, data.password)
    token = create_access_token(user.id, user.username)
    return {"access_token": token, "token_type": "bearer", "user": user}


# 로그인 엔드포인트입니다.
# 아이디와 비밀번호를 검증하고 JWT 토큰을 반환합니다.
@app.post("/api/auth/login", response_model=TokenResponse)
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = get_user_by_username(db, data.username)
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="아이디 또는 비밀번호가 올바르지 않습니다.")
    token = create_access_token(user.id, user.username)
    return {"access_token": token, "token_type": "bearer", "user": user}


# 현재 로그인한 사용자 정보를 반환하는 엔드포인트입니다.
@app.get("/api/auth/me")
def me(current_user: Optional[dict] = Depends(get_optional_user), db: Session = Depends(get_db)):
    if not current_user:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")
    user = get_user_by_username(db, current_user["username"])
    if not user:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
    return {"id": user.id, "username": user.username, "email": user.email}


# ── 주문 내역 API ────────────────────────────────────────────────

# 로그인한 사용자의 주문 내역을 반환하는 엔드포인트입니다.
@app.get("/api/orders", response_model=List[OrderOut])
def orders(
    current_user: Optional[dict] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    if not current_user:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다.")
    return get_orders_by_user(db, int(current_user["sub"]))


# ── 챗봇 API ────────────────────────────────────────────────────

@app.post("/api/chat")
def chat(request_data: ChatRequest):
    message = request_data.message
    intent, confidence = predict_intent(message)
    recommendations = find_menus(message, top_k=request_data.top_k)
    temperature = extract_temperature(message)
    quantity = extract_quantity(message)
    system_context = (
        f"예측 의도: {intent}\n"
        f"신뢰도: {confidence:.2f}\n"
        f"추천 메뉴: {', '.join(menu['name'] for menu in recommendations)}\n"
        f"온도 옵션: {temperature}\n"
        f"수량: {quantity}\n"
        f"장바구니 합계: {cart_total()}원"
    )
    ai_message = generate_chat_answer(message, system_context)
    if intent == "order" and recommendations:
        ai_message += f"\n\n'{recommendations[0]['name']}' 메뉴를 장바구니에 담으려면 추천 카드의 담기 버튼을 눌러주세요."
    return {
        "message": ai_message,
        "intent": intent,
        "confidence": round(confidence, 3),
        "recommendations": recommendations,
        "temperature": temperature,
        "quantity": quantity,
        "cart": CART,
        "total": cart_total(),
    }


# ── 장바구니 API ─────────────────────────────────────────────────

@app.post("/api/cart/add")
def cart_add(request_data: CartAddRequest):
    result = add_to_cart(request_data.menu_id, request_data.temperature, request_data.quantity, request_data.option_note)
    return JSONResponse(result)


@app.get("/api/cart")
def cart_get():
    return {"cart": CART, "total": cart_total()}


@app.post("/api/cart/clear")
def cart_clear():
    clear_cart()
    return {"ok": True, "cart": CART, "total": cart_total()}


# ── 결제 API ────────────────────────────────────────────────────

# 결제 엔드포인트입니다.
# 장바구니 내용을 DB에 저장하고 장바구니를 초기화합니다.
# 로그인한 사용자면 주문에 user_id를 연결하고, 비회원이면 user_id=None으로 저장합니다.
@app.post("/api/checkout")
def checkout(
    current_user: Optional[dict] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    if not CART:
        return {"ok": False, "message": "장바구니가 비어 있습니다."}
    # 로그인 여부에 따라 user_id를 결정합니다.
    user_id = int(current_user["sub"]) if current_user else None
    # 주문·결제 정보를 DB에 저장합니다.
    order = create_order(db, CART, cart_total(), user_id)
    # 결제 완료 후 장바구니를 비웁니다.
    clear_cart()
    login_tip = "" if current_user else " (로그인하면 주문 내역을 저장할 수 있습니다)"
    return {
        "ok": True,
        "message": f"데모 결제가 완료되었습니다. 주문번호: {order.id}{login_tip}",
        "order_id": order.id,
        "cart": CART,
        "total": order.total_amount,
    }

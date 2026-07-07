# app/crud.py
# 데이터베이스 CRUD(생성·조회·수정·삭제) 로직을 담당하는 파일입니다.
# 라우터(main.py)에서 직접 DB를 건드리지 않고 이 함수들을 호출합니다.

import json
from typing import List, Optional
from sqlalchemy.orm import Session
from app.models import User, Menu, Order, OrderItem, Payment
from app.auth_service import hash_password


# ── User CRUD ────────────────────────────────────────────────────

# 아이디로 회원을 조회합니다. 없으면 None을 반환합니다.
def get_user_by_username(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).first()


# 이메일로 회원을 조회합니다. 없으면 None을 반환합니다.
def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


# 새 회원을 생성하여 DB에 저장하고 반환합니다.
def create_user(db: Session, username: str, email: str, password: str) -> User:
    # 비밀번호를 해시 처리하여 저장합니다. 평문 비밀번호는 절대 저장하지 않습니다.
    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# ── Menu CRUD ────────────────────────────────────────────────────

# 메뉴 테이블이 비어 있을 때 menu_data.py 의 데이터를 초기 삽입합니다.
# 앱 시작 시 한 번만 실행됩니다.
def seed_menus(db: Session, menu_data: list) -> None:
    if db.query(Menu).count() == 0:
        for item in menu_data:
            menu = Menu(
                id=item["id"],
                name=item["name"],
                category=item["category"],
                # 리스트는 JSON 문자열로 직렬화하여 Text 컬럼에 저장합니다.
                temperature_json=json.dumps(item["temperature"], ensure_ascii=False),
                taste_tags_json=json.dumps(item["taste_tags"], ensure_ascii=False),
                description=item["description"],
                price=item["price"],
            )
            db.add(menu)
        db.commit()


# 전체 메뉴 목록을 반환합니다.
def get_all_menus(db: Session) -> List[Menu]:
    return db.query(Menu).all()


# ── Order CRUD ────────────────────────────────────────────────────

# 장바구니 내용을 받아 Order, OrderItem, Payment 레코드를 한 번에 생성합니다.
def create_order(
    db: Session,
    cart: list,
    total: int,
    user_id: Optional[int] = None,
) -> Order:
    # 주문 헤더를 먼저 생성합니다.
    order = Order(user_id=user_id, total_amount=total, status="completed")
    db.add(order)
    # flush()로 commit 없이 order.id 를 확보합니다.
    db.flush()

    # 장바구니의 각 항목을 OrderItem으로 저장합니다.
    for cart_item in cart:
        item = OrderItem(
            order_id=order.id,
            menu_id=cart_item["menu_id"],
            menu_name=cart_item["name"],
            temperature=cart_item["temperature"],
            quantity=cart_item["quantity"],
            price=cart_item["price"],
            subtotal=cart_item["subtotal"],
            option_note=cart_item.get("option_note", ""),
        )
        db.add(item)

    # 결제 정보를 저장합니다. 데모이므로 status는 demo_completed입니다.
    payment = Payment(
        order_id=order.id,
        amount=total,
        status="demo_completed",
    )
    db.add(payment)
    db.commit()
    db.refresh(order)
    return order


# 특정 회원의 주문 내역을 최신순으로 반환합니다.
def get_orders_by_user(db: Session, user_id: int) -> List[Order]:
    return (
        db.query(Order)
        .filter(Order.user_id == user_id)
        .order_by(Order.created_at.desc())
        .all()
    )

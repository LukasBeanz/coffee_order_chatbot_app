# app/models.py
# SQLAlchemy ORM 모델을 정의하는 파일입니다.
# 각 클래스가 데이터베이스 테이블 하나와 1:1로 대응됩니다.

import json
from datetime import datetime
# Column, Integer 등 컬럼 타입을 불러옵니다.
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
# 테이블 간 관계를 정의하기 위해 relationship을 불러옵니다.
from sqlalchemy.orm import relationship
# 모든 모델이 상속받을 Base 클래스를 불러옵니다.
from app.database import Base


# 회원 정보를 저장하는 테이블입니다.
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    # 아이디는 중복될 수 없습니다.
    username = Column(String(50), unique=True, nullable=False, index=True)
    # 이메일도 중복될 수 없습니다.
    email = Column(String(100), unique=True, nullable=False, index=True)
    # 비밀번호는 반드시 해시 처리된 값으로 저장합니다.
    password_hash = Column(String(256), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # 한 회원이 여러 주문을 가질 수 있습니다 (1:N).
    orders = relationship("Order", back_populates="user")


# 메뉴 정보를 저장하는 테이블입니다.
# 앱 시작 시 menu_data.py 의 COFFEE_MENU 데이터를 시드합니다.
class Menu(Base):
    __tablename__ = "menus"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    category = Column(String(50))
    # 리스트를 JSON 문자열로 직렬화하여 저장합니다.
    temperature_json = Column(Text)
    taste_tags_json = Column(Text)
    description = Column(Text)
    price = Column(Integer)

    # ORM 객체에서 파이썬 리스트로 바로 접근할 수 있는 프로퍼티입니다.
    @property
    def temperature(self):
        return json.loads(self.temperature_json or "[]")

    @property
    def taste_tags(self):
        return json.loads(self.taste_tags_json or "[]")


# 주문 헤더 정보를 저장하는 테이블입니다.
class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    # 비회원 주문도 허용하므로 nullable=True 입니다.
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    total_amount = Column(Integer, default=0)
    # pending(대기) / completed(완료) / cancelled(취소)
    status = Column(String(20), default="completed")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="orders")
    # 주문에 속한 개별 메뉴 항목들입니다.
    items = relationship("OrderItem", back_populates="order")
    # 주문당 결제 정보는 하나입니다 (1:1).
    payment = relationship("Payment", back_populates="order", uselist=False)


# 주문에 포함된 개별 메뉴 항목을 저장하는 테이블입니다.
class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    menu_id = Column(Integer)
    menu_name = Column(String(100))
    temperature = Column(String(10))
    quantity = Column(Integer)
    price = Column(Integer)
    subtotal = Column(Integer)
    option_note = Column(String(200), default="")

    order = relationship("Order", back_populates="items")


# 결제 정보를 저장하는 테이블입니다.
class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), unique=True)
    amount = Column(Integer)
    # 데모 서비스이므로 status는 항상 demo_completed 입니다.
    status = Column(String(20), default="demo_completed")
    created_at = Column(DateTime, default=datetime.utcnow)

    order = relationship("Order", back_populates="payment")

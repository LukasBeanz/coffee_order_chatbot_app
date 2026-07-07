# app/database.py
# SQLAlchemy 엔진, 세션, Base 클래스를 설정하는 파일입니다.

import os
# SQLAlchemy 핵심 엔진 생성 함수를 불러옵니다.
from sqlalchemy import create_engine
# 세션 팩토리를 만들기 위해 sessionmaker를 불러옵니다.
from sqlalchemy.orm import sessionmaker, declarative_base

# 데이터베이스 파일 경로를 환경 변수에서 읽습니다.
# 없으면 프로젝트 루트에 coffee_shop.db 파일을 생성합니다.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./coffee_shop.db")

# SQLite는 멀티스레드 환경에서 check_same_thread=False 가 필요합니다.
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

# 세션 객체를 생성하는 팩토리입니다.
# autocommit=False 이므로 명시적으로 commit()을 호출해야 반영됩니다.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 모든 ORM 모델이 상속받을 기본 클래스입니다.
Base = declarative_base()


# FastAPI 의존성 주입에서 사용하는 DB 세션 제공 함수입니다.
# yield를 사용하여 요청이 끝나면 세션을 자동으로 닫습니다.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

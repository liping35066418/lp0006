from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text, Date
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from pathlib import Path
from app.config import config, BASE_DIR

DB_PATH = BASE_DIR / config["database"]["path"]
DB_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    DB_URL,
    echo=config["database"]["echo"],
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Room(Base):
    __tablename__ = "rooms"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False)
    capacity = Column(Integer, nullable=False)
    hourly_rate = Column(Float, nullable=False)
    status = Column(String(20), default="active")

    orders = relationship("Order", back_populates="room")


class Movie(Base):
    __tablename__ = "movies"
    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    genre = Column(String(50))
    duration_min = Column(Integer)
    release_year = Column(Integer)
    rating = Column(Float)
    country = Column(String(50))

    plays = relationship("MoviePlay", back_populates="movie")


class Snack(Base):
    __tablename__ = "snacks"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    category = Column(String(50))
    cost_price = Column(Float, nullable=False)
    sale_price = Column(Float, nullable=False)
    stock = Column(Integer, default=0)
    status = Column(String(20), default="active")

    order_items = relationship("OrderItem", back_populates="snack")


class Member(Base):
    __tablename__ = "members"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False)
    phone = Column(String(20))
    gender = Column(String(10))
    join_date = Column(Date, nullable=False)
    level = Column(String(20), default="普通")
    balance = Column(Float, default=0.0)
    total_consumption = Column(Float, default=0.0)
    last_visit = Column(Date)
    total_visits = Column(Integer, default=0)

    orders = relationship("Order", back_populates="member")
    recharges = relationship("MemberRecharge", back_populates="member")


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True)
    order_no = Column(String(30), unique=True, nullable=False)
    room_id = Column(Integer, ForeignKey("rooms.id"))
    member_id = Column(Integer, ForeignKey("members.id"), nullable=True)
    is_member = Column(Boolean, default=False)
    customer_type = Column(String(20), default="散客")
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    hours = Column(Float, nullable=False)
    room_fee = Column(Float, nullable=False)
    items_total = Column(Float, default=0.0)
    discount = Column(Float, default=0.0)
    total_amount = Column(Float, nullable=False)
    pay_method = Column(String(20))
    status = Column(String(20), default="已完成")
    created_at = Column(DateTime, nullable=False)
    remark = Column(Text)

    room = relationship("Room", back_populates="orders")
    member = relationship("Member", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    plays = relationship("MoviePlay", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    snack_id = Column(Integer, ForeignKey("snacks.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    unit_cost = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False)
    profit = Column(Float, nullable=False)

    order = relationship("Order", back_populates="items")
    snack = relationship("Snack", back_populates="order_items")


class MoviePlay(Base):
    __tablename__ = "movie_plays"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    movie_id = Column(Integer, ForeignKey("movies.id"), nullable=False)
    play_time = Column(DateTime, nullable=False)
    watched_minutes = Column(Integer, default=0)

    order = relationship("Order", back_populates="plays")
    movie = relationship("Movie", back_populates="plays")


class MemberRecharge(Base):
    __tablename__ = "member_recharges"
    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    recharge_date = Column(DateTime, nullable=False)
    amount = Column(Float, nullable=False)
    bonus = Column(Float, default=0.0)
    pay_method = Column(String(20))
    operator = Column(String(50))

    member = relationship("Member", back_populates="recharges")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

"""Database models for Sovereignty by Design"""
from sqlalchemy import Column, Integer, String, Float, Boolean, Text, ForeignKey, DateTime, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime
import secrets
import hashlib

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, nullable=True)
    tier = Column(String, default="trial", nullable=False)
    status = Column(String, default="active", nullable=False)
    
    trial_start_date = Column(DateTime, nullable=True)
    trial_end_date = Column(DateTime, nullable=True)
    subscription_start_date = Column(DateTime, nullable=True)
    current_cycle_end_date = Column(DateTime, nullable=True)
    payment_method = Column(String, nullable=True)
    
    preferred_tone = Column(String, default="direct")
    preferred_pacing = Column(String, default="medium")
    current_focus = Column(String, default="inner-work")
    jurisdiction = Column(String, nullable=True)
    red_lines = Column(Text, nullable=True)
    
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    api_keys = relationship("APIKey", back_populates="user")
    usage_logs = relationship("UsageLog", back_populates="user")
    payments = relationship("Payment", back_populates="user")


class APIKey(Base):
    __tablename__ = "api_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    key_hash = Column(String, unique=True, nullable=False)
    key_prefix = Column(String, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_used_at = Column(DateTime, nullable=True)
    
    user = relationship("User", back_populates="api_keys")
    
    @staticmethod
    def generate_key():
        key = f"sk_live_{secrets.token_urlsafe(32)}"
        return key
    
    @staticmethod
    def hash_key(key: str):
        return hashlib.sha256(key.encode()).hexdigest()


class UsageLog(Base):
    __tablename__ = "usage_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    conversation_id = Column(String, nullable=True)
    message_count = Column(Integer, default=1)
    tokens_used = Column(Integer, nullable=True)
    model_used = Column(String, default="claude-sonnet-4-20250514")
    request_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    response_timestamp = Column(DateTime, nullable=True)
    error = Column(Text, nullable=True)
    
    user = relationship("User", back_populates="usage_logs")


class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Float, nullable=False)
    payment_method = Column(String, nullable=False)
    payment_identifier = Column(String, nullable=True)
    cycle_start_date = Column(DateTime, nullable=False)
    cycle_end_date = Column(DateTime, nullable=False)
    status = Column(String, default="confirmed")
    confirmed_at = Column(DateTime, nullable=True)
    confirmed_by = Column(String, default="admin")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    user = relationship("User", back_populates="payments")


DATABASE_URL = "sqlite:///./sovereignty.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

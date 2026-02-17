"""Authentication and usage tracking"""
from fastapi import Header, HTTPException, Depends
from sqlalchemy.orm import Session
from datetime import datetime
from database import get_db, User, APIKey, UsageLog
import hashlib


def verify_api_key(authorization: str = Header(...), db: Session = Depends(get_db)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format")
    
    api_key = authorization.replace("Bearer ", "")
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    
    db_key = db.query(APIKey).filter(APIKey.key_hash == key_hash).first()
    if not db_key or not db_key.is_active:
        raise HTTPException(status_code=401, detail="Invalid or inactive API key")
    
    user = db.query(User).filter(User.id == db_key.user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    if user.status == "expired":
        raise HTTPException(status_code=403, detail={
            "error": "trial_expired",
            "message": "Your trial has ended. Subscribe for $30/month to continue."
        })
    
    if user.status == "paused":
        raise HTTPException(status_code=403, detail={
            "error": "subscription_paused",
            "message": "Your subscription cycle ended. Send $30 to reactivate."
        })
    
    db_key.last_used_at = datetime.utcnow()
    db.commit()
    
    return user


def check_usage_limits(user: User, db: Session):
    if user.tier == "paid":
        return {"allowed": True, "messages_remaining": "unlimited", "tier": "paid"}
    
    if user.tier == "trial":
        if user.trial_end_date and datetime.utcnow() > user.trial_end_date:
            user.status = "expired"
            db.commit()
            raise HTTPException(status_code=403, detail={
                "error": "trial_expired",
                "message": "Your 7-day trial has ended. Subscribe for $30/month to continue."
            })
        
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        messages_today = db.query(UsageLog).filter(
            UsageLog.user_id == user.id,
            UsageLog.request_timestamp >= today_start
        ).count()
        
        if messages_today >= 10:
            raise HTTPException(status_code=429, detail={
                "error": "daily_limit_exceeded",
                "message": "You've reached your daily limit of 10 messages. Resets at midnight UTC."
            })
        
        return {
            "allowed": True,
            "messages_remaining": 10 - messages_today,
            "messages_used_today": messages_today,
            "tier": "trial"
        }


def log_usage(user_id: int, tokens_used: int, db: Session, conversation_id: str = None, error: str = None):
    usage = UsageLog(
        user_id=user_id,
        conversation_id=conversation_id,
        tokens_used=tokens_used,
        response_timestamp=datetime.utcnow(),
        error=error
    )
    db.add(usage)
    db.commit()
    return usage

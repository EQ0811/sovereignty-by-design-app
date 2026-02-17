"""Sovereignty by Design - Main Application"""
from fastapi import FastAPI, HTTPException, Header, File, UploadFile, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
import anthropic
from datetime import datetime, timedelta
from pathlib import Path
import PyPDF2
import docx
import io
import secrets
import sys
import os
import pytesseract
from pdf2image import convert_from_bytes
from PIL import Image

# Add app directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

from database import get_db, init_db, User, APIKey
from auth import verify_api_key, check_usage_limits, log_usage
from governance import build_system_prompt, detect_creator_passkey

app = FastAPI(
    title="Sovereignty by Design API",
    description="Sovereign-aligned intelligence interface",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ═══════════════════════════════════════════════════════════════
# ADMIN CONFIGURATION
# ═══════════════════════════════════════════════════════════════
ADMIN_KEY = "admin_sovereign_2026"

# ═══════════════════════════════════════════════════════════════
# MODELS
# ═══════════════════════════════════════════════════════════════

class SignupRequest(BaseModel):
    email: str
    username: str = None

class SignupResponse(BaseModel):
    api_key: str
    user_id: int
    email: str
    tier: str
    trial_end_date: str
    message: str

class ChatRequest(BaseModel):
    message: str
    conversation_id: str = None
    conversation_history: list = []

class ChatResponse(BaseModel):
    response: str
    conversation_id: str = None
    tokens_used: int
    messages_remaining: str
    tier: str
    creator_mode_active: bool = False

class UsageResponse(BaseModel):
    tier: str
    status: str
    messages_used_today: int = None
    messages_remaining: str
    trial_end_date: str = None
    days_until_expiry: int = None

class PersonalizationRequest(BaseModel):
    preferred_tone: str = None
    preferred_pacing: str = None
    current_focus: str = None
    jurisdiction: str = None
    red_lines: str = None

class UploadResponse(BaseModel):
    filename: str
    text_content: str
    pages: int = None
    word_count: int

# ═══════════════════════════════════════════════════════════════
# ADMIN MODELS
# ═══════════════════════════════════════════════════════════════

class AdminVerifyRequest(BaseModel):
    admin_key: str

class AdminVerifyResponse(BaseModel):
    success: bool
    message: str = None

class AdminUserResponse(BaseModel):
    id: int
    email: str
    tier: str
    status: str
    messages_today: int
    trial_end_date: str = None

class AdminUpgradeRequest(BaseModel):
    user_id: int

class AdminUpgradeResponse(BaseModel):
    success: bool
    message: str

# ═══════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def extract_text_from_file(file: UploadFile) -> tuple:
    """
    Extract text from PDF, DOCX, or TXT files.
    Returns: (text_content, metadata_dict)
    """
    content = file.file.read()
    filename = file.filename.lower()
    
    metadata = {"filename": file.filename, "pages": None}
    
    try:
        if filename.endswith('.pdf'):
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            metadata["pages"] = len(pdf_reader.pages)
            
            # If extraction failed or returned very little text, use OCR
            if len(text.strip()) < 50:
                try:
                    images = convert_from_bytes(content)
                    text = ""
                    for image in images:
                        text += pytesseract.image_to_string(image) + "\n"
                except Exception as ocr_error:
                    raise HTTPException(status_code=500, detail=f"OCR failed: {str(ocr_error)}")
            
        elif filename.endswith('.docx'):
            doc = docx.Document(io.BytesIO(content))
            text = "\n".join([para.text for para in doc.paragraphs])
            metadata["pages"] = len(doc.paragraphs)
            
        elif filename.endswith('.txt'):
            text = content.decode('utf-8')
            
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type. Use PDF, DOCX, or TXT")
        
        metadata["word_count"] = len(text.split())
        return text, metadata
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error extracting text: {str(e)}")

def get_anthropic_key():
    """Get Anthropic API key from environment variable"""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500, 
            detail="Anthropic API key not configured. Set ANTHROPIC_API_KEY environment variable."
        )
    return api_key

def verify_admin_key(admin_key: str = Header(None)):
    """Verify admin key from request headers"""
    if admin_key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Invalid admin key")
    return True

# ═══════════════════════════════════════════════════════════════
# STARTUP
# ═══════════════════════════════════════════════════════════════

@app.on_event("startup")
def startup_event():
    init_db()
    print("✓ Database initialized")
    print("✓ Sovereignty by Design API is running")
    print("✓ Governance prompts loaded")
    print(f"✓ Admin panel available at /admin_dashboard.html")

# ═══════════════════════════════════════════════════════════════
# PUBLIC ENDPOINTS
# ═══════════════════════════════════════════════════════════════

from fastapi.responses import FileResponse

@app.get("/", include_in_schema=False)
def root():
    return FileResponse("enhanced_interface.html")


@app.get("/health")
def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

@app.post("/api/signup", response_model=SignupResponse)
def signup(request: SignupRequest, db: Session = Depends(get_db)):
    # Check if email exists
    existing_user = db.query(User).filter(User.email == request.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    if request.username:
        existing_username = db.query(User).filter(User.username == request.username).first()
        if existing_username:
            raise HTTPException(status_code=400, detail="Username already taken")
    
    # Create user
    now = datetime.utcnow()
    trial_end = now + timedelta(days=7)
    
    user = User(
        email=request.email,
        username=request.username,
        tier="trial",
        status="active",
        trial_start_date=now,
        trial_end_date=trial_end
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Generate API key
    api_key = APIKey.generate_key()
    key_hash = APIKey.hash_key(api_key)
    key_prefix = api_key[:12]
    
    db_key = APIKey(
        user_id=user.id,
        key_hash=key_hash,
        key_prefix=key_prefix
    )
    db.add(db_key)
    db.commit()
    
    return SignupResponse(
        api_key=api_key,
        user_id=user.id,
        email=user.email,
        tier=user.tier,
        trial_end_date=trial_end.isoformat(),
        message="Trial activated! You have 7 days with 10 messages per day."
    )

@app.post("/api/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    # Check usage limits
    usage_info = check_usage_limits(user, db)
    
    try:
        # Detect creator mode
        creator_mode = detect_creator_passkey(request.message)
        
        # Build system prompt with all governance layers
        system_prompt = build_system_prompt(
            user=user,
            message=request.message,
            has_document=False
        )
        
        
       # Get Anthropic API key
        anthropic_key = get_anthropic_key()
        
        # Call Claude API
        client = anthropic.Anthropic(api_key=anthropic_key)
        
        # Build full conversation history
        messages = []
        for msg in request.conversation_history:
            messages.append({
                "role": msg.get("sender") if msg.get("sender") == "assistant" else "user",
                "content": msg.get("content", "")
            })
        # Add current message
        messages.append({"role": "user", "content": request.message})
        
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=system_prompt,
            messages=messages
        )

        
        response_text = message.content[0].text
        tokens_used = message.usage.input_tokens + message.usage.output_tokens
        
        # Log usage
        log_usage(user.id, tokens_used, db, conversation_id=request.conversation_id)
        
        # Calculate messages remaining
        if user.tier == "paid":
            messages_remaining = "unlimited"
        else:
            messages_remaining = str(usage_info["messages_remaining"] - 1)
        
        return ChatResponse(
            response=response_text,
            conversation_id=request.conversation_id or secrets.token_urlsafe(16),
            tokens_used=tokens_used,
            messages_remaining=messages_remaining,
            tier=user.tier,
            creator_mode_active=creator_mode
        )
        
    except Exception as e:
        log_usage(user.id, 0, db, error=str(e))
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@app.post("/api/upload", response_model=UploadResponse)
def upload_document(
    file: UploadFile = File(...),
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    # Check usage limits
    check_usage_limits(user, db)
    
    try:
        # Extract text from file
        text_content, metadata = extract_text_from_file(file)
        
        # Build sovereignty-aligned document analysis prompt
        analysis_prompt = f"""I've received a document upload: {metadata['filename']}

Document contains {metadata['word_count']} words.

Please:
1. Analyze this document and identify what type of document this is (affidavit, contract, declaration, legal notice, etc.)
2. Briefly describe what this document appears to address
3. Then ask me what I want you to do with this document

Here's the document text:

{text_content}"""

        # Get Anthropic API key
        anthropic_key = get_anthropic_key()
        
        # Build system prompt
        system_prompt = build_system_prompt(
            user=user,
            message=analysis_prompt,
            has_document=True
        )
        
        # Call Claude API for document analysis
        client = anthropic.Anthropic(api_key=anthropic_key)
        
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=2048,
            system=system_prompt,
            messages=[{"role": "user", "content": analysis_prompt}]
        )
        
        analysis_response = message.content[0].text
        tokens_used = message.usage.input_tokens + message.usage.output_tokens
        
        # Log usage
        log_usage(user.id, tokens_used, db)
        
        # Return Claude's sovereignty-aligned analysis and question
        return UploadResponse(
            filename=metadata["filename"],
            text_content=analysis_response,
            pages=metadata.get("pages"),
            word_count=metadata["word_count"]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload error: {str(e)}")
def analyze_document(
    file: UploadFile = File(...),
    analysis_type: str = "coherence",
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    # Check usage limits
    usage_info = check_usage_limits(user, db)
    
    try:
        # Extract text
        text_content, metadata = extract_text_from_file(file)
        
        # Build analysis message
        analysis_messages = {
            "coherence": f"Perform a coherence audit on this document:\n\n{text_content}",
            "capacity": f"Perform a capacity audit on this document:\n\n{text_content}",
            "performance": f"Review this document for performance drafting:\n\n{text_content}"
        }
        
        message_text = analysis_messages.get(analysis_type, analysis_messages["coherence"])
        
        # Build system prompt with document mode
        system_prompt = build_system_prompt(
            user=user,
            message=message_text,
            has_document=True
        )
        
        # Call Claude API
        anthropic_key = get_anthropic_key()
        client = anthropic.Anthropic(api_key=anthropic_key)
        
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": message_text}]
        )
        
        response_text = message.content[0].text
        tokens_used = message.usage.input_tokens + message.usage.output_tokens
        
        # Log usage
        log_usage(user.id, tokens_used, db)
        
        return {
            "analysis": response_text,
            "document_info": metadata,
            "analysis_type": analysis_type,
            "tokens_used": tokens_used
        }
        
    except Exception as e:
        log_usage(user.id, 0, db, error=str(e))
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")

class UpgradeRequest(BaseModel):
    transaction_id: str

@app.post("/api/upgrade")
def user_upgrade(
    request: UpgradeRequest,
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    user.tier = "paid"
    user.current_cycle_start_date = datetime.utcnow()
    user.current_cycle_end_date = datetime.utcnow() + timedelta(days=30)
    user.updated_at = datetime.utcnow()
    db.commit()
    return {"success": True, "message": "Commitment Agreement activated.", "transaction_id": request.transaction_id}
@app.get("/api/usage", response_model=UsageResponse)
def get_usage(user: User = Depends(verify_api_key), db: Session = Depends(get_db)):
    response_data = {"tier": user.tier, "status": user.status}
    
    if user.tier == "trial":
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        from database import UsageLog
        
        messages_today = db.query(UsageLog).filter(
            UsageLog.user_id == user.id,
            UsageLog.request_timestamp >= today_start
        ).count()
        
        response_data["messages_used_today"] = messages_today
        response_data["messages_remaining"] = str(max(0, 10 - messages_today))
        
        if user.trial_end_date:
            response_data["trial_end_date"] = user.trial_end_date.isoformat()
            days_left = (user.trial_end_date - datetime.utcnow()).days
            days_remaining = max(0, days_left)
            response_data["days_until_expiry"] = days_remaining
            response_data["days_remaining"] = days_remaining
            
            if days_remaining == 0 and datetime.utcnow() > user.trial_end_date:
                user.tier = "expired"
                user.status = "expired"
                db.commit()
                response_data["tier"] = "expired"
        
        if user.trial_end_date:
            response_data["trial_end_date"] = user.trial_end_date.isoformat()
            days_left = (user.trial_end_date - datetime.utcnow()).days
            response_data["days_until_expiry"] = max(0, days_left)
    else:
        response_data["messages_remaining"] = "unlimited"
        if user.current_cycle_end_date:
            days_left = (user.current_cycle_end_date - datetime.utcnow()).days
            response_data["days_until_expiry"] = max(0, days_left)
    
    return UsageResponse(**response_data)

@app.post("/api/personalization")
def update_personalization(
    request: PersonalizationRequest,
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    if request.preferred_tone:
        user.preferred_tone = request.preferred_tone
    if request.preferred_pacing:
        user.preferred_pacing = request.preferred_pacing
    if request.current_focus:
        user.current_focus = request.current_focus
    if request.jurisdiction:
        user.jurisdiction = request.jurisdiction
    if request.red_lines is not None:
        user.red_lines = request.red_lines
    
    user.updated_at = datetime.utcnow()
    db.commit()
    
    return {
        "message": "Personalization updated successfully",
        "preferences": {
            "tone": user.preferred_tone,
            "pacing": user.preferred_pacing,
            "focus": user.current_focus,
            "jurisdiction": user.jurisdiction,
            "red_lines": user.red_lines
        }
    }

# ═══════════════════════════════════════════════════════════════
# ADMIN ENDPOINTS
# ═══════════════════════════════════════════════════════════════

@app.post("/api/admin/verify", response_model=AdminVerifyResponse)
def admin_verify(request: AdminVerifyRequest):
    """Verify admin key (used by admin dashboard login)"""
    if request.admin_key == ADMIN_KEY:
        return AdminVerifyResponse(
            success=True,
            message="Admin access granted"
        )
    else:
        return AdminVerifyResponse(
            success=False,
            message="Invalid admin key"
        )

class AdminHookRequest(BaseModel):
    action: str
    payload: dict
    timestamp: str = None

@app.post("/api/admin/hook")
def admin_hook(
    request: AdminHookRequest,
    user: User = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    import json
    from pathlib import Path
    
    log_entry = {
        "user_id": user.id,
        "email": user.email,
        "action": request.action,
        "payload": request.payload,
        "timestamp": request.timestamp or datetime.utcnow().isoformat()
    }
    
    log_path = Path(__file__).parent.parent / "admin_bot_log.json"
    
    logs = []
    if log_path.exists():
        with open(log_path, "r") as f:
            try:
                logs = json.load(f)
            except:
                logs = []
    
    logs.append(log_entry)
    
    with open(log_path, "w") as f:
        json.dump(logs, f, indent=2)
    
    return {"success": True, "action": request.action}
@app.get("/api/admin/users")
def admin_list_users(
    admin_key: str = Header(None),
    db: Session = Depends(get_db),
    _: bool = Depends(verify_admin_key)
):
    """List all users with their current status"""
    from database import UsageLog
    
    users = db.query(User).all()
    user_list = []
    
    for user in users:
        # Calculate messages today for trial users
        messages_today = 0
        if user.tier == "trial":
            today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            messages_today = db.query(UsageLog).filter(
                UsageLog.user_id == user.id,
                UsageLog.request_timestamp >= today_start
            ).count()
        
        user_data = {
            "id": user.id,
            "email": user.email,
            "tier": user.tier,
            "status": user.status,
            "messages_today": messages_today,
            "trial_end_date": user.trial_end_date.isoformat() if user.trial_end_date else None
        }
        user_list.append(user_data)
    
    return user_list

@app.post("/api/admin/upgrade", response_model=AdminUpgradeResponse)
def admin_upgrade_user(
    request: AdminUpgradeRequest,
    admin_key: str = Header(None),
    db: Session = Depends(get_db),
    _: bool = Depends(verify_admin_key)
):
    """Upgrade a user from trial to paid tier"""
    user = db.query(User).filter(User.id == request.user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.tier == "paid":
        return AdminUpgradeResponse(
            success=False,
            message="User is already on paid tier"
        )
    
    # Upgrade to paid
    user.tier = "paid"
    user.current_cycle_start_date = datetime.utcnow()
    user.current_cycle_end_date = datetime.utcnow() + timedelta(days=30)
    user.updated_at = datetime.utcnow()
    
    db.commit()
    
    return AdminUpgradeResponse(
        success=True,
        message=f"User {user.email} upgraded to paid tier"
    )

# ═══════════════════════════════════════════════════════════════
# STATIC FILES
# ═══════════════════════════════════════════════════════════════

@app.get("/enhanced_interface.html")
async def get_interface():
    return FileResponse(Path(__file__).parent.parent / "enhanced_interface.html")

@app.get("/admin_dashboard.html")
async def get_admin():
    return FileResponse(Path(__file__).parent.parent / "admin_dashboard.html")

@app.get("/sovereignty_logo.png")
async def get_logo():
    return FileResponse(Path(__file__).parent.parent / "sovereignty_logo.png")

# ═══════════════════════════════════════════════════════════════
# RUN SERVER
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
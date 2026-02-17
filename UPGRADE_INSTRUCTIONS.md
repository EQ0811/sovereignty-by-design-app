# SOVEREIGNTY BY DESIGN - ENHANCED SYSTEM UPGRADE

## What's New in Version 2.0

### 🎉 NEW FEATURES

1. **Document Upload & Processing**
   - Upload PDF, Word (DOCX), and text files
   - System extracts text and sends to Claude with governance
   - Specialized document review modes from governance prompts

2. **Enhanced Chat Interface**
   - Modern, professional UI (Claude.ai style)
   - Clean sidebar with stats
   - File upload integrated
   - Smooth messaging flow

3. **Admin Dashboard**
   - View all users
   - See usage stats
   - Upgrade users from trial to paid
   - Real-time monitoring

---

## INSTALLATION INSTRUCTIONS

### Step 1: Stop Current Server

If your server is running:
1. Go to cmd window with server
2. Press Ctrl+C to stop it
3. Close the window

### Step 2: Install New Dependencies

Open cmd in sovereignty_app folder:

```bash
cd C:\Users\THPER\sovereignty_app
pip install PyPDF2 python-docx
```

This installs:
- **PyPDF2**: For reading PDF files
- **python-docx**: For reading Word documents

### Step 3: Replace Files

**Replace main.py:**
1. Go to: `C:\Users\THPER\sovereignty_app\app`
2. Delete old `main.py`
3. Download `enhanced_main.py` from this package
4. Rename it to: `main.py`
5. Save it in the app folder

**Add new interface files:**

Download and save these to `C:\Users\THPER\sovereignty_app\`:
1. `enhanced_interface.html` - New chat interface
2. `admin_dashboard.html` - Admin panel

### Step 4: Update Launcher

**Replace launch_sovereignty.bat:**

Delete old launcher, download new one:

```batch
@echo off
cd /d C:\Users\THPER\sovereignty_app
set PYTHONPATH=C:\Users\THPER\sovereignty_app

REM Start the server
start "Sovereignty by Design Server" cmd /k "python -m uvicorn app.main:app --reload"

REM Wait for server to start
timeout /t 3 /nobreak >nul

REM Open the enhanced interface
start "" "C:\Users\THPER\sovereignty_app\enhanced_interface.html"

echo Sovereignty by Design v2.0 is now running!
echo.
echo Server: http://127.0.0.1:8000
echo Enhanced interface opened in browser
echo.
echo To stop: close the server window
pause
```

### Step 5: Create Desktop Shortcuts

**Main App Shortcut:**
1. Right-click `launch_sovereignty.bat` → Send to → Desktop (create shortcut)
2. Rename to: "Sovereignty by Design"

**Admin Dashboard Shortcut:**
1. Right-click `admin_dashboard.html` → Send to → Desktop (create shortcut)  
2. Rename to: "Admin Dashboard"

---

## TESTING THE NEW FEATURES

### Test 1: Document Upload

1. Launch app (double-click desktop shortcut)
2. Enter your API key
3. Click "📎 Upload Document"
4. Select a PDF or Word file
5. Type: "Please review this document for coherence"
6. Click Send
7. **Expected:** System extracts text, sends to Claude with governance, returns review

### Test 2: Admin Dashboard

1. Double-click "Admin Dashboard" shortcut
2. Enter admin key: `admin_sovereign_2026`
3. Click Login
4. **Expected:** See all users, stats, ability to upgrade accounts

### Test 3: Upgrade User to Paid

1. In Admin Dashboard, find a trial user
2. Click "Upgrade to Paid"
3. Confirm
4. **Expected:** User upgraded, now has unlimited messages

---

## NEW FEATURES EXPLAINED

### Document Processing Flow

```
User uploads file
    ↓
System detects file type (PDF/DOCX/TXT)
    ↓
Extracts text using appropriate library
    ↓
Combines with user's message
    ↓
Sends to Claude API with governance layers
    ↓
Claude processes with Document Mode (from governance)
    ↓
Returns sovereign-aligned document review
```

### Document Modes (from Governance)

Your governance prompts include 3 document modes:
- **Mode A**: Coherence Audit (contradictions, logic, consistency)
- **Mode B**: Capacity Audit (role drift, forum leakage)
- **Mode C**: Performance Draft (rewrite for specific forum)

**Default = Mode A unless user invokes a specific forum**

### Admin Features

**View Users:**
- Email, username, tier, status
- Messages used today
- Trial end date
- Account creation date

**Upgrade Users:**
- Changes tier from "trial" to "paid"
- Removes message limits
- Sets 30-day billing cycle

**Stats Dashboard:**
- Total users
- Trial vs Paid breakdown
- Active users today

---

## API ENDPOINTS (New)

### POST /api/chat/document
Upload document with message

**Request:**
```
Authorization: Bearer {api_key}
Content-Type: multipart/form-data

file: [binary file data]
message: "Review this for coherence"
```

**Response:**
```json
{
  "response": "Document analysis...",
  "tokens_used": 2500,
  "messages_remaining": "9",
  "tier": "trial",
  "document_processed": true
}
```

### GET /api/admin/users
Get all users (admin only)

**Request:**
```
?admin_key=admin_sovereign_2026
```

**Response:**
```json
[
  {
    "id": 1,
    "email": "user@example.com",
    "tier": "trial",
    "status": "active",
    "messages_used_today": 5
  }
]
```

### POST /api/admin/upgrade
Upgrade user to paid

**Request:**
```
?admin_key=admin_sovereign_2026
&user_email=user@example.com
```

**Response:**
```json
{
  "message": "User upgraded to paid tier",
  "tier": "paid",
  "cycle_end_date": "2026-03-13T14:00:00"
}
```

---

## FILE STRUCTURE (Updated)

```
sovereignty_app/
├── app/
│   ├── __init__.py
│   ├── main.py (UPDATED - now v2.0)
│   ├── database.py
│   ├── auth.py
│   └── governance.py
├── governance_prompts/
│   ├── core_governance.txt
│   └── runtime_enforcement.txt
├── enhanced_interface.html (NEW)
├── admin_dashboard.html (NEW)
├── test_interface.html (old, keep for backup)
├── launch_sovereignty.bat (UPDATED)
└── sovereignty.db
```

---

## SECURITY NOTES

### Admin Key
**Current admin key:** `admin_sovereign_2026`

**To change it:**
1. Open `app/main.py`
2. Find line: `ADMIN_KEY = "admin_sovereign_2026"`
3. Change to your secure key
4. Restart server

**Keep this key secret!** Anyone with this key can:
- View all users
- Upgrade accounts
- Access usage data

### Anthropic API Key
Your Anthropic API key is in `main.py` line 25.

**To rotate it:**
1. Get new key from Anthropic console
2. Replace in main.py
3. Restart server

---

## TROUBLESHOOTING

### "Module PyPDF2 not found"
```bash
pip install PyPDF2 python-docx --upgrade
```

### "Document upload fails"
- Check file size (<10MB works best)
- Ensure file is valid PDF/DOCX/TXT
- Try re-uploading

### "Admin dashboard won't login"
- Verify admin key: `admin_sovereign_2026`
- Check if server is running
- Try refreshing page

### "Interface looks broken"
- Clear browser cache (Ctrl+Shift+Delete)
- Try different browser
- Refresh page (F5)

---

## WHAT'S NEXT

**Planned for v3.0:**
- Custom logo/icon
- Conversation history saved to database
- Export conversations
- Mobile-responsive design
- Email notifications
- Payment webhook integration

---

## SUPPORT

**Admin Key:** `admin_sovereign_2026`
**Server URL:** `http://127.0.0.1:8000`
**API Docs:** `http://127.0.0.1:8000/docs`

**Default Admin Access:**
- Email any trial user to `brian@equitysupreme.com`
- Use admin dashboard to upgrade yourself to paid

---

**Sovereignty by Design v2.0**  
**Enhanced · Document Processing · Admin Dashboard**

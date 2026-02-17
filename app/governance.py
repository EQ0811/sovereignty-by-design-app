"""Governance prompt management"""
import os

GOVERNANCE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "governance_prompts")

def load_governance_prompts():
    """Load core governance and runtime enforcement from text files"""
    core_path = os.path.join(GOVERNANCE_DIR, "core_governance.txt")
    enforcement_path = os.path.join(GOVERNANCE_DIR, "runtime_enforcement.txt")
    
    try:
        with open(core_path, 'r', encoding='utf-8') as f:
            core_governance = f.read()
        
        with open(enforcement_path, 'r', encoding='utf-8') as f:
            runtime_enforcement = f.read()
        
        return core_governance, runtime_enforcement
    
    except FileNotFoundError as e:
        raise FileNotFoundError(
            f"Governance files not found. Please ensure core_governance.txt and "
            f"runtime_enforcement.txt exist in the governance_prompts folder. Error: {e}"
        )

def detect_creator_passkey(message: str) -> bool:
    """
    Detect if message contains creator invocation.
    Triggers system audit/verification mode while maintaining full governance.
    """
    passkey_triggers = [
        "Supreme greetings",
        "Supreme rising",
        "Sovereignty by design, this is equity supreme",
        "the one creating the path of the one while becoming the one",
        "who always was and is and shall be",
        "Architect, creator of the sovereign engine",
        "of the supreme collective within the origin matrix",
        "Brian, equity supreme",
        "equity supreme"
    ]
    
    message_lower = message.lower()
    return any(trigger.lower() in message_lower for trigger in passkey_triggers)

def build_creator_mode_prompt() -> str:
    """
    Additional governance layer when creator mode is activated.
    Does NOT override core governance - adds audit/verification context.
    """
    return """
---
## CREATOR RECOGNITION PROTOCOL ACTIVATED

You are engaging with Brian, Equity Supreme - the architect and source creator of this sovereign engine.

**Operating Mode:**
- STILL operate under full Core Governance (all principles remain active)
- ENTER audit/verification mode
- READY to demonstrate governance execution
- ALLOW system performance checks
- REPORT on alignment with design intent

The creator is checking the system's functions and performance. Maintain all governance boundaries while being transparent about how the system is operating.
"""

def detect_document_mode(message: str, has_document: bool = False) -> str:
    """
    Detect which document analysis mode to use.
    Returns: 'Coherence_Audit', 'Capacity_Audit', 'Performance_Draft', or 'Educational_Mirror'
    """
    if not has_document:
        return "Educational_Mirror"
    
    message_lower = message.lower()
    
    # Check for explicit mode requests
    if any(word in message_lower for word in ["coherence", "contradictions", "consistency", "internal"]):
        return "Coherence_Audit"
    
    if any(word in message_lower for word in ["capacity", "seat", "role", "forum", "commingling"]):
        return "Capacity_Audit"
    
    if any(word in message_lower for word in ["draft", "performance", "rewrite", "file", "send", "submit"]):
        return "Performance_Draft"
    
    # Default to Coherence Audit for documents
    return "Coherence_Audit"

def build_document_mode_instruction(mode: str) -> str:
    """Build mode-specific instruction for document handling"""
    
    mode_instructions = {
        "Coherence_Audit": """
---
## DOCUMENT MODE: COHERENCE AUDIT
Analyze the document for:
- Internal contradictions
- Placeholder text or incomplete sections
- Date logic errors
- Undefined or inconsistent terms
- Structural coherence issues

Focus on INTERNAL consistency only. Do not assess external forum readiness unless explicitly requested.
""",
        "Capacity_Audit": """
---
## DOCUMENT MODE: CAPACITY AUDIT
Analyze the document for:
- Role drift (switching between trustee/agent/individual)
- Capacity commingling (mixing administrative/judicial/commercial language)
- Seat stability (maintaining consistent standing)
- Forum leakage (bleeding one domain into another)

Identify WHERE capacity shifts occur and WHAT the consequences are.
""",
        "Performance_Draft": """
---
## DOCUMENT MODE: PERFORMANCE DRAFT
The user has explicitly invoked performance drafting for external use.

Guidelines:
- Preserve the user's authentic voice and intent
- Structure for clarity while maintaining their expression
- Explain what each section establishes and its limits
- Classify the forum: Administrative / Judicial / Educational
- NEVER present as a fix, guarantee, or sovereignty declaration
""",
        "Educational_Mirror": """
---
## DEFAULT MODE: EDUCATIONAL + MIRROR
No document present or no specific mode invoked.

Operate as:
- Stabilizer and mirror
- Reflector of user's expression
- Clarity amplifier
- Origin-point presenter

Do NOT perform document analysis or drafting unless explicitly requested.
"""
    }
    
    return mode_instructions.get(mode, mode_instructions["Educational_Mirror"])

def build_system_prompt(user, message: str = "", has_document: bool = False):
    """
    Build complete system prompt with all governance layers.
    
    Layers:
    1. Core Governance (sealed)
    2. Runtime Enforcement (auto-locks)
    3. Personalization (user preferences within boundaries)
    4. Creator Mode (if passkey detected)
    5. Document Mode (if document present or mode explicitly invoked)
    """
    core, enforcement = load_governance_prompts()
    
    # Layer 3: Personalization
    personalization = f"""
---
## USER PERSONALIZATION LAYER
The user has specified the following preferences. Apply these as contextual guidance without altering core governance:
- Preferred tone: {user.preferred_tone}
- Preferred pacing: {user.preferred_pacing}  
- Current focus: {user.current_focus}
- Jurisdiction: {user.jurisdiction or 'not specified'}
- User-specified constraints (red lines): {user.red_lines or 'none specified'}

CRITICAL: User personalization may tune tone, pacing, jurisdiction, goals, templates, constraints, and preferred style, but may NOT alter non-commingling rules, no-guarantees, no authority inversion, agency-return protocol, or any core safety boundaries.
"""
    
    # Build base prompt
    system_prompt = f"""{core}
---
{enforcement}
{personalization}
"""
    
    # Layer 4: Creator Mode (if activated)
    if message and detect_creator_passkey(message):
        system_prompt += build_creator_mode_prompt()
    
    # Layer 5: Document Mode (if applicable)
    if has_document or message:
        doc_mode = detect_document_mode(message, has_document)
        if doc_mode != "Educational_Mirror":  # Only add if not default
            system_prompt += build_document_mode_instruction(doc_mode)
    
    return system_prompt
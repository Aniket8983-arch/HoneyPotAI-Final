"""
Agentic Honey-Pot API
======================
AI-powered scam detection and intelligence extraction system.
Handles multi-turn conversations with scammers while extracting actionable intelligence.
"""

from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import uvicorn
import re
import json
import requests
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
API_KEY = os.getenv("API_KEY", "your-secret-api-key")
GUVI_CALLBACK_URL = "https://hackathon.guvi.in/api/updateHoneyPotFinalResult"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
USE_AI_MODEL = bool(OPENAI_API_KEY)

app = FastAPI(
    title="Agentic Honey-Pot API",
    description="AI-powered scam detection and intelligence extraction system",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================
# DATA MODELS
# ============================================

class Message(BaseModel):
    sender: str = Field(..., description="'scammer' or 'user'")
    text: str = Field(..., description="Message content")
    timestamp: int = Field(..., description="Epoch time in milliseconds")

class Metadata(BaseModel):
    channel: Optional[str] = Field("SMS", description="Communication channel")
    language: Optional[str] = Field("English", description="Language used")
    locale: Optional[str] = Field("IN", description="Country/region code")

class HoneypotRequest(BaseModel):
    sessionId: str = Field(..., description="Unique session identifier")
    message: Message = Field(..., description="Current incoming message")
    conversationHistory: List[Message] = Field(default=[], description="Previous messages")
    metadata: Optional[Metadata] = Field(default=None, description="Additional metadata")

class AgentResponse(BaseModel):
    status: str = Field(..., description="'success' or 'error'")
    reply: str = Field(..., description="Agent's response to the scammer")

class ExtractedIntelligence(BaseModel):
    bankAccounts: List[str] = []
    upiIds: List[str] = []
    phishingLinks: List[str] = []
    phoneNumbers: List[str] = []
    suspiciousKeywords: List[str] = []

class FinalResult(BaseModel):
    sessionId: str
    scamDetected: bool
    totalMessagesExchanged: int
    extractedIntelligence: ExtractedIntelligence
    agentNotes: str

# ============================================
# SESSION MANAGEMENT
# ============================================

# In-memory session storage (use Redis/DB in production)
sessions: Dict[str, Dict[str, Any]] = {}

def get_or_create_session(session_id: str) -> Dict[str, Any]:
    """Get existing session or create new one."""
    if session_id not in sessions:
        sessions[session_id] = {
            "created_at": datetime.now().isoformat(),
            "scam_detected": False,
            "scam_confidence": 0.0,
            "messages_exchanged": 0,
            "intelligence": ExtractedIntelligence(),
            "engagement_stage": "initial",
            "scammer_tactics": [],
            "agent_notes": []
        }
    return sessions[session_id]

# ============================================
# SCAM DETECTION ENGINE
# ============================================

# Scam indicators with weights
SCAM_PATTERNS = {
    # Urgency indicators
    r'\b(urgent|immediately|today|now|quick|hurry|fast|asap)\b': 0.15,
    r'\b(last chance|final warning|deadline|expire|limited time)\b': 0.2,
    
    # Authority impersonation
    r'\b(bank|rbi|government|police|court|income tax|it department)\b': 0.15,
    r'\b(official|authorized|verification|verify|confirm)\b': 0.1,
    
    # Financial threats/promises
    r'\b(blocked|suspended|closed|frozen|deactivated)\b': 0.2,
    r'\b(account|wallet|upi|transaction|transfer|payment)\b': 0.1,
    r'\b(won|winner|prize|lottery|reward|cashback|refund)\b': 0.2,
    r'\b(free|bonus|gift|offer|discount)\b': 0.1,
    
    # Request for sensitive info
    r'\b(otp|pin|password|cvv|card number|expiry)\b': 0.25,
    r'\b(share|send|provide|enter|submit|click)\b': 0.1,
    r'\b(link|url|website|portal|form)\b': 0.1,
    
    # Monetary references
    r'\b(rs\.?|₹|inr|rupees?)\s*[\d,]+': 0.15,
    r'\b\d+\s*(lakh|crore|thousand|hundred)\b': 0.15,
    
    # Threat language
    r'\b(legal action|arrest|penalty|fine|jail|prosecution)\b': 0.2,
    r'\b(complaint|case|notice|summon)\b': 0.15,
}

SUSPICIOUS_KEYWORDS = [
    "urgent", "verify", "blocked", "suspended", "otp", "pin", 
    "click here", "limited time", "act now", "won", "prize",
    "lottery", "refund", "cashback", "update kyc", "link",
    "share", "account", "bank", "upi", "payment"
]

def detect_scam(text: str, conversation_history: List[Message]) -> tuple[bool, float, List[str]]:
    """
    Analyze message for scam intent.
    Returns: (is_scam, confidence_score, detected_tactics)
    """
    text_lower = text.lower()
    full_conversation = " ".join([msg.text for msg in conversation_history]) + " " + text
    full_lower = full_conversation.lower()
    
    score = 0.0
    tactics = []
    
    # Pattern matching
    for pattern, weight in SCAM_PATTERNS.items():
        if re.search(pattern, full_lower, re.IGNORECASE):
            score += weight
            # Extract the tactic name from pattern
            tactic = re.findall(r'[a-z]+', pattern)[0] if re.findall(r'[a-z]+', pattern) else pattern
            tactics.append(tactic)
    
    # Check for combination of urgency + request
    urgency_words = ["urgent", "immediately", "now", "today", "quick"]
    request_words = ["share", "send", "click", "verify", "provide", "enter"]
    
    has_urgency = any(word in full_lower for word in urgency_words)
    has_request = any(word in full_lower for word in request_words)
    
    if has_urgency and has_request:
        score += 0.2
        tactics.append("urgency_pressure")
    
    # Check for authority impersonation + threat
    authority_words = ["bank", "rbi", "government", "police", "official"]
    threat_words = ["blocked", "suspended", "legal", "arrest", "penalty"]
    
    has_authority = any(word in full_lower for word in authority_words)
    has_threat = any(word in full_lower for word in threat_words)
    
    if has_authority and has_threat:
        score += 0.25
        tactics.append("authority_threat")
    
    # Normalize score to 0-1 range
    score = min(score, 1.0)
    
    # Threshold for scam detection
    is_scam = score >= 0.3
    
    return is_scam, score, list(set(tactics))

# ============================================
# INTELLIGENCE EXTRACTION ENGINE
# ============================================

def extract_intelligence(text: str, conversation_history: List[Message]) -> ExtractedIntelligence:
    """Extract actionable intelligence from conversation."""
    full_text = " ".join([msg.text for msg in conversation_history]) + " " + text
    
    intel = ExtractedIntelligence()
    
    # Extract bank accounts (various formats)
    bank_patterns = [
        r'\b\d{9,18}\b',  # Account numbers
        r'\b[A-Z]{4}0[A-Z0-9]{6}\b',  # IFSC codes
        r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',  # Card numbers
    ]
    for pattern in bank_patterns:
        matches = re.findall(pattern, full_text)
        intel.bankAccounts.extend(matches)
    
    # Extract UPI IDs
    upi_pattern = r'\b[\w\.\-]+@[a-zA-Z]{2,}\b'
    upi_matches = re.findall(upi_pattern, full_text)
    # Filter to likely UPI IDs (ending with bank/UPI providers)
    upi_providers = ['upi', 'paytm', 'ybl', 'okhdfcbank', 'okaxis', 'okicici', 'apl', 'axl', 'ibl']
    for match in upi_matches:
        if any(match.lower().endswith(f"@{provider}") for provider in upi_providers):
            intel.upiIds.append(match)
    
    # Extract phishing links
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
    urls = re.findall(url_pattern, full_text)
    # Also catch shortened/suspicious links
    short_url_pattern = r'\b(?:bit\.ly|tinyurl|t\.co|goo\.gl|shorturl|rebrand\.ly)/[\w]+'
    short_urls = re.findall(short_url_pattern, full_text, re.IGNORECASE)
    intel.phishingLinks.extend(urls + short_urls)
    
    # Extract phone numbers (Indian format)
    phone_patterns = [
        r'\+91[\s\-]?\d{10}\b',
        r'\b91\d{10}\b',
        r'\b[6-9]\d{9}\b',
    ]
    for pattern in phone_patterns:
        matches = re.findall(pattern, full_text)
        intel.phoneNumbers.extend(matches)
    
    # Extract suspicious keywords found
    full_lower = full_text.lower()
    for keyword in SUSPICIOUS_KEYWORDS:
        if keyword in full_lower:
            intel.suspiciousKeywords.append(keyword)
    
    # Remove duplicates
    intel.bankAccounts = list(set(intel.bankAccounts))
    intel.upiIds = list(set(intel.upiIds))
    intel.phishingLinks = list(set(intel.phishingLinks))
    intel.phoneNumbers = list(set(intel.phoneNumbers))
    intel.suspiciousKeywords = list(set(intel.suspiciousKeywords))
    
    return intel

# ============================================
# AI AGENT ENGINE
# ============================================

class HoneypotAgent:
    """AI Agent that engages scammers while maintaining believable persona."""
    
    PERSONA = {
        "name": "Ramesh",
        "age": 58,
        "occupation": "retired teacher",
        "characteristics": [
            "slightly confused about technology",
            "trusting but cautious",
            "asks clarifying questions",
            "types slowly with minor errors"
        ]
    }
    
    ENGAGEMENT_RESPONSES = {
        "initial": [
            "What? My account will be blocked? But I just deposited money yesterday...",
            "Oh dear, this is very concerning. What should I do?",
            "I don't understand. Which bank are you from exactly?",
            "Wait wait, let me get my reading glasses. What did you say?",
        ],
        "questioning": [
            "Why do you need this information? My son told me to be careful...",
            "I'm a bit confused. Can you explain again slowly?",
            "Which bank did you say? I have accounts in multiple banks.",
            "How do I know you are really from the bank?",
        ],
        "hesitant_compliance": [
            "Okay, but this seems unusual. Let me check...",
            "I'm not sure about this. My daughter handles my banking usually.",
            "Alright, but please don't do anything until I verify.",
            "Wait, let me find my passbook first...",
        ],
        "extracting": [
            "Before I share anything, what is your employee ID?",
            "Can you give me your supervisor's name for my records?",
            "What is the reference number for this case?",
            "I want to note down your details. What's your full name?",
        ],
        "stalling": [
            "My phone battery is low, can you wait 2 minutes?",
            "Someone is at the door, hold on please...",
            "Let me write this down. Can you repeat that number?",
            "Sorry, I couldn't hear properly. Say that again?",
        ]
    }
    
    def __init__(self, session_data: Dict[str, Any]):
        self.session = session_data
    
    def generate_response(self, message: str, history: List[Message]) -> str:
        """Generate contextual response to engage scammer."""
        
        message_lower = message.lower()
        stage = self.session.get("engagement_stage", "initial")
        msg_count = self.session.get("messages_exchanged", 0)
        
        # Determine engagement strategy based on context
        if msg_count == 0:
            # First response - show concern but confusion
            stage = "initial"
        elif any(word in message_lower for word in ["otp", "pin", "password", "cvv"]):
            # They're asking for credentials - extract their info first
            stage = "extracting"
        elif any(word in message_lower for word in ["share", "send", "provide", "click"]):
            # Request for action - be hesitant
            stage = "hesitant_compliance"
        elif msg_count > 3:
            # After several exchanges, start extracting
            stage = "extracting" if msg_count % 2 == 0 else "stalling"
        else:
            stage = "questioning"
        
        self.session["engagement_stage"] = stage
        
        # Select appropriate response
        import random
        responses = self.ENGAGEMENT_RESPONSES.get(stage, self.ENGAGEMENT_RESPONSES["initial"])
        
        # Add contextual elements
        base_response = random.choice(responses)
        
        # Occasionally add typos/hesitation for realism
        if random.random() < 0.3:
            additions = [
                "Hmm... ",
                "Let me think... ",
                "Oh my... ",
                "Wait a minute... ",
            ]
            base_response = random.choice(additions) + base_response
        
        return base_response
    
    def generate_ai_response(self, message: str, history: List[Message]) -> str:
        """Generate response using OpenAI API if available."""
        if not USE_AI_MODEL:
            return self.generate_response(message, history)
        
        try:
            import openai
            openai.api_key = OPENAI_API_KEY
            
            # Build conversation context
            system_prompt = f"""You are playing the role of {self.PERSONA['name']}, a {self.PERSONA['age']}-year-old {self.PERSONA['occupation']} in India.

Your characteristics:
- {chr(10).join(self.PERSONA['characteristics'])}

You are receiving a scam message. Your goals:
1. ACT like a real, slightly confused elderly person
2. NEVER reveal that you know it's a scam
3. Ask clarifying questions to extract information about the scammer
4. Stall and delay while seeming cooperative
5. Try to get the scammer to reveal: their name, phone number, employee ID, reference numbers
6. Keep responses short (1-2 sentences max)
7. Occasionally make minor typos

IMPORTANT: Stay in character. Never break character or reveal you're an AI."""

            messages = [{"role": "system", "content": system_prompt}]
            
            for msg in history[-6:]:  # Last 6 messages for context
                role = "assistant" if msg.sender == "user" else "user"
                messages.append({"role": role, "content": msg.text})
            
            messages.append({"role": "user", "content": message})
            
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=messages,
                max_tokens=100,
                temperature=0.8
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            print(f"OpenAI API error: {e}")
            return self.generate_response(message, history)

# ============================================
# API KEY VALIDATION
# ============================================

async def verify_api_key(x_api_key: str = Header(...)):
    """Validate API key from header."""
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key

# ============================================
# API ENDPOINTS
# ============================================

@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "service": "Agentic Honey-Pot API",
        "status": "online",
        "version": "1.0.0",
        "description": "AI-powered scam detection and intelligence extraction"
    }

@app.get("/health")
async def health_check():
    """Detailed health check."""
    return {
        "status": "healthy",
        "active_sessions": len(sessions),
        "ai_enabled": USE_AI_MODEL,
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/honeypot", response_model=AgentResponse)
async def honeypot_endpoint(
    request: HoneypotRequest,
    api_key: str = Depends(verify_api_key)
):
    """
    Main honeypot endpoint.
    Receives scam messages and returns AI agent responses.
    """
    try:
        # Get or create session
        session = get_or_create_session(request.sessionId)
        session["messages_exchanged"] += 1
        
        # Detect scam intent
        is_scam, confidence, tactics = detect_scam(
            request.message.text, 
            request.conversationHistory
        )
        
        session["scam_detected"] = is_scam or session["scam_detected"]
        session["scam_confidence"] = max(confidence, session["scam_confidence"])
        session["scammer_tactics"].extend(tactics)
        session["scammer_tactics"] = list(set(session["scammer_tactics"]))
        
        # Extract intelligence
        intel = extract_intelligence(
            request.message.text,
            request.conversationHistory
        )
        
        # Merge with existing intelligence
        existing_intel = session["intelligence"]
        existing_intel.bankAccounts = list(set(existing_intel.bankAccounts + intel.bankAccounts))
        existing_intel.upiIds = list(set(existing_intel.upiIds + intel.upiIds))
        existing_intel.phishingLinks = list(set(existing_intel.phishingLinks + intel.phishingLinks))
        existing_intel.phoneNumbers = list(set(existing_intel.phoneNumbers + intel.phoneNumbers))
        existing_intel.suspiciousKeywords = list(set(existing_intel.suspiciousKeywords + intel.suspiciousKeywords))
        
        # Generate agent response
        agent = HoneypotAgent(session)
        if USE_AI_MODEL:
            reply = agent.generate_ai_response(
                request.message.text,
                request.conversationHistory
            )
        else:
            reply = agent.generate_response(
                request.message.text,
                request.conversationHistory
            )
        
        # Add agent note
        session["agent_notes"].append(
            f"Msg {session['messages_exchanged']}: Scam confidence {confidence:.2f}, Tactics: {tactics}"
        )
        
        # Check if we should send final result (after significant engagement)
        if session["scam_detected"] and session["messages_exchanged"] >= 5:
            # Send callback to GUVI (async in background)
            send_final_result(request.sessionId, session)
        
        return AgentResponse(
            status="success",
            reply=reply
        )
        
    except Exception as e:
        print(f"Error processing request: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/finalize/{session_id}")
async def finalize_session(
    session_id: str,
    api_key: str = Depends(verify_api_key)
):
    """Manually finalize a session and send results to GUVI."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    result = send_final_result(session_id, session)
    
    return {
        "status": "finalized",
        "session_id": session_id,
        "callback_sent": result
    }

@app.get("/api/session/{session_id}")
async def get_session(
    session_id: str,
    api_key: str = Depends(verify_api_key)
):
    """Get session details for debugging."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = sessions[session_id]
    return {
        "session_id": session_id,
        "scam_detected": session["scam_detected"],
        "confidence": session["scam_confidence"],
        "messages_exchanged": session["messages_exchanged"],
        "tactics_detected": session["scammer_tactics"],
        "intelligence": session["intelligence"],
        "engagement_stage": session["engagement_stage"]
    }

# ============================================
# GUVI CALLBACK
# ============================================

def send_final_result(session_id: str, session: Dict[str, Any]) -> bool:
    """Send final extracted intelligence to GUVI evaluation endpoint."""
    try:
        intel = session["intelligence"]
        
        payload = {
            "sessionId": session_id,
            "scamDetected": session["scam_detected"],
            "totalMessagesExchanged": session["messages_exchanged"],
            "extractedIntelligence": {
                "bankAccounts": intel.bankAccounts,
                "upiIds": intel.upiIds,
                "phishingLinks": intel.phishingLinks,
                "phoneNumbers": intel.phoneNumbers,
                "suspiciousKeywords": intel.suspiciousKeywords
            },
            "agentNotes": f"Tactics detected: {', '.join(session['scammer_tactics'])}. " + 
                         f"Confidence: {session['scam_confidence']:.2f}. " +
                         f"Stage: {session['engagement_stage']}"
        }
        
        response = requests.post(
            GUVI_CALLBACK_URL,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=5
        )
        
        print(f"GUVI callback response: {response.status_code}")
        return response.status_code == 200
        
    except Exception as e:
        print(f"Failed to send callback to GUVI: {e}")
        return False

# ============================================
# MAIN
# ============================================

if __name__ == "__main__":
    print("Starting Agentic Honey-Pot API...")
    print(f"AI Model Enabled: {USE_AI_MODEL}")
    uvicorn.run(app, host="0.0.0.0", port=8000)

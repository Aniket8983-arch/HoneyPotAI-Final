# Agentic Honey-Pot API 🍯

An AI-powered scam detection and intelligence extraction system built for the GUVI Hackathon.

## 🎯 Overview

This system implements an intelligent honeypot that:
- **Detects** scam/fraud messages with high accuracy
- **Engages** scammers autonomously with believable human-like responses
- **Extracts** actionable intelligence (phone numbers, UPI IDs, links, etc.)
- **Reports** results to the GUVI evaluation endpoint

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        GUVI Platform                            │
│                    (Sends test messages)                        │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Agentic Honey-Pot API                        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │   Scam      │  │    AI       │  │    Intelligence         │  │
│  │  Detection  │──│   Agent     │──│    Extraction           │  │
│  │   Engine    │  │  (Persona)  │  │      Engine             │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
│                            │                                     │
│  ┌─────────────────────────┴─────────────────────────────────┐  │
│  │              Session Manager (Multi-turn)                  │  │
│  └────────────────────────────────────────────────────────────┘  │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│              GUVI Callback Endpoint                             │
│   (Receives final intelligence & evaluation results)           │
└─────────────────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

Required:
- `API_KEY`: Your secret API key for authentication

Optional:
- `OPENAI_API_KEY`: Enables advanced AI-powered responses

### 3. Run the Server

```bash
python app.py
```

Or using uvicorn:

```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`

## 📡 API Endpoints

### Health Check
```http
GET /
GET /health
```

### Main Honeypot Endpoint
```http
POST /api/honeypot
Content-Type: application/json
x-api-key: YOUR_SECRET_API_KEY
```

**Request Body:**
```json
{
  "sessionId": "unique-session-id",
  "message": {
    "sender": "scammer",
    "text": "Your bank account will be blocked. Verify now!",
    "timestamp": 1770005528731
  },
  "conversationHistory": [],
  "metadata": {
    "channel": "SMS",
    "language": "English",
    "locale": "IN"
  }
}
```

**Response:**
```json
{
  "status": "success",
  "reply": "What? My account will be blocked? Which bank are you from?"
}
```

### Get Session Details
```http
GET /api/session/{session_id}
x-api-key: YOUR_SECRET_API_KEY
```

### Manually Finalize Session
```http
POST /api/finalize/{session_id}
x-api-key: YOUR_SECRET_API_KEY
```

## 🧠 How It Works

### 1. Scam Detection Engine
Uses pattern matching with weighted scores to detect:
- Urgency tactics ("urgent", "immediately", "today")
- Authority impersonation ("bank", "RBI", "government")
- Financial threats ("blocked", "suspended", "legal action")
- Credential requests ("OTP", "PIN", "password")
- Suspicious links and monetary references

### 2. AI Agent Persona
The agent plays "Ramesh", a 58-year-old retired teacher who is:
- Slightly confused about technology
- Trusting but cautious
- Asks clarifying questions
- Stalls while extracting information

### 3. Intelligence Extraction
Automatically extracts:
- 🏦 Bank account numbers
- 💳 UPI IDs
- 🔗 Phishing links
- 📱 Phone numbers
- 🚨 Suspicious keywords

### 4. Multi-turn Conversation Handling
- Maintains session state across messages
- Adapts responses based on conversation stage
- Escalates extraction attempts over time

## 📊 Evaluation Criteria

| Criteria | Description |
|----------|-------------|
| Scam Detection | Accuracy in identifying scam messages |
| Agent Quality | Human-like engagement without revealing detection |
| Intelligence | Quality of extracted information |
| Stability | API response time and reliability |
| Ethics | Responsible handling without harassment |

## 🛡️ Ethics & Constraints

- ❌ No impersonation of real individuals
- ❌ No illegal instructions
- ❌ No harassment of scammers
- ✅ Responsible data handling
- ✅ Privacy-conscious design

## 🔧 Deployment Options

### Local Development
```bash
python app.py
```

### Docker
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Cloud Platforms
- **Railway**: Connect repo, add env vars, deploy
- **Render**: Create web service, configure build/start commands
- **Heroku**: Use Procfile with gunicorn
- **AWS/GCP/Azure**: Container or serverless deployment

## 📝 Example Conversation Flow

```
SCAMMER: Your bank account will be blocked today!
AGENT:   What? My account blocked? But I just deposited money yesterday...

SCAMMER: Yes sir, verify your details immediately to avoid suspension.
AGENT:   Oh dear, this is concerning. Which bank are you from exactly?

SCAMMER: Share your UPI ID to verify your identity.
AGENT:   Before I share anything, what is your employee ID number?

SCAMMER: I am from SBI verification department. Share details now!
AGENT:   Hmm... Let me find my passbook first. What's your reference number?
```

## 📄 License

MIT License - Built for GUVI Hackathon 2026

---

**Built with ❤️ for fighting online scams**

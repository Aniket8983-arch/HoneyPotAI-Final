/* ========================================
   AGENTIC HONEY-POT - JAVASCRIPT
   Demo & Interactive Features
   ======================================== */

// Configuration
const API_BASE_URL = 'http://localhost:8000';
const API_KEY = 'your-secret-api-key';

// Session management
let currentSessionId = generateSessionId();
let conversationHistory = [];
let messageCount = 0;

// Sample scam messages for demo
const SAMPLE_MESSAGES = [
    "URGENT! Your bank account will be blocked in 24 hours. Click here to verify: http://bank-verify.fake/update",
    "Your UPI ID has been compromised. Share your PIN immediately to secure your account. Call +919876543210",
    "Congratulations! You've won ₹50,00,000 in the lottery! Send ₹500 registration fee to claim. UPI: winner@scam"
];

// Agent responses (client-side simulation when API is offline)
const AGENT_RESPONSES = {
    initial: [
        "What? My account will be blocked? But I just checked it yesterday...",
        "Oh dear, this is very concerning. What should I do?",
        "I don't understand. Which bank are you from exactly?",
        "Wait wait, let me get my reading glasses. What did you say?"
    ],
    questioning: [
        "Why do you need this information? My son told me to be careful...",
        "I'm a bit confused. Can you explain again slowly?",
        "Which bank did you say? I have accounts in multiple banks.",
        "How do I know you are really from the bank?"
    ],
    extracting: [
        "Before I share anything, what is your employee ID?",
        "Can you give me your supervisor's name for my records?",
        "What is the reference number for this case?",
        "I want to note down your details. What's your full name?"
    ],
    stalling: [
        "My phone battery is low, can you wait 2 minutes?",
        "Someone is at the door, hold on please...",
        "Let me write this down. Can you repeat that number?",
        "Sorry, I couldn't hear properly. Say that again?"
    ]
};

// Scam detection patterns
const SCAM_PATTERNS = {
    urgency: ['urgent', 'immediately', 'now', 'today', 'quick', 'hurry', 'fast', 'asap', 'deadline', 'expire'],
    authority: ['bank', 'rbi', 'government', 'police', 'court', 'income tax', 'official', 'authorized'],
    threat: ['blocked', 'suspended', 'closed', 'frozen', 'deactivated', 'legal action', 'arrest', 'penalty'],
    request: ['share', 'send', 'provide', 'enter', 'submit', 'click', 'verify', 'confirm'],
    credentials: ['otp', 'pin', 'password', 'cvv', 'card number', 'upi'],
    money: ['won', 'winner', 'prize', 'lottery', 'reward', 'cashback', 'refund', 'free', 'bonus']
};

// Initialize on DOM load
document.addEventListener('DOMContentLoaded', () => {
    initSmoothScroll();
    initNavbarScroll();
    initScrollAnimations();
    checkApiStatus();
    initTypingAnimation();
    
    // Check API status periodically
    setInterval(checkApiStatus, 30000);
});

/* ========================================
   API STATUS CHECK
   ======================================== */
async function checkApiStatus() {
    const statusIndicator = document.getElementById('apiStatus');
    const statusDot = statusIndicator.querySelector('.status-dot');
    const statusText = statusIndicator.querySelector('.status-text');
    
    try {
        const response = await fetch(`${API_BASE_URL}/health`, {
            method: 'GET',
            timeout: 3000
        });
        
        if (response.ok) {
            statusIndicator.classList.remove('offline');
            statusText.textContent = 'API Online';
        } else {
            throw new Error('API not responding');
        }
    } catch (error) {
        statusIndicator.classList.add('offline');
        statusText.textContent = 'Demo Mode';
    }
}

/* ========================================
   CHAT FUNCTIONALITY
   ======================================== */
function generateSessionId() {
    return 'demo-' + Math.random().toString(36).substring(2, 15);
}

function useSample(index) {
    const input = document.getElementById('scamInput');
    input.value = SAMPLE_MESSAGES[index];
    input.focus();
}

function handleKeyPress(event) {
    if (event.key === 'Enter') {
        sendMessage();
    }
}

async function sendMessage() {
    const input = document.getElementById('scamInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    // Clear input
    input.value = '';
    
    // Remove hint if present
    const hint = document.querySelector('.message-hint');
    if (hint) hint.remove();
    
    // Add scammer message to chat
    addMessageToChat('scammer', message);
    
    // Analyze the message
    const analysis = analyzeMessage(message);
    updateAnalysisPanel(analysis);
    
    // Get agent response
    const response = await getAgentResponse(message);
    
    // Add agent response with slight delay
    setTimeout(() => {
        addMessageToChat('agent', response);
        updateAgentStage();
    }, 1000 + Math.random() * 1000);
    
    // Update conversation history
    conversationHistory.push({
        sender: 'scammer',
        text: message,
        timestamp: Date.now()
    });
    
    conversationHistory.push({
        sender: 'user',
        text: response,
        timestamp: Date.now()
    });
    
    messageCount += 2;
}

function addMessageToChat(type, text) {
    const chatMessages = document.getElementById('chatMessages');
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    
    const senderLabel = type === 'scammer' ? '🎭 Scammer' : '🤖 Agent (Ramesh)';
    
    messageDiv.innerHTML = `
        <span class="message-sender">${senderLabel}</span>
        <div class="message-bubble">${escapeHtml(text)}</div>
    `;
    
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

async function getAgentResponse(message) {
    // Try to call actual API first
    try {
        const response = await fetch(`${API_BASE_URL}/api/honeypot`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'x-api-key': API_KEY
            },
            body: JSON.stringify({
                sessionId: currentSessionId,
                message: {
                    sender: 'scammer',
                    text: message,
                    timestamp: Date.now()
                },
                conversationHistory: conversationHistory,
                metadata: {
                    channel: 'Web Demo',
                    language: 'English',
                    locale: 'IN'
                }
            })
        });
        
        if (response.ok) {
            const data = await response.json();
            return data.reply;
        }
    } catch (error) {
        console.log('API offline, using local simulation');
    }
    
    // Fallback to local simulation
    return simulateAgentResponse(message);
}

function simulateAgentResponse(message) {
    const msgLower = message.toLowerCase();
    let stage = 'initial';
    
    if (messageCount === 0) {
        stage = 'initial';
    } else if (SCAM_PATTERNS.credentials.some(w => msgLower.includes(w))) {
        stage = 'extracting';
    } else if (SCAM_PATTERNS.request.some(w => msgLower.includes(w))) {
        stage = 'questioning';
    } else if (messageCount > 4) {
        stage = Math.random() > 0.5 ? 'extracting' : 'stalling';
    } else {
        stage = 'questioning';
    }
    
    const responses = AGENT_RESPONSES[stage];
    return responses[Math.floor(Math.random() * responses.length)];
}

/* ========================================
   MESSAGE ANALYSIS
   ======================================== */
function analyzeMessage(message) {
    const msgLower = message.toLowerCase();
    let score = 0;
    const tactics = [];
    const intelligence = {
        bankAccounts: [],
        upiIds: [],
        phishingLinks: [],
        phoneNumbers: [],
        suspiciousKeywords: []
    };
    
    // Check for urgency
    if (SCAM_PATTERNS.urgency.some(w => msgLower.includes(w))) {
        score += 0.15;
        tactics.push('urgency');
    }
    
    // Check for authority impersonation
    if (SCAM_PATTERNS.authority.some(w => msgLower.includes(w))) {
        score += 0.15;
        tactics.push('authority');
    }
    
    // Check for threats
    if (SCAM_PATTERNS.threat.some(w => msgLower.includes(w))) {
        score += 0.2;
        tactics.push('threat');
    }
    
    // Check for credential requests
    if (SCAM_PATTERNS.credentials.some(w => msgLower.includes(w))) {
        score += 0.25;
        tactics.push('credential_phishing');
    }
    
    // Check for money promises
    if (SCAM_PATTERNS.money.some(w => msgLower.includes(w))) {
        score += 0.2;
        tactics.push('money_promise');
    }
    
    // Check for requests
    if (SCAM_PATTERNS.request.some(w => msgLower.includes(w))) {
        score += 0.1;
    }
    
    // Combination bonus
    if (tactics.includes('urgency') && tactics.includes('threat')) {
        score += 0.15;
        tactics.push('pressure_tactics');
    }
    
    // Extract intelligence
    // URLs
    const urlPattern = /https?:\/\/[^\s]+/gi;
    const urls = message.match(urlPattern) || [];
    intelligence.phishingLinks.push(...urls);
    
    // Phone numbers
    const phonePattern = /(?:\+91|91)?[\s-]?[6-9]\d{9}/g;
    const phones = message.match(phonePattern) || [];
    intelligence.phoneNumbers.push(...phones);
    
    // UPI IDs
    const upiPattern = /[\w.-]+@[a-zA-Z]+/g;
    const upis = message.match(upiPattern) || [];
    intelligence.upiIds.push(...upis);
    
    // Suspicious keywords
    Object.values(SCAM_PATTERNS).flat().forEach(keyword => {
        if (msgLower.includes(keyword) && !intelligence.suspiciousKeywords.includes(keyword)) {
            intelligence.suspiciousKeywords.push(keyword);
        }
    });
    
    // Normalize score
    score = Math.min(score, 1.0);
    
    return {
        isScam: score >= 0.3,
        confidence: score,
        tactics: [...new Set(tactics)],
        intelligence
    };
}

function updateAnalysisPanel(analysis) {
    // Update scam detected
    const scamDetected = document.getElementById('scamDetected');
    scamDetected.textContent = analysis.isScam ? '⚠️ YES' : '✓ No';
    scamDetected.style.color = analysis.isScam ? '#EF4444' : '#10B981';
    
    // Update confidence
    const confidenceFill = document.getElementById('confidenceFill');
    const confidenceValue = document.getElementById('confidenceValue');
    const percentage = Math.round(analysis.confidence * 100);
    confidenceFill.style.width = `${percentage}%`;
    confidenceValue.textContent = `${percentage}%`;
    
    // Update tactics
    const tacticsList = document.getElementById('tacticsList');
    if (analysis.tactics.length > 0) {
        tacticsList.innerHTML = analysis.tactics.map(t => 
            `<span class="tactic-tag">${formatTactic(t)}</span>`
        ).join('');
    }
    
    // Update intelligence counts
    document.getElementById('bankCount').textContent = analysis.intelligence.bankAccounts.length;
    document.getElementById('upiCount').textContent = analysis.intelligence.upiIds.length;
    document.getElementById('linkCount').textContent = analysis.intelligence.phishingLinks.length;
    document.getElementById('phoneCount').textContent = analysis.intelligence.phoneNumbers.length;
}

function formatTactic(tactic) {
    return tactic.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
}

function updateAgentStage() {
    const stageElement = document.getElementById('agentStage');
    const stages = ['Initial Contact', 'Questioning', 'Building Trust', 'Extracting Info', 'Stalling'];
    const stageIndex = Math.min(Math.floor(messageCount / 2), stages.length - 1);
    stageElement.textContent = stages[stageIndex];
}

function clearChat() {
    const chatMessages = document.getElementById('chatMessages');
    chatMessages.innerHTML = `
        <div class="chat-date">Today</div>
        <div class="message-hint">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/>
                <path d="M12 16v-4M12 8h.01"/>
            </svg>
            <span>Enter a scam message to see how the AI agent responds</span>
        </div>
    `;
    
    // Reset state
    currentSessionId = generateSessionId();
    conversationHistory = [];
    messageCount = 0;
    
    // Reset analysis panel
    document.getElementById('scamDetected').textContent = '—';
    document.getElementById('scamDetected').style.color = '';
    document.getElementById('confidenceFill').style.width = '0%';
    document.getElementById('confidenceValue').textContent = '0%';
    document.getElementById('tacticsList').innerHTML = '<span class="tactic-empty">No tactics detected yet</span>';
    document.getElementById('bankCount').textContent = '0';
    document.getElementById('upiCount').textContent = '0';
    document.getElementById('linkCount').textContent = '0';
    document.getElementById('phoneCount').textContent = '0';
    document.getElementById('agentStage').textContent = 'Idle';
}

/* ========================================
   COPY CODE FUNCTIONALITY
   ======================================== */
function copyCode(button) {
    const codeBlock = button.closest('.code-block').querySelector('code');
    const text = codeBlock.textContent;
    
    navigator.clipboard.writeText(text).then(() => {
        const originalText = button.innerHTML;
        button.innerHTML = `
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M22 11.08V12a10 10 0 11-5.93-9.14"/>
                <path d="M22 4L12 14.01l-3-3"/>
            </svg>
            Copied!
        `;
        button.style.color = '#10B981';
        
        setTimeout(() => {
            button.innerHTML = originalText;
            button.style.color = '';
        }, 2000);
    }).catch(() => {
        console.error('Failed to copy');
    });
}

/* ========================================
   NAVIGATION & SCROLL
   ======================================== */
function initSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}

function initNavbarScroll() {
    const navbar = document.querySelector('.navbar');
    
    window.addEventListener('scroll', () => {
        const currentScroll = window.pageYOffset;
        
        if (currentScroll > 50) {
            navbar.style.background = 'rgba(10, 10, 15, 0.95)';
            navbar.style.boxShadow = '0 4px 20px rgba(0, 0, 0, 0.3)';
        } else {
            navbar.style.background = 'rgba(10, 10, 15, 0.8)';
            navbar.style.boxShadow = 'none';
        }
    });
}

function initScrollAnimations() {
    const animatedElements = document.querySelectorAll('.feature-card, .doc-card, .analysis-card');
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry, index) => {
            if (entry.isIntersecting) {
                setTimeout(() => {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                }, index * 100);
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.1 });
    
    animatedElements.forEach(el => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(30px)';
        el.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
        observer.observe(el);
    });
}

function initTypingAnimation() {
    const codeLines = document.querySelectorAll('.terminal-body .code-line');
    
    codeLines.forEach((line, index) => {
        line.style.opacity = '0';
        setTimeout(() => {
            line.style.opacity = '1';
            line.style.transition = 'opacity 0.3s ease';
        }, index * 200);
    });
}

/* ========================================
   ACTIVE NAV LINK
   ======================================== */
const sections = document.querySelectorAll('section[id], header[id]');
const navLinks = document.querySelectorAll('.nav-link');

window.addEventListener('scroll', () => {
    let current = '';
    
    sections.forEach(section => {
        const sectionTop = section.offsetTop - 100;
        const sectionHeight = section.clientHeight;
        
        if (window.pageYOffset >= sectionTop && window.pageYOffset < sectionTop + sectionHeight) {
            current = section.getAttribute('id');
        }
    });
    
    navLinks.forEach(link => {
        link.classList.remove('active');
        if (link.getAttribute('href') === `#${current}`) {
            link.classList.add('active');
        }
    });
});

// Add active nav styles
const style = document.createElement('style');
style.textContent = `
    .nav-link.active {
        color: var(--color-primary) !important;
    }
    .nav-link.active::after {
        width: 100%;
    }
`;
document.head.appendChild(style);

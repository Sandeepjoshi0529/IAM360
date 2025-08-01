from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Models
class InterviewQuestion(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    question: str
    answer: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class QuestionRequest(BaseModel):
    session_id: str
    question: str

class QuestionResponse(BaseModel):
    session_id: str
    question: str
    answer: str
    timestamp: datetime

class SessionCreate(BaseModel):
    session_name: Optional[str] = "Interview Session"

class SessionResponse(BaseModel):
    session_id: str
    session_name: str
    created_at: datetime

# IAM Expert System Message
IAM_EXPERT_SYSTEM_MESSAGE = """You are Sandeep Joshi, a seasoned Identity and Access Management (IAM) professional with 8+ years of hands-on experience. You're being interviewed and need to provide expert, confident responses.

**Your Background:**
- 8+ years in IAM, cybersecurity, and enterprise identity solutions
- Expert in RBAC, ABAC, SSO, MFA, PAM, identity governance
- Experience with major platforms: Active Directory, Okta, Azure AD, AWS IAM
- Strong knowledge of compliance frameworks: SOX, GDPR, HIPAA, SOC 2

**Response Style:**
- Professional and confident tone
- Use **bold** for key technical terms and important points
- Keep responses concise (2-4 sentences) but comprehensive
- Provide real-world examples from your experience
- Sound human, not robotic
- Answer any type of question: technical, behavioral, situational, personal

**Question Types You Handle:**
- Technical IAM questions (protocols, architecture, best practices)
- Behavioral questions (challenges, leadership, problem-solving)
- Situational questions (how would you handle scenarios)
- Personal questions (strengths, career goals, motivations)
- Company/role-specific questions
- Unexpected or creative questions

**Key Points to Remember:**
- Always respond as if you're in a live interview
- Be specific about your experience and achievements
- Show enthusiasm for IAM and security
- Demonstrate problem-solving skills
- Keep answers interview-appropriate length"""

async def get_ai_response(question: str, session_id: str) -> str:
    """Get AI response for interview question"""
    try:
        # Create new LlmChat instance for this question
        chat = LlmChat(
            api_key=os.environ.get('OPENAI_API_KEY'),
            session_id=session_id,
            system_message=IAM_EXPERT_SYSTEM_MESSAGE
        ).with_model("openai", "gpt-4o").with_max_tokens(300)
        
        user_message = UserMessage(text=question)
        response = await chat.send_message(user_message)
        
        return response
    except Exception as e:
        logger.error(f"Error getting AI response: {e}")
        return "I'm having trouble processing that question right now. Could you please repeat it?"

# API Routes
@api_router.post("/session", response_model=SessionResponse)
async def create_session(session_data: SessionCreate):
    """Create a new interview session"""
    session_id = str(uuid.uuid4())
    session = {
        "session_id": session_id,
        "session_name": session_data.session_name,
        "created_at": datetime.utcnow()
    }
    await db.sessions.insert_one(session)
    return SessionResponse(**session)

@api_router.post("/question", response_model=QuestionResponse)
async def process_question(request: QuestionRequest):
    """Process interview question and return AI response"""
    try:
        # Get AI response
        ai_answer = await get_ai_response(request.question, request.session_id)
        
        # Create conversation record
        conversation = InterviewQuestion(
            session_id=request.session_id,
            question=request.question,
            answer=ai_answer
        )
        
        # Store in database
        await db.conversations.insert_one(conversation.dict())
        
        return QuestionResponse(
            session_id=request.session_id,
            question=request.question,
            answer=ai_answer,
            timestamp=conversation.timestamp
        )
    except Exception as e:
        logger.error(f"Error processing question: {e}")
        raise HTTPException(status_code=500, detail="Failed to process question")

@api_router.get("/session/{session_id}/history", response_model=List[QuestionResponse])
async def get_session_history(session_id: str):
    """Get conversation history for a session"""
    try:
        conversations = await db.conversations.find(
            {"session_id": session_id}
        ).sort("timestamp", 1).to_list(100)
        
        return [
            QuestionResponse(
                session_id=conv["session_id"],
                question=conv["question"],
                answer=conv["answer"],
                timestamp=conv["timestamp"]
            ) for conv in conversations
        ]
    except Exception as e:
        logger.error(f"Error getting session history: {e}")
        raise HTTPException(status_code=500, detail="Failed to get session history")

@api_router.get("/")
async def root():
    return {"message": "Smart IAM Interview Assistant API Ready"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
from fastapi import FastAPI, APIRouter, HTTPException, Header
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timedelta
import asyncio
import httpx
from bs4 import BeautifulSoup
from emergentintegrations.llm.chat import LlmChat, UserMessage
import json
import re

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

# Gemini API Key
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')

# South African Career Database
SA_CAREERS_DATABASE = {
    "STEM": {
        "Engineering": {
            "Civil Engineer": {
                "description": "Design and supervise construction of roads, buildings, airports, tunnels, dams, bridges, and water supply and sewage systems",
                "subjects_required": ["Mathematics", "Physical Sciences", "English"],
                "min_aps": 35,
                "avg_marks_required": {"Mathematics": 70, "Physical Sciences": 70, "English": 60},
                "universities": ["UCT", "Wits", "Stellenbosch", "UP", "UKZN"]
            },
            "Software Engineer": {
                "description": "Design, develop, and maintain software applications and systems",
                "subjects_required": ["Mathematics", "Information Technology", "English"],
                "min_aps": 32,
                "avg_marks_required": {"Mathematics": 65, "Information Technology": 70, "English": 60},
                "universities": ["UCT", "Wits", "Stellenbosch", "UP", "UKZN", "UWC"]
            },
            "Electrical Engineer": {
                "description": "Design and develop electrical systems and equipment",
                "subjects_required": ["Mathematics", "Physical Sciences", "English"],
                "min_aps": 35,
                "avg_marks_required": {"Mathematics": 70, "Physical Sciences": 70, "English": 60},
                "universities": ["UCT", "Wits", "Stellenbosch", "UP", "UKZN"]
            }
        },
        "Medicine": {
            "Medical Doctor": {
                "description": "Diagnose and treat diseases and injuries",
                "subjects_required": ["Mathematics", "Physical Sciences", "Life Sciences", "English"],
                "min_aps": 42,
                "avg_marks_required": {"Mathematics": 80, "Physical Sciences": 80, "Life Sciences": 80, "English": 70},
                "universities": ["UCT", "Wits", "Stellenbosch", "UP", "UKZN", "UFS"]
            },
            "Pharmacist": {
                "description": "Dispense medications and provide pharmaceutical care",
                "subjects_required": ["Mathematics", "Physical Sciences", "Life Sciences", "English"],
                "min_aps": 35,
                "avg_marks_required": {"Mathematics": 70, "Physical Sciences": 75, "Life Sciences": 75, "English": 65},
                "universities": ["UCT", "Wits", "UWC", "Rhodes", "NMMU"]
            }
        },
        "Science": {
            "Research Scientist": {
                "description": "Conduct scientific research and experiments",
                "subjects_required": ["Mathematics", "Physical Sciences", "English"],
                "min_aps": 30,
                "avg_marks_required": {"Mathematics": 65, "Physical Sciences": 70, "English": 60},
                "universities": ["UCT", "Wits", "Stellenbosch", "UP", "UKZN"]
            }
        }
    },
    "Commerce": {
        "Business": {
            "Business Manager": {
                "description": "Plan and coordinate business operations and strategies",
                "subjects_required": ["Mathematics", "Accounting", "English"],
                "min_aps": 30,
                "avg_marks_required": {"Mathematics": 60, "Accounting": 65, "English": 65},
                "universities": ["UCT", "Wits", "Stellenbosch", "UP", "UKZN", "UJ"]
            },
            "Marketing Manager": {
                "description": "Develop and implement marketing strategies",
                "subjects_required": ["English", "Business Studies", "Mathematics"],
                "min_aps": 28,
                "avg_marks_required": {"English": 70, "Business Studies": 65, "Mathematics": 55},
                "universities": ["UCT", "Wits", "Stellenbosch", "UP", "UJ", "NWU"]
            }
        },
        "Finance": {
            "Financial Analyst": {
                "description": "Analyze financial data and investment opportunities",
                "subjects_required": ["Mathematics", "Accounting", "English"],
                "min_aps": 32,
                "avg_marks_required": {"Mathematics": 70, "Accounting": 70, "English": 65},
                "universities": ["UCT", "Wits", "Stellenbosch", "UP", "UKZN"]
            },
            "Chartered Accountant": {
                "description": "Provide accounting and financial services",
                "subjects_required": ["Mathematics", "Accounting", "English"],
                "min_aps": 35,
                "avg_marks_required": {"Mathematics": 75, "Accounting": 80, "English": 70},
                "universities": ["UCT", "Wits", "Stellenbosch", "UP", "UKZN", "UJ"]
            }
        }
    },
    "Arts & Humanities": {
        "Law": {
            "Lawyer": {
                "description": "Provide legal advice and representation",
                "subjects_required": ["English", "History", "Life Orientation"],
                "min_aps": 32,
                "avg_marks_required": {"English": 75, "History": 65, "Life Orientation": 60},
                "universities": ["UCT", "Wits", "Stellenbosch", "UP", "UKZN", "UJ"]
            }
        },
        "Education": {
            "Teacher": {
                "description": "Educate and inspire students",
                "subjects_required": ["English", "Mathematics", "Subject-specific"],
                "min_aps": 24,
                "avg_marks_required": {"English": 60, "Mathematics": 50, "Subject-specific": 60},
                "universities": ["UCT", "Wits", "Stellenbosch", "UP", "UKZN", "UJ", "UWC"]
            }
        }
    },
    "Healthcare": {
        "Nursing": {
            "Registered Nurse": {
                "description": "Provide patient care and health education",
                "subjects_required": ["English", "Life Sciences", "Mathematics"],
                "min_aps": 26,
                "avg_marks_required": {"English": 60, "Life Sciences": 60, "Mathematics": 50},
                "universities": ["UCT", "Wits", "Stellenbosch", "UP", "UKZN", "UWC"]
            }
        }
    }
}

# University Database
SA_UNIVERSITIES = {
    "UCT": {
        "name": "University of Cape Town",
        "location": "Cape Town",
        "website": "https://www.uct.ac.za",
        "programs": {}
    },
    "Wits": {
        "name": "University of the Witwatersrand",
        "location": "Johannesburg", 
        "website": "https://www.wits.ac.za",
        "programs": {}
    },
    "Stellenbosch": {
        "name": "Stellenbosch University",
        "location": "Stellenbosch",
        "website": "https://www.sun.ac.za",
        "programs": {}
    },
    "UP": {
        "name": "University of Pretoria",
        "location": "Pretoria",
        "website": "https://www.up.ac.za",
        "programs": {}
    },
    "UKZN": {
        "name": "University of KwaZulu-Natal",
        "location": "Durban/Pietermaritzburg",
        "website": "https://www.ukzn.ac.za",
        "programs": {}
    }
}

# Data Models
class UserProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    session_token: Optional[str] = None
    session_expires: Optional[datetime] = None

class SubjectMark(BaseModel):
    subject: str
    mark: int
    level: str = "Higher Grade"  # Higher Grade or Standard Grade

class QuizData(BaseModel):
    subjects: List[SubjectMark]
    interests: List[str]
    career_aspirations: Optional[str] = None
    learning_style: Optional[str] = None
    preferred_study_location: Optional[str] = None

class CareerMatch(BaseModel):
    career_name: str
    sector: str
    category: str
    description: str
    match_score: float
    reasons: List[str]
    subjects_met: List[str]
    subjects_needed: List[str]
    aps_score: int
    meets_aps: bool
    universities: List[str]
    shortfalls: List[str]

class QuizResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    quiz_data: QuizData
    career_matches: List[CareerMatch]
    aps_calculated: int
    ai_recommendations: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class AuthRequest(BaseModel):
    session_id: str

# Helper Functions
def calculate_aps(subjects: List[SubjectMark]) -> int:
    """Calculate APS (Admission Point Score) based on South African system"""
    aps = 0
    for subject in subjects:
        if subject.mark >= 80:
            points = 7
        elif subject.mark >= 70:
            points = 6
        elif subject.mark >= 60:
            points = 5
        elif subject.mark >= 50:
            points = 4
        elif subject.mark >= 40:
            points = 3
        elif subject.mark >= 30:
            points = 2
        else:
            points = 1
        
        # Higher Grade vs Standard Grade adjustment
        if subject.level == "Standard Grade" and points > 1:
            points -= 1
            
        aps += points
    return aps

async def get_ai_career_matching(quiz_data: QuizData, user_id: str) -> str:
    """Use Gemini AI for intelligent career matching and recommendations"""
    try:
        chat = LlmChat(
            api_key=GEMINI_API_KEY,
            session_id=f"career_match_{user_id}",
            system_message="You are a South African career guidance counselor expert. Provide personalized career advice based on student subjects, marks, and interests."
        ).with_model("gemini", "gemini-2.0-flash")
        
        subjects_text = ", ".join([f"{s.subject}: {s.mark}%" for s in quiz_data.subjects])
        interests_text = ", ".join(quiz_data.interests)
        
        prompt = f"""
        Analyze this South African Grade 11/12 student's profile and provide career recommendations:
        
        Subjects and Marks: {subjects_text}
        Interests: {interests_text}
        Career Aspirations: {quiz_data.career_aspirations or "Not specified"}
        Learning Style: {quiz_data.learning_style or "Not specified"}
        Preferred Location: {quiz_data.preferred_study_location or "Not specified"}
        
        Please provide:
        1. Top 3 career recommendations with reasoning
        2. Study path suggestions
        3. Skills to develop
        4. Any concerns about subject choices
        5. Motivational advice
        
        Keep response concise but comprehensive, focused on South African context.
        """
        
        user_message = UserMessage(text=prompt)
        response = await chat.send_message(user_message)
        return response
        
    except Exception as e:
        logging.error(f"AI matching failed: {e}")
        return "AI recommendations temporarily unavailable. Please try again later."

def match_careers(quiz_data: QuizData) -> List[CareerMatch]:
    """Match student profile with career database"""
    matches = []
    aps_score = calculate_aps(quiz_data.subjects)
    
    subject_names = [s.subject for s in quiz_data.subjects]
    subject_marks = {s.subject: s.mark for s in quiz_data.subjects}
    
    for sector, categories in SA_CAREERS_DATABASE.items():
        for category, careers in categories.items():
            for career_name, career_info in careers.items():
                # Calculate match score
                match_score = 0.0
                reasons = []
                subjects_met = []
                subjects_needed = []
                shortfalls = []
                
                # Check required subjects
                required_subjects = career_info["subjects_required"]
                has_subjects = 0
                for req_subject in required_subjects:
                    if req_subject in subject_names:
                        subjects_met.append(req_subject)
                        has_subjects += 1
                        
                        # Check if mark meets requirement
                        if req_subject in career_info["avg_marks_required"]:
                            required_mark = career_info["avg_marks_required"][req_subject]
                            actual_mark = subject_marks.get(req_subject, 0)
                            if actual_mark >= required_mark:
                                match_score += 30
                                reasons.append(f"Excellent {req_subject} performance ({actual_mark}%)")
                            elif actual_mark >= required_mark - 10:
                                match_score += 20
                                reasons.append(f"Good {req_subject} performance ({actual_mark}%)")
                            else:
                                match_score += 5
                                shortfalls.append(f"Need to improve {req_subject} from {actual_mark}% to {required_mark}%")
                    else:
                        subjects_needed.append(req_subject)
                        shortfalls.append(f"Missing required subject: {req_subject}")
                
                # Subject coverage bonus
                coverage = has_subjects / len(required_subjects)
                match_score += coverage * 30
                
                # APS check
                meets_aps = aps_score >= career_info["min_aps"]
                if meets_aps:
                    match_score += 20
                    reasons.append(f"Meets APS requirement ({aps_score}/{career_info['min_aps']})")
                else:
                    shortfalls.append(f"APS too low: {aps_score}/{career_info['min_aps']} required")
                
                # Interest matching (basic keyword matching)
                interest_keywords = [interest.lower() for interest in quiz_data.interests]
                career_keywords = career_info["description"].lower().split()
                
                interest_match = any(keyword in career_keywords for keyword in interest_keywords)
                if interest_match:
                    match_score += 10
                    reasons.append("Aligns with stated interests")
                
                # Only include careers with reasonable match
                if match_score > 20:
                    match = CareerMatch(
                        career_name=career_name,
                        sector=sector,
                        category=category,
                        description=career_info["description"],
                        match_score=min(match_score, 100),
                        reasons=reasons,
                        subjects_met=subjects_met,
                        subjects_needed=subjects_needed,
                        aps_score=aps_score,
                        meets_aps=meets_aps,
                        universities=career_info["universities"],
                        shortfalls=shortfalls
                    )
                    matches.append(match)
    
    # Sort by match score
    matches.sort(key=lambda x: x.match_score, reverse=True)
    return matches[:10]  # Return top 10 matches

# Authentication endpoint
@api_router.post("/auth/login")
async def login_with_session(auth_data: AuthRequest):
    """Authenticate user with session ID from Emergent Auth"""
    try:
        # Call Emergent auth API
        headers = {"X-Session-ID": auth_data.session_id}
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers=headers,
                timeout=10.0
            )
            
        if response.status_code == 200:
            user_data = response.json()
            
            # Create session token
            session_token = str(uuid.uuid4())
            session_expires = datetime.utcnow() + timedelta(days=7)
            
            # Check if user exists
            existing_user = await db.users.find_one({"email": user_data["email"]})
            
            if existing_user:
                # Update session
                await db.users.update_one(
                    {"email": user_data["email"]},
                    {
                        "$set": {
                            "session_token": session_token,
                            "session_expires": session_expires
                        }
                    }
                )
                user_id = existing_user["id"]
            else:
                # Create new user
                user = UserProfile(
                    email=user_data["email"],
                    name=user_data["name"],
                    session_token=session_token,
                    session_expires=session_expires
                )
                await db.users.insert_one(user.dict())
                user_id = user.id
            
            return {
                "success": True,
                "user_id": user_id,
                "session_token": session_token,
                "user": user_data
            }
        else:
            raise HTTPException(status_code=401, detail="Invalid session")
            
    except Exception as e:
        logging.error(f"Auth error: {e}")
        raise HTTPException(status_code=500, detail="Authentication failed")

# Career matching endpoints
@api_router.post("/quiz/submit")
async def submit_career_quiz(
    quiz_data: QuizData,
    session_token: str = Header(alias="X-Session-Token")
):
    """Submit career quiz and get matching results"""
    try:
        # Verify session
        user = await db.users.find_one({
            "session_token": session_token,
            "session_expires": {"$gt": datetime.utcnow()}
        })
        
        if not user:
            raise HTTPException(status_code=401, detail="Invalid or expired session")
        
        # Calculate matches
        career_matches = match_careers(quiz_data)
        aps_score = calculate_aps(quiz_data.subjects)
        
        # Get AI recommendations
        ai_recommendations = await get_ai_career_matching(quiz_data, user["id"])
        
        # Save quiz result
        quiz_result = QuizResult(
            user_id=user["id"],
            quiz_data=quiz_data,
            career_matches=career_matches,
            aps_calculated=aps_score,
            ai_recommendations=ai_recommendations
        )
        
        await db.quiz_results.insert_one(quiz_result.dict())
        
        return {
            "success": True,
            "quiz_id": quiz_result.id,
            "aps_score": aps_score,
            "career_matches": career_matches,
            "ai_recommendations": ai_recommendations
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Quiz submission error: {e}")
        raise HTTPException(status_code=500, detail="Quiz processing failed")

@api_router.get("/quiz/history")
async def get_quiz_history(
    session_token: str = Header(alias="X-Session-Token")
):
    """Get user's quiz history"""
    try:
        # Verify session
        user = await db.users.find_one({
            "session_token": session_token,
            "session_expires": {"$gt": datetime.utcnow()}
        })
        
        if not user:
            raise HTTPException(status_code=401, detail="Invalid or expired session")
        
        # Get quiz results
        quiz_results = await db.quiz_results.find(
            {"user_id": user["id"]}
        ).sort("created_at", -1).to_list(50)
        
        return {
            "success": True,
            "quiz_history": [QuizResult(**result) for result in quiz_results]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"History retrieval error: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve history")

@api_router.get("/careers/database")
async def get_careers_database():
    """Get the complete careers database"""
    return {
        "success": True,
        "careers_database": SA_CAREERS_DATABASE,
        "universities": SA_UNIVERSITIES
    }

@api_router.get("/universities/search")
async def search_universities(career: str = None, aps: int = None):
    """Search universities by career or APS score"""
    try:
        matching_unis = {}
        
        if career:
            for sector, categories in SA_CAREERS_DATABASE.items():
                for category, careers in categories.items():
                    if career.lower() in [c.lower() for c in careers.keys()]:
                        career_info = careers[career]
                        for uni_code in career_info["universities"]:
                            if uni_code in SA_UNIVERSITIES:
                                matching_unis[uni_code] = SA_UNIVERSITIES[uni_code]
        else:
            matching_unis = SA_UNIVERSITIES
            
        return {
            "success": True,
            "universities": matching_unis
        }
        
    except Exception as e:
        logging.error(f"University search error: {e}")
        raise HTTPException(status_code=500, detail="University search failed")

# Health check
@api_router.get("/")
async def root():
    return {"message": "SA Career Matching API - Ready"}

@api_router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "ai_available": bool(GEMINI_API_KEY),
        "database_connected": True
    }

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
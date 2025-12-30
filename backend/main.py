from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import sys
import os
import json

# Add parent directory to path to allow imports from utils
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.gemini_service import GeminiService
from utils.hospital_finder import HospitalFinder
from utils.image_processor import ImageProcessor
from backend.models import ChatRequest, ChatResponse, AnalysisResponse, HospitalResponse

app = FastAPI(title="Skin Disease Detector API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For dev, allow all
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from fastapi import Depends

from backend.database import get_db, engine
from backend import models_db

# Initialize Services
gemini_service = GeminiService()
hospital_finder = HospitalFinder()

@app.get("/health")
async def health_check():
    return {"status": "ok"}

@app.post("/api/login")
async def login(credentials: dict = Body(...), db: Session = Depends(get_db)):
    email = credentials.get("email")
    password = credentials.get("password") # In real app, verify hash
    
    user = db.query(models_db.User).filter(models_db.User.email == email).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials or user not found. Please sign up.")
    
    # In a real app we would check password hash here
    # if not verify_password(password, user.hashed_password): raise ...

    return {
        "token": f"user-{user.id}", 
        "user": {"name": user.full_name, "email": user.email, "id": user.id}
    }

@app.post("/api/register")
async def register(user_data: dict = Body(...), db: Session = Depends(get_db)):
    email = user_data.get("email")
    full_name = user_data.get("full_name", "User")
    password = user_data.get("password")
    
    existing = db.query(models_db.User).filter(models_db.User.email == email).first()
    if existing:
         raise HTTPException(status_code=400, detail="Email already registered.")
    
    new_user = models_db.User(email=email, full_name=full_name, hashed_password=password) # Hash in real app
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return {
        "token": f"user-{new_user.id}", 
        "user": {"name": new_user.full_name, "email": new_user.email, "id": new_user.id}
    }

@app.get("/api/stats")
async def get_stats(db: Session = Depends(get_db)):
    total_scans = db.query(models_db.Scan).count()
    conditions_detected = db.query(models_db.Scan).filter(models_db.Scan.condition_name != "Unknown").count()
    active_users = db.query(models_db.User).count()
    
    # Get last 5 scans
    recent_scans = db.query(models_db.Scan).order_by(models_db.Scan.timestamp.desc()).limit(5).all()
    recent_activity = []
    for scan in recent_scans:
        recent_activity.append({
            "id": scan.id,
            "type": "scan",
            "name": f"{scan.modality.capitalize()}: {scan.condition_name}",
            "time": scan.timestamp.strftime("%I:%M %p"),
            "status": "Completed"
        })

    return {
        "total_scans": total_scans,
        "conditions_detected": conditions_detected,
        "active_users": active_users,
        "recent_activity": recent_activity
    }

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        response = gemini_service.generate_text_response(
            request.message,
            chat_history=request.history
        )
        return ChatResponse(response=response)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analyze")
async def analyze_image(
    file: UploadFile = File(...),
    context: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    try:
        if file.content_type not in ["image/jpeg", "image/png", "image/jpg"]:
             raise HTTPException(status_code=400, detail="Invalid image type")
             
        contents = await file.read()
        
        # 1. Classify
        modality = gemini_service.classify_image(contents)
        
        if modality == 'other':
             raise HTTPException(status_code=400, detail="Image does not appear to be skin or eye related.")
        
        if modality == 'rate_limit':
             raise HTTPException(status_code=429, detail="API Rate Limit Exceeded.")

        # 2. Analyze
        analysis_str = gemini_service.analyze_skin_image(
            contents,
            user_message=context,
            modality=modality
        )
        
        # Parse JSON
        try:
            analysis_json = json.loads(analysis_str)
        except:
             analysis_json = {"raw_text": analysis_str, "summary": "Analysis completed", "conditions": []}

        # 3. Save to Real DB
        condition_name = "Unknown"
        confidence = 0.0
        severity = "Unknown"
        
        if analysis_json.get("conditions"):
             cond = analysis_json["conditions"][0]
             condition_name = cond.get("name", "Unknown")
             confidence = float(cond.get("confidence", 0.0))
             severity = analysis_json.get("severity_assessment", "Unknown")
        
        # Determine user (Demo user for now if we don't pass token)
        # In a real app we'd decode the JWT. Here we'll attach to the first user or create one.
        user = db.query(models_db.User).first()
        if not user:
             user = models_db.User(email="demo@example.com", full_name="Demo User")
             db.add(user)
             db.commit()
             db.refresh(user)

        new_scan = models_db.Scan(
            user_id=user.id,
            modality=modality,
            condition_name=condition_name,
            confidence=confidence,
            severity=severity,
            timestamp=datetime.utcnow()
        )
        db.add(new_scan)
        db.commit()

        return {"analysis": analysis_json, "modality": modality}

    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/hospitals", response_model=HospitalResponse)
async def get_hospitals(
    lat: float, 
    lon: float, 
    keywords: str = "dermatology"
):
    try:
        # Check cache or just run finder
        hospital_list = hospital_finder.find_nearby_hospitals(
            latitude=lat,
            longitude=lon,
            max_distance=20.0,
            specialty_keywords=keywords.split(',')
        )
        
        # If empty, try wider
        if not hospital_list:
             hospital_list = hospital_finder.find_nearby_hospitals(
                latitude=lat,
                longitude=lon,
                max_distance=100.0,
                specialty_keywords=keywords.split(',')
            )
            
        summary = hospital_finder.get_hospital_summary(hospital_list)
        
        return HospitalResponse(hospitals=hospital_list, summary=summary)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

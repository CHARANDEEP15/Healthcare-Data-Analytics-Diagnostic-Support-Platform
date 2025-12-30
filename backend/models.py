from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class ChatRequest(BaseModel):
    message: str
    history: Optional[List[Dict[str, str]]] = []

class ChatResponse(BaseModel):
    response: str
    
class AnalysisResponse(BaseModel):
    # We will pass the raw JSON from Gemini, but we can structure common fields
    analysis: Dict[str, Any]
    modality: str

class Hospital(BaseModel):
    id: int
    name: str
    specialty: str
    address: str
    phone: str
    latitude: float
    longitude: float
    rating: float
    website: str
    distance_km: Optional[float] = None
    relevance: Optional[str] = None

class HospitalResponse(BaseModel):
    hospitals: List[Hospital]
    summary: Dict[str, Any]

class StatsResponse(BaseModel):
    total_scans: int
    conditions_detected: int
    active_users: int
    recent_activity: List[Dict[str, Any]]


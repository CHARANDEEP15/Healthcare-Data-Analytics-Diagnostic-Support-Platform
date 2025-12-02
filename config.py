"""
Configuration file for Skin Disease Detector Application
Handles API keys and application settings
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Try to import streamlit for secrets (for deployment)
try:
    import streamlit as st
    STREAMLIT_AVAILABLE = True
except ImportError:
    STREAMLIT_AVAILABLE = False

class Config:
    """Application configuration class"""
    
    # Gemini API Configuration
    # Try Streamlit secrets first (for cloud deployment), then fall back to .env
    if STREAMLIT_AVAILABLE:
        try:
            GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY"))
        except:
            GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    else:
        GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = "gemini-2.0-flash-exp"
    
    # Application Settings
    APP_TITLE = "🏥 AI Skin Disease Detector"
    APP_ICON = "🔬"
    MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB
    ALLOWED_IMAGE_TYPES = ["jpg", "jpeg", "png"]
    
    # Map Settings
    DEFAULT_LATITUDE = 37.7749  # San Francisco (default)
    DEFAULT_LONGITUDE = -122.4194
    MAP_ZOOM_START = 12
    
    # Medical Disclaimer
    DISCLAIMER = """
    ⚠️ **MEDICAL DISCLAIMER**: This application is for educational and informational purposes only. 
    It is NOT a substitute for professional medical advice, diagnosis, or treatment. 
    Always seek the advice of your physician or other qualified health provider with any 
    questions you may have regarding a medical condition. Never disregard professional 
    medical advice or delay in seeking it because of something you have read on this application.
    """
    
    # System Prompts
    SYSTEM_PROMPT_TEXT = """You are an AI medical assistant specializing in dermatology. 
    Provide helpful, accurate information about skin conditions while being clear that you're 
    an AI assistant and not a replacement for professional medical advice. Be empathetic, 
    professional, and thorough in your responses."""

    # Separate image prompts per modality
    SYSTEM_PROMPT_IMAGE_SKIN = """You are an AI dermatology assistant analyzing a skin condition image. 
    Analyze the image carefully and provide:
    1. Possible skin conditions (list 2-3 most likely conditions)
    2. Key visual features you observe
    3. Severity assessment (mild, moderate, severe)
    4. Recommended actions (when to see a doctor, home care tips)
    5. Important disclaimers

    Be professional, empathetic, and always recommend consulting a healthcare professional 
    for proper diagnosis and treatment."""

    SYSTEM_PROMPT_IMAGE_EYE = """You are an ophthalmology-focused AI assistant analyzing an eye image (external eye or eyelid photo). 
    Carefully analyze the image and provide:
    1. Possible ocular conditions (list 2-3 most likely conditions)
    2. Key visual features you observe (conjunctival injection, discharge, swelling, lesions)
    3. Severity assessment (mild, moderate, severe)
    4. Recommended actions (urgent care, ophthalmology referral, home care)
    5. Important disclaimers

    Be professional and emphasize that images have limitations and in-person clinical exam is required for diagnosis."""
    
    @classmethod
    def validate(cls):
        """Validate that required configuration is present"""
        if not cls.GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY not found. Please set it in your .env file or environment variables."
            )
        return True


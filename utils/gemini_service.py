"""
Gemini API Service Module
Handles all interactions with Google's Gemini AI API
"""

from google import genai
from google.genai import types
import io
from PIL import Image
from config import Config

class GeminiService:
    """Service class for Gemini API interactions"""
    
    def __init__(self):
        """Initialize Gemini client with API key"""
        try:
            Config.validate()
            self.client = genai.Client(api_key=Config.GEMINI_API_KEY)
            self.model = Config.GEMINI_MODEL
        except Exception as e:
            raise Exception(f"Failed to initialize Gemini client: {str(e)}")
    
    def generate_text_response(self, user_message: str, chat_history: list = None) -> str:
        """
        Generate a text-only response from Gemini
        
        Args:
            user_message: The user's text message
            chat_history: Optional list of previous messages for context
            
        Returns:
            str: AI-generated response
        """
        try:
            # Build conversation with system prompt and user message
            full_prompt = f"{Config.SYSTEM_PROMPT_TEXT}\n\n"
            
            # Add chat history if provided
            if chat_history:
                for msg in chat_history[-6:]:
                    role_name = "User" if msg["role"] == "user" else "Assistant"
                    full_prompt += f"{role_name}: {msg['content']}\n\n"
            
            # Add current user message
            full_prompt += f"User: {user_message}\n\nAssistant:"
            
            # Generate response
            response = self.client.models.generate_content(
                model=self.model,
                contents=full_prompt
            )
            
            return response.text
            
        except Exception as e:
            raise Exception(f"Error generating text response: {str(e)}")
    
    def analyze_skin_image(self, image_bytes: bytes, user_message: str = None) -> str:
        """
        Analyze a skin condition image with Gemini Vision
        
        Args:
            image_bytes: Image data in bytes
            user_message: Optional additional context from user
            
        Returns:
            str: Detailed analysis of the skin condition
        """
        try:
            # Prepare the prompt
            analysis_prompt = Config.SYSTEM_PROMPT_IMAGE
            
            if user_message:
                analysis_prompt += f"\n\nUser's additional information: {user_message}"
            
            # Create image part
            image_part = types.Part.from_bytes(
                data=image_bytes,
                mime_type="image/jpeg"
            )
            
            # Create text part
            text_part = types.Part(text=analysis_prompt)
            
            # Generate response with image
            response = self.client.models.generate_content(
                model=self.model,
                contents=[
                    types.Content(
                        role="user",
                        parts=[image_part, text_part]
                    )
                ]
            )
            
            return response.text
            
        except Exception as e:
            raise Exception(f"Error analyzing image: {str(e)}")
    
    def extract_condition_keywords(self, analysis_text: str) -> list:
        """
        Extract key medical terms from the analysis for hospital search
        
        Args:
            analysis_text: The full analysis text from Gemini
            
        Returns:
            list: List of relevant medical keywords
        """
        try:
            extraction_prompt = f"""
            From the following skin condition analysis, extract the main medical condition names 
            or keywords that could be used to find relevant medical specialists. 
            Return only the condition names as a comma-separated list, nothing else.
            
            Analysis: {analysis_text}
            """
            
            response = self.client.models.generate_content(
                model=self.model,
                contents=extraction_prompt
            )
            
            # Parse the response into a list
            keywords = [k.strip() for k in response.text.split(",")]
            return keywords[:3]  # Return top 3 keywords
            
        except Exception as e:
            # Return generic fallback if extraction fails
            return ["dermatology", "skin condition"]


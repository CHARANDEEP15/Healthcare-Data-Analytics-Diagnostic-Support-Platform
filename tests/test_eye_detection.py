import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from PIL import Image, ImageDraw
from utils.gemini_service import GeminiService
import io

def create_cataract_eye_image():
    # Create a 300x300 image
    img = Image.new('RGB', (300, 300), color=(255, 220, 200)) # Skin tone background
    draw = ImageDraw.Draw(img)
    
    # Draw Sclera (White-ish)
    draw.ellipse([50, 100, 250, 200], fill=(240, 240, 255))
    
    # Draw Iris (Blue)
    draw.ellipse([100, 100, 200, 200], fill=(100, 150, 200))
    
    # Draw Pupil (Grey/Cloudy for Cataract) - This is what likely fails the current check
    # Current check expects < 40 intensity. Grey is ~128.
    draw.ellipse([130, 130, 170, 170], fill=(150, 150, 150)) 
    
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='JPEG')
    return img_byte_arr.getvalue()

def test_detection():
    service = GeminiService()
    img_bytes = create_cataract_eye_image()
    
    # Test the private method directly
    result = service._detect_eye_from_image_analysis(img_bytes)
    print(f"Detection Result: {result}")

if __name__ == "__main__":
    test_detection()

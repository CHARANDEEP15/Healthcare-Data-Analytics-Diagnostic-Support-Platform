"""
Image Processing Module
Handles image validation, preprocessing, and conversion
"""

from PIL import Image
import io
from config import Config

class ImageProcessor:
    """Class for processing and validating uploaded images"""
    
    @staticmethod
    def validate_image(uploaded_file) -> tuple:
        """
        Validate uploaded image file
        
        Args:
            uploaded_file: Streamlit uploaded file object
            
        Returns:
            tuple: (is_valid: bool, error_message: str or None)
        """
        if uploaded_file is None:
            return False, "No file uploaded"
        
        # Check file size
        file_size = uploaded_file.size
        if file_size > Config.MAX_IMAGE_SIZE:
            return False, f"File size exceeds {Config.MAX_IMAGE_SIZE / (1024*1024):.0f}MB limit"
        
        # Check file extension
        file_extension = uploaded_file.name.split(".")[-1].lower()
        if file_extension not in Config.ALLOWED_IMAGE_TYPES:
            return False, f"Invalid file type. Allowed types: {', '.join(Config.ALLOWED_IMAGE_TYPES)}"
        
        return True, None
    
    @staticmethod
    def process_image(uploaded_file) -> tuple:
        """
        Process and convert uploaded image to bytes
        
        Args:
            uploaded_file: Streamlit uploaded file object
            
        Returns:
            tuple: (image_bytes: bytes, pil_image: PIL.Image)
        """
        try:
            # Read image bytes
            image_bytes = uploaded_file.read()
            
            # Open with PIL for additional processing
            pil_image = Image.open(io.BytesIO(image_bytes))
            
            # Convert to RGB if necessary (handle RGBA, grayscale, etc.)
            if pil_image.mode != "RGB":
                pil_image = pil_image.convert("RGB")
            
            # Optimize image if too large (resize while maintaining aspect ratio)
            max_dimension = 1024
            if max(pil_image.size) > max_dimension:
                pil_image.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
            
            # Convert back to bytes
            output = io.BytesIO()
            pil_image.save(output, format="JPEG", quality=85)
            processed_bytes = output.getvalue()
            
            return processed_bytes, pil_image
            
        except Exception as e:
            raise Exception(f"Error processing image: {str(e)}")
    
    @staticmethod
    def get_image_info(pil_image: Image.Image) -> dict:
        """
        Extract information about the image
        
        Args:
            pil_image: PIL Image object
            
        Returns:
            dict: Image information
        """
        return {
            "width": pil_image.width,
            "height": pil_image.height,
            "format": pil_image.format,
            "mode": pil_image.mode,
            "size_kb": len(pil_image.tobytes()) / 1024
        }


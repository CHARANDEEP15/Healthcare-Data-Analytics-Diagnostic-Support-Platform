"""
AI Skin Disease Detector - Main Streamlit Application
Multi-modal dermatology assistant with hospital recommendations
"""

import streamlit as st
from streamlit_folium import folium_static
import sys
from pathlib import Path

# Add utils to path
sys.path.append(str(Path(__file__).parent))

from config import Config
from utils.gemini_service import GeminiService
from utils.image_processor import ImageProcessor
from utils.hospital_finder import HospitalFinder

# Page configuration
st.set_page_config(
    page_title=Config.APP_TITLE,
    page_icon=Config.APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for medical theme
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #2c3e50;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #7f8c8d;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stAlert {
        border-radius: 10px;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 10px;
        margin-bottom: 1rem;
    }
    .user-message {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .assistant-message {
        background-color: #f1f8e9;
        border-left: 4px solid #4caf50;
    }
    .hospital-card {
        border: 1px solid #ddd;
        border-radius: 8px;
        padding: 1rem;
        margin-bottom: 1rem;
        background-color: #f9f9f9;
    }
    .high-relevance {
        border-left: 4px solid #4caf50;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize Streamlit session state variables"""
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    if 'gemini_service' not in st.session_state:
        try:
            st.session_state.gemini_service = GeminiService()
        except Exception as e:
            st.error(f"Failed to initialize Gemini service: {str(e)}")
            st.stop()
    if 'hospital_finder' not in st.session_state:
        st.session_state.hospital_finder = HospitalFinder()
    if 'current_analysis' not in st.session_state:
        st.session_state.current_analysis = None
    if 'last_uploaded_image' not in st.session_state:
        st.session_state.last_uploaded_image = None


def display_chat_history():
    """Display the chat history"""
    for i, message in enumerate(st.session_state.chat_history):
        if message['role'] == 'user':
            with st.container():
                st.markdown(f"""
                <div class="chat-message user-message">
                    <strong>👤 You:</strong><br/>
                    {message['content']}
                </div>
                """, unsafe_allow_html=True)
        else:
            with st.container():
                st.markdown(f"""
                <div class="chat-message assistant-message">
                    <strong>🤖 AI Assistant:</strong><br/>
                    {message['content'].replace('\n', '<br/>')}
                </div>
                """, unsafe_allow_html=True)


def handle_text_chat(user_input: str):
    """Handle text-only chat interaction"""
    if user_input and user_input.strip():
        # Add user message to history
        st.session_state.chat_history.append({
            'role': 'user',
            'content': user_input
        })
        
        with st.spinner("🤔 Thinking..."):
            try:
                # Generate response
                response = st.session_state.gemini_service.generate_text_response(
                    user_input,
                    chat_history=st.session_state.chat_history[:-1]  # Exclude current message
                )
                
                # Add assistant response to history
                st.session_state.chat_history.append({
                    'role': 'model',
                    'content': response
                })
                
            except Exception as e:
                st.error(f"Error generating response: {str(e)}")


def handle_image_analysis(uploaded_file, additional_context: str = None):
    """Handle image upload and analysis"""
    try:
        # Validate image
        is_valid, error_msg = ImageProcessor.validate_image(uploaded_file)
        if not is_valid:
            st.error(error_msg)
            return
        
        # Process image
        with st.spinner("📸 Processing image..."):
            image_bytes, pil_image = ImageProcessor.process_image(uploaded_file)
            
            # Display image
            st.image(pil_image, caption="Uploaded Image", use_container_width=True)
            
            # Get image info
            img_info = ImageProcessor.get_image_info(pil_image)
            st.caption(f"Image: {img_info['width']}x{img_info['height']} pixels")
        
        # Analyze with Gemini
        with st.spinner("🔬 Analyzing skin condition..."):
            try:
                analysis = st.session_state.gemini_service.analyze_skin_image(
                    image_bytes,
                    additional_context
                )
                
                st.session_state.current_analysis = analysis
                
                # Display analysis
                st.markdown("### 📋 Analysis Results")
                st.markdown(f"""
                <div class="chat-message assistant-message">
                    {analysis.replace('\n', '<br/>')}
                </div>
                """, unsafe_allow_html=True)
                
                # Add to chat history
                user_msg = f"[Image Analysis Request] {additional_context if additional_context else 'Please analyze this skin condition.'}"
                st.session_state.chat_history.append({
                    'role': 'user',
                    'content': user_msg
                })
                st.session_state.chat_history.append({
                    'role': 'model',
                    'content': analysis
                })
                
                return analysis
                
            except Exception as e:
                st.error(f"Error analyzing image: {str(e)}")
                return None
                
    except Exception as e:
        st.error(f"Error processing image: {str(e)}")
        return None


def display_hospital_recommendations(analysis_text: str, user_lat: float, user_lon: float):
    """Display hospital recommendations based on analysis"""
    st.markdown("### 🏥 Recommended Dermatology Clinics")
    
    with st.spinner("🔍 Finding nearby specialists..."):
        try:
            # Extract keywords from analysis
            keywords = st.session_state.gemini_service.extract_condition_keywords(analysis_text)
            
            # Find nearby hospitals
            hospitals = st.session_state.hospital_finder.find_nearby_hospitals(
                latitude=user_lat,
                longitude=user_lon,
                max_distance=20.0,
                specialty_keywords=keywords
            )
            
            if not hospitals:
                st.warning("No dermatology clinics found nearby. Try adjusting your location.")
                return
            
            # Display summary
            summary = st.session_state.hospital_finder.get_hospital_summary(hospitals)
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Clinics Found", summary['total'])
            with col2:
                st.metric("Highly Relevant", summary['high_relevance'])
            with col3:
                st.metric("Avg Distance", f"{summary['avg_distance']} km")
            with col4:
                st.metric("Avg Rating", f"⭐ {summary['avg_rating']}")
            
            # Display map
            st.markdown("#### 🗺️ Interactive Map")
            hospital_map = st.session_state.hospital_finder.create_hospital_map(
                hospitals,
                center_lat=user_lat,
                center_lon=user_lon
            )
            folium_static(hospital_map, width=1200, height=500)
            
            # Display hospital list
            st.markdown("#### 📍 Clinic Details")
            for i, hospital in enumerate(hospitals[:5], 1):  # Show top 5
                relevance_class = "high-relevance" if hospital.get('relevance') == 'high' else ""
                st.markdown(f"""
                <div class="hospital-card {relevance_class}">
                    <h4>{i}. {hospital['name']} 
                        {' ⭐ HIGHLY RELEVANT' if hospital.get('relevance') == 'high' else ''}
                    </h4>
                    <p><strong>🏥 Specialty:</strong> {hospital['specialty']}</p>
                    <p><strong>📍 Address:</strong> {hospital['address']}</p>
                    <p><strong>📞 Phone:</strong> {hospital['phone']}</p>
                    <p><strong>📏 Distance:</strong> {hospital['distance_km']} km away</p>
                    <p><strong>⭐ Rating:</strong> {hospital['rating']}/5.0</p>
                    <p><a href="{hospital['website']}" target="_blank">🌐 Visit Website</a></p>
                </div>
                """, unsafe_allow_html=True)
            
        except Exception as e:
            st.error(f"Error finding hospitals: {str(e)}")


def main():
    """Main application function"""
    # Initialize session state
    initialize_session_state()
    
    # Header
    st.markdown(f'<h1 class="main-header">{Config.APP_TITLE}</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">AI-Powered Dermatology Assistant with Hospital Recommendations</p>', 
                unsafe_allow_html=True)
    
    # Disclaimer
    with st.expander("⚠️ Important Medical Disclaimer - Please Read"):
        st.warning(Config.DISCLAIMER)
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")
        
        # Mode selection
        st.subheader("💬 Interaction Mode")
        mode = st.radio(
            "Choose mode:",
            ["Text Chat", "Image Analysis"],
            help="Select whether to chat or analyze an image"
        )
        
        # Location settings
        st.subheader("📍 Your Location")
        st.caption("Used for finding nearby hospitals")
        user_lat = st.number_input(
            "Latitude",
            value=Config.DEFAULT_LATITUDE,
            format="%.6f",
            help="Your current latitude"
        )
        user_lon = st.number_input(
            "Longitude",
            value=Config.DEFAULT_LONGITUDE,
            format="%.6f",
            help="Your current longitude"
        )
        st.caption("💡 Tip: Use your browser's location or a map to find coordinates")
        
        # Session management
        st.subheader("🔄 Session")
        if st.button("Clear Chat History"):
            st.session_state.chat_history = []
            st.session_state.current_analysis = None
            st.rerun()
        
        # Info
        st.divider()
        st.caption("Powered by Google Gemini AI")
        st.caption(f"Model: {Config.GEMINI_MODEL}")
    
    # Main content area
    if mode == "Text Chat":
        st.header("💬 Chat with AI Dermatology Assistant")
        
        # Display chat history
        if st.session_state.chat_history:
            display_chat_history()
        else:
            st.info("👋 Hello! I'm your AI dermatology assistant. Ask me anything about skin conditions, symptoms, or general skin care advice.")
        
        # Chat input
        with st.form(key="chat_form", clear_on_submit=True):
            user_input = st.text_area(
                "Your message:",
                placeholder="E.g., What are the common symptoms of eczema?",
                height=100
            )
            submit_button = st.form_submit_button("Send 📤")
            
            if submit_button:
                handle_text_chat(user_input)
                st.rerun()
    
    else:  # Image Analysis mode
        st.header("🔬 Skin Condition Image Analysis")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Image upload
            uploaded_file = st.file_uploader(
                "Upload skin condition image",
                type=Config.ALLOWED_IMAGE_TYPES,
                help="Upload a clear photo of the affected skin area"
            )
            
            # Additional context
            additional_context = st.text_area(
                "Additional information (optional):",
                placeholder="E.g., Duration of symptoms, pain level, any recent changes...",
                height=100
            )
            
            analyze_button = st.button("🔬 Analyze Image", type="primary")
            
            if analyze_button and uploaded_file:
                analysis = handle_image_analysis(uploaded_file, additional_context)
                
                if analysis:
                    st.session_state.current_analysis = analysis
        
        with col2:
            st.info("""
            **Tips for best results:**
            - Use good lighting
            - Take a clear, focused photo
            - Show the affected area clearly
            - Include size reference if possible
            - Avoid filters or heavy editing
            """)
        
        # Show hospital recommendations if analysis exists
        if st.session_state.current_analysis:
            st.divider()
            if st.button("🏥 Find Nearby Specialists"):
                display_hospital_recommendations(
                    st.session_state.current_analysis,
                    user_lat,
                    user_lon
                )


if __name__ == "__main__":
    try:
        Config.validate()
        main()
    except ValueError as e:
        st.error(str(e))
        st.info("Please set your GEMINI_API_KEY in the .env file or as an environment variable.")
        st.stop()
    except Exception as e:
        st.error(f"Application error: {str(e)}")
        st.stop()


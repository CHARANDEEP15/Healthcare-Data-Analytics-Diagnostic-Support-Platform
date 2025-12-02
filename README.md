# ?? AI Skin Disease Detector

A comprehensive **Streamlit-based web application** powered by **Google Gemini AI** for skin disease detection and dermatology consultation. This application provides multi-modal interactions, supporting both text-based conversations and image analysis with intelligent hospital recommendations.

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.29.0-red)
![Gemini AI](https://img.shields.io/badge/Gemini-AI-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## ? Features

### ?? AI-Powered Analysis
- **Multi-modal Interaction**: Support for both text-only conversations and image + text analysis
- **Skin Disease Detection**: Advanced image analysis using Google Gemini Vision to identify potential skin conditions
- **Intelligent Responses**: Context-aware AI assistant specialized in dermatology

### ?? Hospital Recommendations
- **Location-Based Search**: Find nearby dermatology clinics and specialists
- **Smart Filtering**: Hospitals ranked by relevance to detected conditions
- **Detailed Information**: Contact details, specialties, ratings, and directions

### ??? Interactive Map Integration
- **Visual Hospital Display**: Interactive Folium maps showing clinic locations
- **Distance Calculation**: Real-time distance computation from your location
- **Custom Markers**: Color-coded markers for high-relevance specialists

### ?? User Experience
- **Session Management**: Secure and private patient chat sessions
- **Chat History**: Complete conversation tracking
- **Responsive UI**: Clean, medical-themed interface optimized for all devices
- **Real-time Updates**: Live loading states for API calls

### ?? Security & Privacy
- **Secure API Key Management**: Environment variable-based configuration
- **Medical Disclaimer**: Clear warnings about AI limitations
- **Input Validation**: Comprehensive error handling and validation

---

## ?? Project Structure


skin-disease-detector/
¦
+-- app.py                          # Main Streamlit application
+-- config.py                       # Configuration and settings
+-- requirements.txt                # Python dependencies
+-- .env                            # Environment variables (API keys)
+-- .env.example                    # Template for environment variables
+-- README.md                       # This file
¦
+-- utils/                          # Utility modules
¦   +-- gemini_service.py          # Gemini API integration
¦   +-- image_processor.py         # Image processing and validation
¦   +-- hospital_finder.py         # Hospital search and map generation
¦
+-- data/                           # Data files
¦   +-- hospitals.json             # Hospital database
¦
+-- assets/                         # Static assets (optional)


---

## ?? Quick Start

### Prerequisites

- **Python 3.8 or higher**
- **Google Gemini API Key** (Get it from [Google AI Studio](https://aistudio.google.com/app/apikey))
- **pip** (Python package installer)

### Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd /Users/pavan/skin-disease-detector
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure API Key:**
   
   The `.env` file is already created with your API key. If you need to update it:
   ```bash
   # Edit .env file
   GEMINI_API_KEY=your_api_key_here
   ```

5. **Run the application:**
   ```bash
   streamlit run app.py
   ```

6. **Open your browser:**
   
   The application will automatically open at `http://localhost:8501`
### Windows PowerShell Quick Start

If you're on Windows and prefer a one-step runner, use the included `run.ps1` helper. It will load `.env` if present, enable stub mode when no `GEMINI_API_KEY` is configured, and start Streamlit.

```powershell
# From the project root
.\run.ps1


To run with a real Gemini API key in this session:

```powershell
#$env:GEMINI_API_KEY = "your_real_key_here"
#.\run.ps1


---

## ?? Usage Guide

### Text Chat Mode

1. Select **"Text Chat"** mode in the sidebar
2. Enter your dermatology-related questions
3. Get instant AI-powered responses
4. View complete chat history

**Example Questions:**
- "What are the symptoms of psoriasis?"
- "How can I treat mild eczema at home?"
- "What's the difference between a mole and melanoma?"

### Image Analysis Mode

1. Select **"Image Analysis"** mode in the sidebar
2. Upload a clear image of the skin condition (JPG, JPEG, or PNG)
3. Optionally provide additional context (symptoms, duration, etc.)
4. Click **"Analyze Image"** to get detailed analysis
5. Click **"Find Nearby Specialists"** for hospital recommendations

**Tips for Best Results:**
- Use good, natural lighting
- Take a clear, focused photo
- Show the affected area clearly
- Include a size reference if possible
- Avoid filters or heavy editing

### Finding Nearby Hospitals

1. **Set Your Location:**
   - Enter your latitude and longitude in the sidebar
   - Use Google Maps or your browser's location feature
   - Default location is San Francisco, CA

2. **View Recommendations:**
   - Interactive map with all nearby clinics
   - Distance and rating information
   - Direct links to clinic websites
   - Contact information and specialties

---

## ?? Configuration

### Environment Variables

Edit the `.env` file to configure:

```bash
# Gemini API Key (Required)
GEMINI_API_KEY=your_api_key_here


### Application Settings

Edit `config.py` to customize:

- **Model Selection**: Change Gemini model version
- **Image Limits**: Adjust max file size and allowed types
- **Map Settings**: Modify default location and zoom levels
- **System Prompts**: Customize AI behavior and responses

---

## ?? Hospital Database

The application includes a sample hospital database (`data/hospitals.json`) with dermatology clinics in San Francisco. 

### Adding More Hospitals

Edit `data/hospitals.json` to add your local clinics:

```json
{
  "id": 9,
  "name": "Your Dermatology Clinic",
  "specialty": "General Dermatology",
  "address": "123 Main St, City, State ZIP",
  "phone": "(555) 123-4567",
  "latitude": 37.7749,
  "longitude": -122.4194,
  "rating": 4.8,
  "website": "https://example.com"
}


---

## ??? Technical Details

### Technologies Used

- **Frontend**: Streamlit (Python web framework)
- **AI Model**: Google Gemini 2.0 Flash (via google-genai SDK)
- **Image Processing**: Pillow (PIL)
- **Maps**: Folium with OpenStreetMap
- **Environment**: python-dotenv

### API Integration

The application uses the **Google Gemini API** with the new SDK format:

```python
from google import genai

client = genai.Client(api_key="YOUR_API_KEY")
response = client.models.generate_content(
    model="gemini-2.0-flash-exp",
    contents="Your prompt here"
)


### Image Analysis

Images are:
1. Validated for size and format
2. Converted to RGB mode
3. Optimized to max 1024px dimension
4. Sent to Gemini Vision for analysis

---

## ?? Important Disclaimers

### Medical Disclaimer

**This application is for educational and informational purposes only.**

- ? NOT a substitute for professional medical advice
- ? NOT a diagnostic tool for medical conditions
- ? NOT a replacement for healthcare providers
- ? Always consult a qualified healthcare professional for medical concerns
- ? Seek immediate medical attention for serious conditions

### AI Limitations

- AI may provide inaccurate or incomplete information
- Results should be verified by medical professionals
- Not suitable for emergency medical situations
- May not detect all skin conditions accurately

---

## ?? Troubleshooting

### Common Issues

**1. API Key Error**

Error: GEMINI_API_KEY not found

**Solution**: Ensure your `.env` file exists with the correct API key.

**2. Import Errors**

ModuleNotFoundError: No module named 'streamlit'

**Solution**: Install dependencies: `pip install -r requirements.txt`

**3. Image Upload Fails**

Error processing image

**Solution**: Ensure image is JPG/PNG, under 10MB, and not corrupted.

**4. No Hospitals Found**

No dermatology clinics found nearby

**Solution**: Check your latitude/longitude or increase search radius in code.

### Getting Help

- Check the console output for detailed error messages
- Verify all dependencies are installed correctly
- Ensure Python version is 3.8 or higher
- Check internet connection for API calls

---

## ?? Security Best Practices

1. **Never commit `.env` file** to version control
2. **Rotate API keys** regularly
3. **Use environment variables** for sensitive data
4. **Implement rate limiting** for production deployments
5. **Add authentication** for multi-user environments

---

## ?? Deployment

### Deploy to Streamlit Cloud

1. Push your code to GitHub (exclude `.env`)
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repository
4. Add `GEMINI_API_KEY` in Secrets management
5. Deploy!

### Deploy Locally

```bash
# Run on custom port
streamlit run app.py --server.port 8080

# Run with specific host
streamlit run app.py --server.address 0.0.0.0


---

## ?? Future Enhancements

- [ ] User authentication and profiles
- [ ] Multi-language support
- [ ] Integration with real hospital APIs
- [ ] Appointment booking system
- [ ] Medical history tracking
- [ ] Export consultation reports
- [ ] Mobile app version
- [ ] Voice input support

---

## ?? Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

---

## ?? License

This project is licensed under the MIT License. See LICENSE file for details.

---

## ????? Developer

Created with ?? using Google Gemini AI and Streamlit

---

## ?? Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check the troubleshooting section
- Review Streamlit and Gemini AI documentation

---

## ?? Acknowledgments

- **Google Gemini AI** for powerful AI capabilities
- **Streamlit** for the amazing web framework
- **Folium** for interactive maps
- **OpenStreetMap** for map tiles

---

**?? Remember: This is an educational tool. Always consult healthcare professionals for medical advice!**



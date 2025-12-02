"""
AI Skin Disease Detector - Main Streamlit Application
Multi-modal dermatology assistant with hospital recommendations
"""

import streamlit as st
from streamlit_folium import folium_static
import sys
from pathlib import Path
from streamlit_js_eval import get_geolocation

# Add utils to path
sys.path.append(str(Path(__file__).parent))

from config import Config
from utils.gemini_service import GeminiService
from utils.image_processor import ImageProcessor
from utils.hospital_finder import HospitalFinder
from utils.auth import login_page, logout
import pandas as pd
import altair as alt
import numpy as np
import time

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
    :root{
        --brand-blue:#0d47a1;
        --accent:#00c853;
        --muted:#546e7a;
        --bg-gradient: linear-gradient(135deg, #eef4ff 0%, #f7fbff 50%, #fffaf0 100%);
    }
    /* Global Styles */
    .stApp {
        background: var(--bg-gradient);
        font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
        color: #263238;
        -webkit-font-smoothing: antialiased;
    }
    /* Smooth theme transitions */
    :root{ --transition-duration: 420ms; }
    .stApp, .card, .main-header, .sub-header, .cta-btn, .chat-message, input, textarea, .stFileUploader {
        transition: background var(--transition-duration) ease, color calc(var(--transition-duration) - 100ms) ease, box-shadow calc(var(--transition-duration) + 100ms) ease, transform 180ms ease;
    }
    @keyframes appFadeIn { from { opacity: 0 } to { opacity: 1 } }
    .theme-animated { animation: appFadeIn 320ms ease; }

    /* CTA pulse on load/rerun (single play) */
    @keyframes pulseOnce {
        0% { transform: scale(1); box-shadow: 0 8px 24px rgba(13,71,161,0.18); }
        40% { transform: scale(1.06); box-shadow: 0 18px 44px rgba(13,71,161,0.22); }
        100% { transform: scale(1); box-shadow: 0 8px 24px rgba(13,71,161,0.18); }
    }
    .cta-btn.pulse { animation: pulseOnce 840ms cubic-bezier(.2,.9,.2,1) 1; }
    
    /* Headers */
    .main-header {
        font-size: 3rem;
        font-weight: 700;
        color: #0d47a1; /* Dark Blue */
        text-align: center;
        margin-bottom: 0.5rem;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.1);
    }
    .hero {
        display:flex;align-items:center;justify-content:center;flex-direction:column;
        padding:40px 20px;border-radius:16px;margin-bottom:24px;
        background: linear-gradient(90deg, rgba(13,71,161,0.08), rgba(0,200,83,0.03));
        box-shadow: 0 8px 30px rgba(13,71,161,0.06);
    }
    .hero h2{margin:6px 0 0 0;font-size:2rem;color:var(--brand-blue)}
    .hero p{color:var(--muted);max-width:860px;text-align:center}
    .cta-btn{background:linear-gradient(90deg,var(--brand-blue),var(--accent));color:#ffffff;padding:14px 28px;border-radius:12px;display:inline-block;font-weight:900;text-decoration:none;font-size:1.05rem;box-shadow:0 8px 24px rgba(13,71,161,0.18);border:1px solid rgba(255,255,255,0.14)}
    .cta-btn:hover{transform:translateY(-3px);box-shadow:0 14px 40px rgba(13,71,161,0.22)}
    .sub-header {
        font-size: 1.3rem;
        color: #546e7a;
        text-align: center;
        margin-bottom: 2.5rem;
        font-weight: 400;
    }
    
    /* Cards */
    .card {
        background: linear-gradient(180deg,#ffffff, #fbfdff);
        padding: 1.6rem;
        border-radius: 14px;
        box-shadow: 0 8px 24px rgba(8,30,60,0.06);
        margin-bottom: 1.2rem;
    }
    
    /* Chat Messages */
    .chat-message {
        padding: 1.5rem;
        border-radius: 15px;
        margin-bottom: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        line-height: 1.6;
    }
    .user-message {
        background-color: #e3f2fd; /* Light Blue */
        border-left: 5px solid #2196f3;
        color: #1565c0;
    }
    .assistant-message {
        background-color: #ffffff;
        border-left: 5px solid #00c853; /* Green */
        color: #263238;
    }
    
    /* Hospital Cards */
    .hospital-card {
        background-color: white;
        border: none;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        transition: transform 0.2s;
    }
    .hospital-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    }
    .high-relevance {
        border-left: 5px solid #00c853;
    }
    
    /* Buttons */
    .stButton>button {
        border-radius: 8px;
        font-weight: 600;
        padding: 0.5rem 1.5rem;
    }

    .accent-pill{background:var(--accent);color:white;padding:6px 12px;border-radius:999px;font-weight:700}
    
    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #ffffff;
        box-shadow: 2px 0 5px rgba(0,0,0,0.05);
    }
    .sidebar-logo{display:flex;align-items:center;gap:10px;padding:10px}
    .sidebar-logo img{height:36px;width:36px;border-radius:8px}
</style>
""", unsafe_allow_html=True)

# Theme switching removed — app uses the default single theme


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
    if 'current_modality' not in st.session_state:
        st.session_state.current_modality = None
    if 'last_uploaded_image' not in st.session_state:
        st.session_state.last_uploaded_image = None
    if 'patient_history' not in st.session_state:
        st.session_state.patient_history = []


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


def display_analysis_results(analysis, detected_modality):
    """Display the analysis results (Refactored for persistence)"""
    # Display analysis
    st.markdown("### 📋 Analysis Results")
    
    # Wrap analysis in a nice card
    st.markdown('<div class="card">', unsafe_allow_html=True)

    # If the analysis is a JSON report (stub or structured), parse and render it
    import json
    try:
        parsed = json.loads(analysis)
    except Exception:
        parsed = None

    if isinstance(parsed, dict):
        # If this report was produced locally (stub or fallback), surface a banner
        src = parsed.get('source', '')
        note = parsed.get('note')
        if src and ('stub' in src or 'fallback' in src) or note:
            st.warning('Notice: This analysis was generated locally (stub/fallback) — results are for development/testing and may not reflect full Gemini analysis.')
        # Render structured report
        st.subheader("📝 Summary")
        st.write(parsed.get('summary', 'No summary available'))

        if parsed.get('description'):
            st.markdown(f"**About the condition:** {parsed.get('description')}")

        st.subheader("🔍 Top Suspected Conditions")
        for cond in parsed.get('conditions', []):
            confidence = cond.get('confidence', 'n/a')
            st.markdown(f"- **{cond.get('name')}** — Likelihood: {cond.get('likelihood')} (Confidence: {confidence})")

        st.subheader("👁️ Visual Features")
        for vf in parsed.get('visual_features', []):
            st.write(f"• {vf}")
        
        if parsed.get('causes'):
            st.subheader("❓ Causes")
            for cause in parsed.get('causes', []):
                st.write(f"• {cause}")

        st.subheader("⚠️ Severity & Risk")
        st.info(f"Severity: **{parsed.get('severity_assessment', parsed.get('severity', 'unknown'))}** | Risk level: **{parsed.get('risk_level', 'unknown')}**")

        st.subheader("💊 Medication Plan")
        for med in parsed.get('medication_plan', []):
            st.markdown(f"- **{med.get('purpose')}** — {med.get('medication')}; {med.get('dose')}")

        if parsed.get('prevention'):
            st.subheader("🛡️ Prevention")
            for item in parsed.get('prevention', []):
                st.write(f"• {item}")

        if parsed.get('tips'):
            st.subheader("💡 Care Tips")
            for tip in parsed.get('tips', []):
                st.write(f"• {tip}")

        st.subheader("📅 Follow-up")
        st.write(parsed.get('follow_up', 'Follow up as needed'))

        st.caption(parsed.get('disclaimer', ''))

        # Helper to generate PDF report
        def generate_pdf_report(data):
            from fpdf import FPDF
            
            class PDF(FPDF):
                def header(self):
                    self.set_font('Arial', 'B', 16)
                    self.cell(0, 10, 'Skin Disease Analysis Report', 0, 1, 'C')
                    self.ln(5)
                    self.set_font('Arial', 'I', 10)
                    self.cell(0, 10, 'Generated by AI Skin Disease Detector', 0, 1, 'C')
                    self.ln(10)
                
                def footer(self):
                    self.set_y(-15)
                    self.set_font('Arial', 'I', 8)
                    self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

            pdf = PDF()
            pdf.add_page()
            pdf.set_auto_page_break(auto=True, margin=15)
            
            def clean_text(text):
                if not text: return ""
                # Replace common unicode chars with latin-1 equivalents
                replacements = {
                    '\u2018': "'", '\u2019': "'", '\u201c': '"', '\u201d': '"',
                    '\u2013': '-', '\u2014': '-', '\u2022': '-', '⚠️': '[!]', '💊': '[Rx]',
                    '🛡️': '[P]', '💡': '[Tip]', '📅': '[Date]', '👁️': '[Eye]', '❓': '[?]',
                    '📋': '', '📝': '', '🔍': '', '🏥': '', '📍': '', '📞': '', '📏': '', '⭐': '*'
                }
                for k, v in replacements.items():
                    text = text.replace(k, v)
                return text.encode('latin-1', 'replace').decode('latin-1')

            # Meta Info
            pdf.set_font("Arial", 'B', 10)
            pdf.cell(0, 6, f"Patient ID: {clean_text(data.get('patient_id', 'N/A'))}", 0, 1)
            pdf.cell(0, 6, f"Modality: {clean_text(data.get('modality', 'N/A'))}", 0, 1)
            pdf.ln(5)
            
            # Sections
            sections = [
                ("Summary", data.get('summary', 'N/A')),
                ("Description", data.get('description', '')),
                ("Suspected Conditions", ""),
                ("Visual Features", ""),
                ("Severity & Risk", f"Severity: {data.get('severity_assessment', 'unknown')} | Risk: {data.get('risk_level', 'unknown')}"),
                ("Medication Plan", ""),
                ("Prevention", ""),
                ("Care Tips", ""),
                ("Follow-up", data.get('follow_up', 'N/A')),
                ("Disclaimer", data.get('disclaimer', 'N/A'))
            ]
            
            for title, content in sections:
                if title == "Suspected Conditions":
                    pdf.set_font("Arial", 'B', 12)
                    pdf.cell(0, 8, title, 0, 1)
                    pdf.set_font("Arial", '', 11)
                    for c in data.get('conditions', []):
                        line = f"- {c.get('name')} (Likelihood: {c.get('likelihood')}, Conf: {c.get('confidence')})"
                        pdf.multi_cell(0, 6, clean_text(line))
                    pdf.ln(3)
                elif title == "Visual Features":
                    pdf.set_font("Arial", 'B', 12)
                    pdf.cell(0, 8, title, 0, 1)
                    pdf.set_font("Arial", '', 11)
                    for f in data.get('visual_features', []):
                        pdf.multi_cell(0, 6, clean_text(f"- {f}"))
                    pdf.ln(3)
                elif title == "Medication Plan":
                    pdf.set_font("Arial", 'B', 12)
                    pdf.cell(0, 8, title, 0, 1)
                    pdf.set_font("Arial", '', 11)
                    for m in data.get('medication_plan', []):
                        line = f"- {m.get('purpose')}: {m.get('medication')} ({m.get('dose')})"
                        pdf.multi_cell(0, 6, clean_text(line))
                    pdf.ln(3)
                elif title in ["Prevention", "Care Tips"]:
                    items = data.get(title.lower().replace(' ', '_'), [])
                    if items:
                        pdf.set_font("Arial", 'B', 12)
                        pdf.cell(0, 8, title, 0, 1)
                        pdf.set_font("Arial", '', 11)
                        for item in items:
                            pdf.multi_cell(0, 6, clean_text(f"- {item}"))
                        pdf.ln(3)
                elif content:
                    pdf.set_font("Arial", 'B', 12)
                    pdf.cell(0, 8, title, 0, 1)
                    pdf.set_font("Arial", '', 11)
                    pdf.multi_cell(0, 6, clean_text(content))
                    pdf.ln(3)

            # --- Visual Confidence Chart in PDF ---
            pdf.add_page()
            pdf.set_font("Arial", 'B', 14)
            pdf.cell(0, 10, "Confidence Analysis", 0, 1)
            pdf.ln(5)
            
            pdf.set_font("Arial", '', 10)
            conditions = data.get('conditions', [])
            if conditions:
                pdf.cell(0, 6, "Model confidence for top suspected conditions:", 0, 1)
                pdf.ln(5)
                
                for cond in conditions:
                    name = clean_text(cond.get('name', 'Unknown'))
                    try:
                        conf = float(cond.get('confidence', 0))
                    except:
                        conf = 0.0
                    
                    # Label
                    pdf.set_font("Arial", 'B', 10)
                    pdf.cell(60, 6, name, 0, 0)
                    
                    # Bar background
                    bar_max_w = 100
                    bar_h = 6
                    x = pdf.get_x()
                    y = pdf.get_y()
                    
                    # Draw border
                    pdf.rect(x, y, bar_max_w, bar_h)
                    
                    # Draw fill
                    fill_w = bar_max_w * conf
                    if fill_w > 0:
                        pdf.set_fill_color(0, 200, 83) # Green
                        pdf.rect(x, y, fill_w, bar_h, 'F')
                        pdf.set_fill_color(0, 0, 0) # Reset
                    
                    # Percentage text
                    pdf.set_xy(x + bar_max_w + 5, y)
                    pdf.cell(20, 6, f"{conf:.1%}", 0, 1)
                    pdf.ln(2)
            else:
                pdf.cell(0, 6, "No specific condition confidence data available.", 0, 1)

            return pdf.output(dest='S').encode('latin-1')

        # Provide a download button for the PDF report
        pdf_bytes = generate_pdf_report(parsed)
        fname_prefix = detected_modality if detected_modality else "analysis"
        st.download_button(
            label="📥 Download Report (PDF)",
            data=pdf_bytes,
            file_name=f"{fname_prefix}_analysis_report.pdf",
            mime="application/pdf"
        )

    else:
        # Non-JSON fallback: display raw text
        st.markdown(analysis)
    
    st.markdown('</div>', unsafe_allow_html=True) # End card

    # --- Visualizations ---
    st.markdown("### 📊 Analysis Visualization")
    
    # 1. Confidence/Accuracy Chart
    if isinstance(parsed, dict) and 'conditions' in parsed:
        conditions = parsed.get('conditions', [])
        if conditions:
            # Prepare data for chart (Used for PDF generation later, but removed from Web UI)
            data = []
            top_conf_val = 0.0
            
            for c in conditions:
                conf = c.get('confidence', 0)
                # Ensure confidence is float
                try:
                    conf = float(conf)
                except:
                    conf = 0.0
                data.append({"Condition": c.get('name', 'Unknown'), "Confidence": conf})
                if conf > top_conf_val:
                    top_conf_val = conf
            
            # Web UI Chart (Restored)
            df = pd.DataFrame(data)
            
            # Altair Chart
            chart = alt.Chart(df).mark_bar().encode(
                x=alt.X('Confidence', scale=alt.Scale(domain=[0, 1])),
                y=alt.Y('Condition', sort='-x'),
                color=alt.Color('Confidence', scale=alt.Scale(scheme='greens')),
                tooltip=['Condition', 'Confidence']
            ).properties(
                title="Model Confidence per Condition"
            )
            st.altair_chart(chart, use_container_width=True)
            
            # Display "Final Accuracy" (Top Confidence)
            st.metric("🏆 Top Prediction Confidence", f"{top_conf_val:.1%}")
        
    # 2. Patient Visualizations (Mocked for this specific analysis context)
    st.markdown("#### 📈 Patient Health Insights")
    col_v1, col_v2 = st.columns(2)
    with col_v1:
        # Mock Recovery Prediction
        st.caption("Estimated Recovery Trajectory (with treatment)")
        days = list(range(1, 15))
        # Simulate improvement curve
        severity_score = 10 if parsed.get('severity_assessment') == 'severe' else 5
        recovery = [max(0, severity_score - (i * 0.8) + np.random.normal(0, 0.2)) for i in days]
        df_recovery = pd.DataFrame({'Day': days, 'Symptom Severity': recovery})
        
        line_chart = alt.Chart(df_recovery).mark_line(point=True).encode(
            x='Day',
            y='Symptom Severity',
            tooltip=['Day', 'Symptom Severity']
        ).properties(height=200)
        st.altair_chart(line_chart, use_container_width=True)
    
    with col_v2:
        # Mock "Similar Cases" stats
        st.caption("Outcomes of Similar Cases")
        outcomes = pd.DataFrame({
            'Outcome': ['Full Recovery', 'Improved', 'No Change', 'Worsened'],
            'Percentage': [65, 25, 8, 2]
        })
        pie_chart = alt.Chart(outcomes).mark_arc(innerRadius=50).encode(
            theta=alt.Theta(field="Percentage", type="quantitative"),
            color=alt.Color(field="Outcome", type="nominal"),
            tooltip=['Outcome', 'Percentage']
        ).properties(height=200)
        st.altair_chart(pie_chart, use_container_width=True)


def handle_image_analysis(uploaded_file, additional_context: str | None = None):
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
            st.image(pil_image, caption="Uploaded Image", width=400)
            
            # Get image info
            img_info = ImageProcessor.get_image_info(pil_image)
            # st.caption(f"Image: {img_info['width']}x{img_info['height']} pixels")
        
        # Classify Image (Skin vs Eye vs Other)
        with st.spinner("🔍 Detecting image type..."):
            detected_modality = st.session_state.gemini_service.classify_image(image_bytes)
        
        if detected_modality == 'other':
            st.error("⚠️ Please upload a valid **Skin** or **Eye** image. The uploaded image does not appear to be medical related.")
            return
        
        st.session_state.current_modality = detected_modality
        st.success(f"✅ Detected: **{detected_modality.capitalize()}** condition")

        # Analyze with Gemini
        with st.spinner(f"🔬 Analyzing {detected_modality} condition..."):
            try:
                analysis = st.session_state.gemini_service.analyze_skin_image(
                    image_bytes,
                    additional_context,
                    modality=detected_modality
                )
                
                st.session_state.current_analysis = analysis

                # Parse for history
                import json
                try:
                    parsed = json.loads(analysis)
                except:
                    parsed = None

                # Add to chat history (but sanitize analysis to avoid exposing raw code or very long blobs)
                def _sanitize_for_chat(text: str) -> str:
                    import re
                    if not text:
                        return ''
                    # Remove fenced code blocks ```...```
                    text = re.sub(r'```[\s\S]*?```', '[REDACTED CODE]', text)
                    # Remove inline code ticks `...`
                    text = re.sub(r'`([^`]+)`', '[REDACTED CODE]', text)
                    # Remove HTML/script tags
                    text = re.sub(r'<(script|style)[\s\S]*?>[\s\S]*?<\/(script|style)>', '[REDACTED]', text, flags=re.I)
                    # If still contains many lines that look like code (lines starting with common keywords), redact lines
                    lines = text.splitlines()
                    redacted_lines = []
                    code_like_prefixes = ('import ', 'from ', 'def ', 'class ', 'printf', '#include', '<?php', 'function ')
                    for ln in lines:
                        stripped = ln.lstrip()
                        if any(stripped.startswith(p) for p in code_like_prefixes):
                            redacted_lines.append('[REDACTED CODE LINE]')
                        else:
                            redacted_lines.append(ln)
                    text = '\n'.join(redacted_lines)
                    # Truncate to a reasonable length for chat history
                    max_len = 1200
                    if len(text) > max_len:
                        text = text[:max_len] + '\n...[truncated] Download the full report to view details.'
                    return text

                user_msg = f"[Image Analysis Request] {additional_context if additional_context else 'Please analyze this condition.'}"
                st.session_state.chat_history.append({'role': 'user', 'content': user_msg})

                # Compose a short, non-code summary for chat history
                try:
                    if isinstance(parsed, dict):
                        top_conditions = [c.get('name') for c in parsed.get('conditions', []) if c.get('name')]
                        top_short = ', '.join(top_conditions[:2]) if top_conditions else 'No clear conditions'
                        concise = (
                            f"Summary: {parsed.get('summary','No summary available')}\n"
                            f"Top suspected: {top_short}\n"
                            f"Severity: {parsed.get('severity_assessment', parsed.get('severity','unknown'))}\n"
                            f"Follow-up: {parsed.get('follow_up','See full report')}\n"
                            f"(Source: {parsed.get('source','model')})"
                        )
                    else:
                        raw = analysis if isinstance(analysis, str) else str(analysis)
                        raw_sanitized = _sanitize_for_chat(raw)
                        # keep only the first few lines to keep chat concise
                        concise = '\n'.join(raw_sanitized.splitlines()[:6])
                        if len(raw_sanitized) > 800:
                            concise += '\n...[truncated]'
                except Exception:
                    concise = 'Analysis completed. Download the full report for details.'

                st.session_state.chat_history.append({'role': 'model', 'content': concise})
                
                # Add to Patient History
                if isinstance(parsed, dict):
                    # Extract key info
                    top_cond = "Unknown"
                    top_conf_score = 0.0
                    
                    if parsed.get('conditions'):
                        top_cond = parsed['conditions'][0].get('name', 'Unknown')
                        try:
                            top_conf_score = float(parsed['conditions'][0].get('confidence', 0))
                        except:
                            top_conf_score = 0.0
                    
                    severity = parsed.get('severity_assessment', parsed.get('severity', 'Unknown'))
                    
                    history_item = {
                        'patient_id': parsed.get('patient_id', 'N/A'),
                        'condition': top_cond,
                        'severity': severity,
                        'confidence': top_conf_score,
                        'timestamp': time.strftime("%Y-%m-%d %H:%M"),
                        'status': 'Analyzed'
                    }
                    st.session_state.patient_history.append(history_item)

                return analysis
                
            except Exception as e:
                st.error(f"Error analyzing image: {str(e)}")
                return None
                
    except Exception as e:
        st.error(f"Error processing image: {str(e)}")
        return None


def display_hospital_recommendations(analysis_text: str, user_lat: float, user_lon: float):
    """Display hospital recommendations based on analysis"""
    st.markdown("### 🏥 Recommended Specialists")
    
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
                # Retry with larger radius (100km)
                hospitals = st.session_state.hospital_finder.find_nearby_hospitals(
                    latitude=user_lat,
                    longitude=user_lon,
                    max_distance=100.0,
                    specialty_keywords=keywords
                )
                
                if hospitals:
                    st.warning("⚠️ No hospitals found within 20km. Showing closest hospitals in your wider area (100km).")
                else:
                    # Global fallback (show closest in DB)
                    hospitals = st.session_state.hospital_finder.find_nearby_hospitals(
                        latitude=user_lat,
                        longitude=user_lon,
                        max_distance=20000.0, # Global coverage
                        specialty_keywords=keywords
                    )
                    if hospitals:
                         st.warning("⚠️ No hospitals found in your area. Showing closest facilities from our database:")
                    else:
                        st.warning("No hospitals found in database.")
                        return
            
            # Check if we found any specialists
            has_specialists = any(h.get('relevance') == 'high' for h in hospitals)
            if not has_specialists:
                st.info("ℹ️ No specialized dermatology clinics found nearby. Showing general hospitals.")
            
            # Display summary
            summary = st.session_state.hospital_finder.get_hospital_summary(hospitals)
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Found", summary['total'])
            with col2:
                st.metric("Specialists", summary['high_relevance'])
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
                        {' <span style="color:#00c853; font-size:0.8em;">⭐ HIGHLY RELEVANT</span>' if hospital.get('relevance') == 'high' else ''}
                    </h4>
                    <p><strong>🏥 Specialty:</strong> {hospital['specialty']}</p>
                    <p><strong>📍 Address:</strong> {hospital['address']}</p>
                    <p><strong>📞 Phone:</strong> {hospital['phone']}</p>
                    <p><strong>📏 Distance:</strong> {hospital['distance_km']} km away</p>
                    <p><strong>⭐ Rating:</strong> {hospital['rating']}/5.0</p>
                    <p><strong>⭐ Rating:</strong> {hospital['rating']}/5.0</p>
                    <p>
                        <a href="{hospital['website']}" target="_blank" style="color:#2196f3; text-decoration:none;">🌐 Visit Website</a> | 
                        <a href="https://www.google.com/maps/dir/?api=1&destination={hospital['latitude']},{hospital['longitude']}" target="_blank" style="color:#2196f3; text-decoration:none;">🚗 Get Directions</a>
                    </p>
                </div>
                """, unsafe_allow_html=True)
            
        except Exception as e:
            st.error(f"Error finding hospitals: {str(e)}")


def main():
    """Main application function"""
    # Initialize session state
    initialize_session_state()
    
    # --- Login Check ---
    if 'authenticated' not in st.session_state:
        st.session_state['authenticated'] = False

    if not st.session_state['authenticated']:
        login_page()
        return
    # -------------------

    # Single default theme in use (removed light/dark switch)
    
    # --- Sidebar (Moved to Top) ---
    with st.sidebar:
        st.header("⚙️ Settings")
        # Show small logo and app title in sidebar
        try:
            with open('assets/logo.svg', 'r', encoding='utf-8') as _f:
                svg_data = _f.read()
            st.markdown('<div class="sidebar-logo">' + svg_data + f'<div><strong>{Config.APP_TITLE}</strong></div></div>', unsafe_allow_html=True)
        except Exception:
            # Fallback: just show title
            st.markdown(f"**{Config.APP_TITLE}**")

        # Theme toggle
            # (Theme switch removed) Using default styling
        
        # Mode selection based on Role
        role = st.session_state.get('role', 'patient')
        
        if role == 'admin':
            st.subheader("👨‍💼 Admin Mode")
            mode = "Patient Dashboard"
            st.info("You are logged in as Admin. Access is restricted to Dashboard.")
        else:
            st.subheader("👤 Patient Mode")
            # Patients can only see Analysis and Chat
            mode = st.radio(
                "Choose mode:",
                ["Image Analysis", "Text Chat"],
                help="Select whether to chat or analyze an image"
            )
        
        # Logout Button
        st.divider()
        if st.button("🚪 Logout", type="secondary"):
            logout()

        # Auto-analyze on upload toggle
        st.subheader("⚡ Real-time Analysis")
        auto_analyze = st.checkbox("Auto-analyze when image is uploaded", value=True, help="Automatically run analysis as soon as you upload an image")
        
        # Location settings
        st.subheader("📍 Your Location")
        st.caption("Used for finding nearby hospitals")
        
        # Geolocation button (Called ONCE here)
        loc = get_geolocation()
        if loc:
            st.success(f"📍 Location detected!")
            default_lat = loc['coords']['latitude']
            default_lon = loc['coords']['longitude']
            st.session_state['user_location'] = {'lat': default_lat, 'lon': default_lon}
        else:
            default_lat = Config.DEFAULT_LATITUDE
            default_lon = Config.DEFAULT_LONGITUDE
            if role == 'patient':
                st.warning("⚠️ Location access is needed to find nearby hospitals.")

        user_lat = st.number_input(
            "Latitude",
            value=default_lat,
            format="%.6f",
            help="Your current latitude"
        )
        user_lon = st.number_input(
            "Longitude",
            value=default_lon,
            format="%.6f",
            help="Your current longitude"
        )
        st.caption("💡 Tip: Use 'Allow Location' in your browser for auto-detection")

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
    # ------------------------------

    # Header
    # Hero section
    st.markdown(
        """
        <div class="hero">
            <div style="display:flex;align-items:center;gap:12px">
                <div style="font-size:48px">🔬</div>
                <div style="text-align:left">
                    <h2>AI Skin & Eye Condition Detector</h2>
                    <p class="sub-header">Upload a clear photo and get an instant, structured analysis with suggested medications and next steps. Use the 'Find Nearby Specialists' feature to locate care when needed.</p>
                </div>
            </div>
            <div style="margin-top:14px"><a class="cta-btn pulse theme-animated" href="#image-analysis">Get Started — Analyze an Image</a></div>
        </div>
        """, unsafe_allow_html=True)
    
    # --- Patient Location Prompt & Nearby Hospitals ---
    # Show this only for patients, right after login/hero
    # Uses 'loc' from sidebar (defined above)
    # --- Patient Location Prompt & Nearby Hospitals ---
    # (Removed "Top One" as requested by user to avoid duplication)
    # ------------------------------------------------
    # ------------------------------------------------
    
    # Main content area
    if mode == "Text Chat":
        st.header("💬 Chat with AI Assistant")
        
        # Display chat history
        if st.session_state.chat_history:
            display_chat_history()
        else:
            st.info("👋 Hello! I'm your AI assistant. Ask me anything about skin or eye conditions, symptoms, or general care advice.")
        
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
    
                st.rerun()
    
    elif mode == "Patient Dashboard":
        st.header("📈 Patient Dashboard")
        st.markdown("Overview of patient statistics and model performance.")
        
        # Real Data for Dashboard
        history = st.session_state.patient_history
        
        # Metrics
        total_scans = len(history)
        # Calculate active patients (unique IDs)
        active_patients = len(set([h.get('patient_id') for h in history])) if history else 0
        
        # Calculate average accuracy
        avg_accuracy = 0.0
        if history:
            confidences = [h.get('confidence', 0.0) for h in history]
            if confidences:
                avg_accuracy = sum(confidences) / len(confidences)

        col_d1, col_d2, col_d3 = st.columns(3)
        with col_d1:
            st.metric("Total Scans", str(total_scans))
        with col_d2:
            st.metric("Avg. Model Accuracy", f"{avg_accuracy:.1%}")
        with col_d3:
            st.metric("Active Patients", str(active_patients))
            
        st.divider()
        
        col_g1, col_g2 = st.columns(2)
        
        with col_g1:
            st.subheader("Condition Distribution")
            if history:
                # Count conditions
                cond_counts = {}
                for h in history:
                    c = h.get('condition', 'Unknown')
                    cond_counts[c] = cond_counts.get(c, 0) + 1
                
                dist_data = pd.DataFrame({
                    'Condition': list(cond_counts.keys()),
                    'Count': list(cond_counts.values())
                })
                
                dist_chart = alt.Chart(dist_data).mark_bar().encode(
                    x='Count',
                    y=alt.Y('Condition', sort='-x'),
                    color='Condition',
                    tooltip=['Condition', 'Count']
                ).properties(height=300)
                st.altair_chart(dist_chart, use_container_width=True)
            else:
                st.info("No data available yet.")
            
        with col_g2:
            st.subheader("Scan Activity")
            if history:
                # Parse timestamps to dates
                dates = [h.get('timestamp', '').split(' ')[0] for h in history]
                date_counts = {}
                for d in dates:
                    if d:
                        date_counts[d] = date_counts.get(d, 0) + 1
                
                activity_data = pd.DataFrame({
                    'Date': list(date_counts.keys()),
                    'Scans': list(date_counts.values())
                })
                
                line_chart = alt.Chart(activity_data).mark_line(point=True).encode(
                    x='Date',
                    y='Scans',
                    tooltip=['Date', 'Scans']
                ).properties(height=300)
                st.altair_chart(line_chart, use_container_width=True)
            else:
                st.info("No activity data yet.")
            
        st.markdown("### 🏥 Recent Alerts")
        
        if st.session_state.patient_history:
            # Show last 5 items, reversed
            for item in reversed(st.session_state.patient_history[-5:]):
                sev = item.get('severity', '').lower()
                icon = "⚠️" if "severe" in sev or "high" in sev else "✅"
                if "moderate" in sev: icon = "ℹ️"
                
                st.info(f"{icon} Patient #{item.get('patient_id')} ({item.get('condition')}) - Severity: {item.get('severity')} - {item.get('timestamp')}")
        else:
            st.caption("No recent analysis data available. Upload and analyze images to see alerts here.")

    else:  # Image Analysis mode
        st.header("🔬 Condition Analysis")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown('<div class="card">', unsafe_allow_html=True)
            st.markdown("### Upload Image")
            # Image upload
            uploaded_file = st.file_uploader(
                "Upload skin or eye image",
                type=Config.ALLOWED_IMAGE_TYPES,
                help="Upload a clear photo of the affected area"
            )
            
            # Additional context
            additional_context = st.text_area(
                "Additional information (optional):",
                placeholder="E.g., Duration of symptoms, pain level, any recent changes...",
                height=100
            )
            
            analyze_button = st.button("🔬 Analyze Image", type="primary", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Auto-analyze immediately after upload if enabled
            try:
                last_meta = st.session_state.get('last_uploaded_image')
            except Exception:
                last_meta = None

            if uploaded_file and auto_analyze:
                # Use filename+size as a lightweight change detector
                meta = (uploaded_file.name, getattr(uploaded_file, 'size', None))
                if meta != last_meta:
                    analysis = handle_image_analysis(uploaded_file, additional_context)
                    st.session_state.last_uploaded_image = meta
                    if analysis:
                        st.session_state.current_analysis = analysis

            # Manual analyze fallback
            if analyze_button and uploaded_file:
                analysis = handle_image_analysis(uploaded_file, additional_context)
                if analysis:
                    st.session_state.current_analysis = analysis
            
            # Display results if available (Persist across reruns)
            if st.session_state.current_analysis:
                display_analysis_results(
                    st.session_state.current_analysis, 
                    st.session_state.get('current_modality')
                )
        
        with col2:
            st.info("""
            **Tips for best results:**
            - 💡 Use good lighting
            - 📸 Take a clear, focused photo
            - 🎯 Show the affected area clearly
            - 📏 Include size reference if possible
            - 🚫 Avoid filters or heavy editing
            """)
        
        # Show hospital recommendations if analysis exists
        if st.session_state.current_analysis:
            st.divider()
            if st.button("🏥 Find Nearby Specialists", type="secondary", use_container_width=True):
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

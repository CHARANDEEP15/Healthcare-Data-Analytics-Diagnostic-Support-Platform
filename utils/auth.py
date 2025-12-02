"""
Authentication module for Skin Disease Detector
"""
import streamlit as st
import time

# Simple hardcoded credentials with roles
# In production, use a database or identity provider
USERS = {
    "admin": {
        "password": "admin123",
        "role": "admin"
    },
    "patient": {
        "password": "patient123",
        "role": "patient"
    }
}

def check_password(username, password):
    """Verify username and password, returns (success, role)"""
    if username in USERS and USERS[username]["password"] == password:
        return True, USERS[username]["role"]
    return False, None

def login_page():
    """Render the login page"""
    st.markdown("""
    <style>
        .login-container {
            max-width: 400px;
            margin: 0 auto;
            padding: 40px;
            background: white;
            border-radius: 10px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
            text-align: center;
        }
        .login-header {
            color: #0d47a1;
            margin-bottom: 20px;
        }
    </style>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown('<div class="login-container">', unsafe_allow_html=True)
        st.markdown('<h2 class="login-header">🏥 Medical Portal Login</h2>', unsafe_allow_html=True)
        
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter username")
            password = st.text_input("Password", type="password", placeholder="Enter password")
            submit = st.form_submit_button("Login", type="primary", use_container_width=True)
            
            if submit:
                success, role = check_password(username, password)
                if success:
                    st.session_state['authenticated'] = True
                    st.session_state['username'] = username
                    st.session_state['role'] = role
                    st.success(f"Login successful! Welcome, {role.capitalize()}.")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error("Invalid username or password")
        
        st.markdown('</div>', unsafe_allow_html=True)
        st.caption("Demo: admin/admin123 (Dashboard) | patient/patient123 (Analysis)")

def logout():
    """Logout the user"""
    st.session_state['authenticated'] = False
    st.session_state['username'] = None
    st.session_state['role'] = None
    st.rerun()

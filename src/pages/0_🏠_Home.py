# pages/0_🏠_Home.py
import streamlit as st
import re
from modules.user import User

st.set_page_config(page_title="Stock Market Simulator", page_icon="📈", layout="wide")

# Initialize session state
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'user' not in st.session_state:
    st.session_state.user = None
if 'guest_mode' not in st.session_state:
    st.session_state.guest_mode = False

def validate_username(username):
    """Validate username: at least 5 chars, starts with letter, no spaces"""
    if len(username) < 5:
        return False, "Username must be at least 5 characters long"
    if not username[0].isalpha():
        return False, "Username must start with a letter"
    if ' ' in username:
        return False, "Username cannot contain spaces"
    if not re.match("^[a-zA-Z0-9_]+$", username):
        return False, "Username can only contain letters, numbers, and underscores"
    return True, ""

def validate_email(email):
    """Validate email format"""
    if not email or not email.strip():
        return False, "Email is required"
    # Simple email regex pattern
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, "Please enter a valid email address"
    return True, ""

def validate_password(password):
    """Validate password: at least 6 characters"""
    if len(password) < 6:
        return False, "Password must be at least 6 characters long"
    return True, ""

# Check if already logged in
if st.session_state.authenticated and st.session_state.user:
    st.success(f"✅ Already logged in as **{st.session_state.user.username}**")
    st.info("👈 Use the sidebar to navigate to different pages")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("💰 Available Balance", f"Rs. {st.session_state.user.money:,.2f}")
    with col2:
        portfolio_count = len(st.session_state.user.portfolio)
        st.metric("📊 Stocks Owned", portfolio_count)
    with col3:
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.user = None
            st.session_state.guest_mode = False
            st.rerun()

elif st.session_state.guest_mode:
    st.info("👁️ **Browsing as Guest** - Limited access to analysis features")
    st.write("### Available Features:")
    st.write("- 📊 Seasonality Analysis")
    st.write("- 🎯 Event Analysis")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔐 Login to Access Full Features", use_container_width=True, type="primary"):
            st.session_state.guest_mode = False
            st.rerun()
    with col2:
        if st.button("🚪 Exit Guest Mode", use_container_width=True):
            st.session_state.guest_mode = False
            st.rerun()
    
    st.divider()
    st.info("👈 Use the sidebar to access **Seasonality Analysis** and **Event Analysis**")

else:
    # Login/Register UI
    st.title("🏦 Stock Market Simulator")
    st.subheader("Login or Create New Account")
    
    tab1, tab2, tab3, tab4 = st.tabs(["🔐 Login with Username", "📧 Login with Email", "✨ Register", "👁️ Continue as Guest"])
    
    with tab1:
        with st.form("login_username_form"):
            st.write("### Login with Username")
            username_input = st.text_input("Username", key="login_username")
            password_input = st.text_input("Password", type="password", key="login_username_password")
            submit_login = st.form_submit_button("Login", use_container_width=True)
            
            if submit_login:
                if not username_input.strip() or not password_input.strip():
                    st.error("❌ Please enter both username and password")
                else:
                    try:
                        user = User.load(username_input.strip(), password_input)
                        if user:
                            st.session_state.user = user
                            st.session_state.authenticated = True
                            st.session_state.guest_mode = False
                            st.success(f"✅ Welcome back, {user.username}!")
                            st.rerun()
                        else:
                            st.error("❌ Invalid username or password")
                    except Exception as e:
                        st.error(f"❌ Login error: {str(e)}")
    
    with tab2:
        with st.form("login_email_form"):
            st.write("### Login with Email")
            email_input = st.text_input("Email Address", key="login_email", placeholder="your.email@example.com")
            password_input_email = st.text_input("Password", type="password", key="login_email_password")
            submit_login_email = st.form_submit_button("Login", use_container_width=True)
            
            if submit_login_email:
                if not email_input.strip() or not password_input_email.strip():
                    st.error("❌ Please enter both email and password")
                else:
                    try:
                        user = User.load_by_email(email_input.strip().lower(), password_input_email)
                        if user:
                            st.session_state.user = user
                            st.session_state.authenticated = True
                            st.session_state.guest_mode = False
                            st.success(f"✅ Welcome back, {user.username}!")
                            st.rerun()
                        else:
                            st.error("❌ Invalid email or password")
                    except Exception as e:
                        st.error(f"❌ Login error: {str(e)}")
    
    with tab3:
        with st.form("register_form"):
            st.write("### Create New Account")
            
            new_name = st.text_input(
                "Full Name",
                key="reg_name",
                placeholder="Enter your full name",
                help="Your display name"
            )
            
            new_username = st.text_input(
                "Username (min 5 chars, starts with letter, no spaces)", 
                key="reg_username",
                help="Username must be at least 5 characters, start with a letter, and contain no spaces"
            )
            
            new_email = st.text_input(
                "Email Address", 
                key="reg_email",
                placeholder="your.email@example.com",
                help="Required for notifications and password recovery"
            )
            
            new_password = st.text_input(
                "Password (min 6 chars)", 
                type="password", 
                key="reg_password"
            )
            
            confirm_password = st.text_input(
                "Confirm Password", 
                type="password", 
                key="confirm_password"
            )
            
            st.info("ℹ️ All fields are required")
            
            submit_register = st.form_submit_button("Create Account", use_container_width=True)
            
            if submit_register:
                # Validate name
                if not new_name or not new_name.strip():
                    st.error("❌ Name is required")
                # Validate username
                elif not validate_username(new_username)[0]:
                    st.error(f"❌ {validate_username(new_username)[1]}")
                # Validate email
                elif not validate_email(new_email)[0]:
                    st.error(f"❌ {validate_email(new_email)[1]}")
                # Validate password
                elif not validate_password(new_password)[0]:
                    st.error(f"❌ {validate_password(new_password)[1]}")
                # Check password match
                elif new_password != confirm_password:
                    st.error("❌ Passwords do not match")
                else:
                    try:
                        # Create user with name and email
                        user = User.create(
                            username=new_username.strip(), 
                            password=new_password,
                            email=new_email.strip().lower(),  # Store email in lowercase
                            name=new_name.strip()  # Add name parameter
                        )
                        st.session_state.user = user
                        st.session_state.authenticated = True
                        st.session_state.guest_mode = False
                        st.success(f"✅ Account created successfully! Welcome, {user.name}!")
                        st.balloons()
                        st.rerun()
                    except ValueError as e:
                        st.error(f"❌ {str(e)}")
                    except Exception as e:
                        st.error(f"❌ Error creating account: {str(e)}")
    
    with tab4:
        st.write("### 👁️ Browse Without Signing In")
        st.write("Access limited features without creating an account:")
        
        col1, col2 = st.columns(2)
        with col1:
            st.success("✅ **Available Features:**")
            st.write("- 📊 Seasonality Analysis")
            st.write("- 🎯 Event Analysis")
        
        with col2:
            st.warning("🔒 **Requires Login:**")
            st.write("- Browse & Buy Stocks")
            st.write("- Portfolio Management")
            st.write("- Transaction History")
        
        if st.button("👁️ Continue as Guest", use_container_width=True, type="primary"):
            st.session_state.guest_mode = True
            st.session_state.authenticated = False
            st.session_state.user = None
            st.success("✅ Entering Guest Mode...")
            st.rerun()
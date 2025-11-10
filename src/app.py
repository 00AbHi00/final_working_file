import streamlit as st

st.set_page_config(
    page_title="Stock Market Simulator",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main-title {
        font-size: 3.5rem;
        font-weight: bold;
        text-align: center;
        background: linear-gradient(120deg, #1f77b4, #ff7f0e);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .subtitle {
        text-align: center;
        font-size: 1.3rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .feature-card {
        padding: 1.5rem;
        border-radius: 10px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        height: 100%;
        transition: transform 0.3s;
    }
    .feature-card:hover {
        transform: translateY(-5px);
    }
    .metric-card {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid #1f77b4;
    }
    .cta-button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem 2rem;
        border-radius: 10px;
        text-align: center;
        font-size: 1.2rem;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize guest mode if not exists
if 'guest_mode' not in st.session_state:
    st.session_state.guest_mode = False

# Check authentication
if st.session_state.get('authenticated') and st.session_state.get('user'):
    # ===== AUTHENTICATED USER DASHBOARD =====
    st.markdown(f'<p class="main-title">📈 Welcome, {st.session_state.user.username}!</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Your Trading Dashboard</p>', unsafe_allow_html=True)
    
    # Key Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("💰 Balance", f"Rs. {st.session_state.user.money:,.2f}")
    
    with col2:
        portfolio_count = len(st.session_state.user.portfolio)
        st.metric("📊 Stocks Owned", portfolio_count)
    
    with col3:
        # Calculate portfolio value
        total_value = 0
        for symbol, info in st.session_state.user.portfolio.items():
            total_value += info['quantity'] * info['avg_price']
        st.metric("💼 Portfolio Value", f"Rs. {total_value:,.2f}")
    
    with col4:
        net_worth = st.session_state.user.money + total_value
        st.metric("💎 Net Worth", f"Rs. {net_worth:,.2f}")
    
    st.divider()
    
    # Quick Actions
    st.subheader("🚀 Quick Actions")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("📊 Browse Stocks", use_container_width=True, type="primary"):
            st.switch_page("pages/1_📊_Browse_Stocks.py")
            st.stop()
    
    with col2:
        if st.button("💼 My Portfolio", use_container_width=True):
            st.switch_page("pages/2_💼_Portfolio.py")
            st.stop()
    
    with col3:
        if st.button("📜 Transaction History", use_container_width=True):
            st.switch_page("pages/3_📜_History.py")
            st.stop()
    
    with col4:
        if st.button("📊 Market Analysis", use_container_width=True):
            st.switch_page("pages/4_📊_Seasonality_Analysis.py")
            st.stop()
    
    st.divider()
    
    # Recent Activity Section
    st.subheader("📈 Market Features")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        with st.container():
            st.markdown("### 📊 Seasonality Analysis")
            st.write("Analyze seasonal patterns and trends in different market sectors")
            if st.button("View Analysis", key="seasonality", use_container_width=True):
                st.switch_page("pages/4_📊_Seasonality_Analysis.py")
                st.stop()
    
    with col2:
        with st.container():
            st.markdown("### 🎯 Event Analysis")
            st.write("Visualize market trends with important historical events")
            if st.button("View Events", key="events", use_container_width=True):
                st.switch_page("pages/5_🎯_Event_Analysis.py")
                st.stop()
    
    # with col3:
    #     with st.container():
    #         st.markdown("### ⌚ Watchlist")
    #         st.write("Keep track of your favorite stocks and monitor their performance")
    #         if st.button("My Watchlist", key="watchlist", use_container_width=True):
    #             st.switch_page("pages/6_⌚_Watchlist.py")
    #             st.stop()
    
    st.divider()
    
    # Logout button
    col1, col2, col3 = st.columns([2, 1, 2])
    with col2:
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.user = None
            st.session_state.guest_mode = False
            st.rerun()

elif st.session_state.get('guest_mode'):
    # ===== GUEST MODE DASHBOARD =====
    st.markdown('<p class="main-title">📈 Stock Market Simulator</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Guest Mode - Limited Access</p>', unsafe_allow_html=True)
    
    st.info("👁️ You're browsing as a guest. Login to access full trading features!")
    
    st.divider()
    
    # Available features for guests
    st.subheader("📊 Available Analysis Tools")
    
    col1, col2 = st.columns(2)
    
    with col1:
        with st.container():
            st.markdown("### 📊 Seasonality Analysis")
            st.write("Explore seasonal patterns and market trends across different sectors")
            st.write("- STL Decomposition")
            st.write("- Monthly Patterns")
            st.write("- Trend Forecasting")
            if st.button("🔍 Explore Seasonality", use_container_width=True, type="primary"):
                st.switch_page("pages/4_📊_Seasonality_Analysis.py")
                st.stop()
    
    with col2:
        with st.container():
            st.markdown("### 🎯 Event Analysis")
            st.write("Visualize how major events impacted market performance")
            st.write("- Historical Events")
            st.write("- Market Correlations")
            st.write("- Interactive Charts")
            if st.button("🔍 Explore Events", use_container_width=True, type="primary"):
                st.switch_page("pages/5_🎯_Event_Analysis.py")
                st.stop()
    
    st.divider()
    
    # Locked features
    st.subheader("🔒 Unlock Full Features")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.warning("### 📊 Browse Stocks")
        st.write("View and purchase stocks")
        st.caption("🔒 Requires Login")
    
    with col2:
        st.warning("### 💼 Portfolio")
        st.write("Manage your investments")
        st.caption("🔒 Requires Login")
    
    with col3:
        st.warning("### 📜 History")
        st.write("Track your transactions")
        st.caption("🔒 Requires Login")
    
    st.divider()
    
    # Call to action
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("🔐 Login / Register Now", use_container_width=True, type="primary"):
            st.switch_page("pages/0_🏠_Home.py")
            st.stop()

else:
    # ===== NON-AUTHENTICATED LANDING PAGE =====
    st.markdown('<p class="main-title">📈 Stock Market Simulator</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Learn to trade without the risk!</p>', unsafe_allow_html=True)
    
    # Hero Section
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                    padding: 2rem; border-radius: 15px; text-align: center; color: white;">
            <h2>🎯 Start Trading Today</h2>
            <p style="font-size: 1.1rem;">Get Rs. 1,00,000 virtual money to start</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.write("")  # Spacer
        
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("🔐 Login / Register", use_container_width=True, type="primary"):
                st.switch_page("pages/0_🏠_Home.py")
                st.stop()
        with col_b:
            if st.button("👁️ Browse as Guest", use_container_width=True):
                st.session_state.guest_mode = True
                st.rerun()
    
    st.divider()
    
    # Features Section
    st.subheader("✨ Features")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div style="padding: 1.5rem; background: #e3f2fd; border-radius: 10px; height: 200px; color:green;">
            <h3>📊 Real Data</h3>
            <p>Trade with historical stock data from real Nepali companies</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style="padding: 1.5rem; background: #f3e5f5; border-radius: 10px; height: 200px;color:red;">
            <h3>💼 Portfolio Tracking</h3>
            <p>Monitor your investments and view profit/loss in real-time</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div style="padding: 1.5rem; background: #e8f5e9; border-radius: 10px; height: 200px;color:blue;">
            <h3>📈 Technical Analysis</h3>
            <p>View indicators like SMA, EMA, RSI, MACD and more</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.divider()
    
    # How It Works
    st.subheader("🎯 How It Works")
    
    col1, col2 = st.columns([3, 2])
    
    with col1:
        st.markdown("""
        1. **Create Account** - Register with username and password
        2. **Get Virtual Money** - Start with Rs. 1,00,000
        3. **Browse Stocks** - Explore NEPSE listed companies
        4. **Make Trades** - Buy low, sell high
        5. **Track Performance** - Monitor your portfolio growth
        """)
    
    with col2:
        st.info("""
        ### 💡 Why Simulate?
        - **Zero Risk** learning
        - **Real Market** data
        - **Build Confidence**
        - **Test Strategies**
        """)
    
    st.divider()
    
    # Footer CTA
    st.markdown("### 🚀 Ready to Start?")
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("🎯 Get Started Now", use_container_width=True, type="primary", key="footer_cta"):
            st.switch_page("pages/0_🏠_Home.py")
            st.stop()
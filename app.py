"""
Dublin Bus Commuter Trust Dashboard - PRODUCTION v2.0
=====================================================
Multi-page app with beautiful UI and accurate metrics.

Features:
- Live Monitor: Real-time data with bus position map
- Historical Analysis: Full day trends and insights

Author: CS Masters Portfolio Project
Dublin Bus Innovation Challenge 2026
"""

import streamlit as st

# Page config
st.set_page_config(
    page_title="Dublin Bus Trust Dashboard",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Modern CSS with improved styling
st.markdown("""
<style>
    /* Global Styles */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    
    * {
        font-family: 'Inter', sans-serif;
    }
    
    /* Header */
    .main-header {
        font-size: 2.8rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0.5rem;
        animation: fadeIn 1s ease-in;
    }
    
    .sub-header {
        font-size: 1.1rem;
        color: #6c757d;
        text-align: center;
        margin-bottom: 2rem;
        animation: fadeIn 1.5s ease-in;
    }
    
    /* Animations */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(-10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.7; }
    }
    
    /* Live Indicator */
    .live-badge {
        display: inline-block;
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        color: white;
        padding: 0.6rem 1.5rem;
        border-radius: 50px;
        font-weight: 600;
        font-size: 0.9rem;
        box-shadow: 0 4px 15px rgba(245, 87, 108, 0.4);
        animation: pulse 2s infinite;
    }
    
    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.6rem 1.5rem;
        font-weight: 600;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.6);
    }
    
    /* Metrics */
    div[data-testid="stMetricValue"] {
        font-size: 1.8rem;
        font-weight: 700;
    }
    
    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%);
    }
    
    section[data-testid="stSidebar"] .stRadio label {
        font-weight: 500;
    }
    
    /* Section Headers */
    .section-divider {
        border-top: 3px solid #667eea;
        margin: 2rem 0 1.5rem 0;
        position: relative;
    }
    
    .section-divider::before {
        content: '';
        position: absolute;
        top: -3px;
        left: 0;
        width: 100px;
        height: 3px;
        background: linear-gradient(90deg, #f093fb 0%, #f5576c 100%);
    }
    
    /* Cards */
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.08);
        transition: all 0.3s ease;
        border-left: 4px solid #667eea;
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 4px 20px rgba(0,0,0,0.12);
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: #f0f2f6;
        border-radius: 8px;
        padding: 8px 16px;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
    }
    
    /* Dataframe */
    .dataframe {
        font-size: 0.85rem;
    }
    
    /* Info boxes */
    .stAlert {
        border-radius: 10px;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# Sidebar navigation
st.sidebar.markdown("## 🚌 Navigation")

page = st.sidebar.radio(
    "Select Page:",
    ["📊 Live Monitor", "📈 Historical Analysis"],
    label_visibility="collapsed"
)

st.sidebar.markdown("---")

# Dashboard info
st.sidebar.markdown("""
### 🎯 Dashboard Info

| Feature | Description |
|---------|-------------|
| **Live Monitor** | Real-time data (2hr window) |
| **Historical** | Full day analysis |
| **Updates** | Every 60 seconds |
| **Source** | NTA GTFS-RT API |

---

### 🚦 Status Legend

| Status | Threshold |
|--------|-----------|
| ✅ On Time | ±2 min |
| ⚠️ Delayed | 2-10 min |
| 🔴 Severe | >10 min |
| 👻 Ghost | Cancelled |

---

### 📍 Route Types

| Type | Routes |
|------|--------|
| **Spine** | E1, E2, F1, F2, G1, G2 |
| **C-Routes** | C1-C6 |
| **Orbital** | S2, S4, S6, S8 |
| **Night** | N2, N4, N6 |
| **Local** | L12, L14, L25 |
""")

st.sidebar.markdown("---")
st.sidebar.caption("Dublin Bus Innovation Challenge 2026")
st.sidebar.caption("CS Masters Portfolio Project")

# Route pages
if page == "📊 Live Monitor":
    import live_monitor
    live_monitor.show()
else:
    import historical_analysis
    historical_analysis.show()

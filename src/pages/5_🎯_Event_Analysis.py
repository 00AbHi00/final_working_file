import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="Event Analysis", page_icon="🎯", layout="wide")

# Authentication check
# if 'authenticated' not in st.session_state or not st.session_state.authenticated:
#     st.error("🔒 Please login first!")
#     st.info("👈 Go to Home page to login")
#     st.stop()

st.title("🎯 NEPSE Trends with Event Indicators")
st.write("Visualize market trends and important events over time")

# --- Load NEPSE Data ---
@st.cache_data
def load_nepse_data():
    try:
        df = pd.read_csv("data/seasonality/nepse_index_history_all_sector.csv")
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        numeric_cols = ['Open', 'High', 'Low', 'Close', 'Change', 'Percentage change', 'Turnover']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = df[col].astype(str).str.replace(',', '').astype(float)
        df = df.dropna(subset=['Date', 'Close', 'Category'])
        return df
    except FileNotFoundError:
        st.error("❌ NEPSE data file not found")
        return None

# --- Load Important Events ---
@st.cache_data
def load_events():
    try:
        events = pd.read_csv("data/seasonality/Important_Dates_csv.csv")
        events['Date (A.D.)'] = pd.to_datetime(events['Date (A.D.)'], errors='coerce')
        events = events.dropna(subset=['Date (A.D.)'])
        return events
    except FileNotFoundError:
        st.warning("⚠️ Important dates file not found. Chart will display without event markers.")
        return pd.DataFrame(columns=['Date (A.D.)', 'Particulars'])

df = load_nepse_data()
events = load_events()

if df is None:
    st.stop()

st.divider()

# --- Category Selector ---
col1, col2 = st.columns([2, 1])

with col1:
    categories = sorted(df['Category'].unique())
    selected_cats = st.multiselect(
        "📂 Select sectors to display:",
        categories,
        default=categories[:3] if len(categories) >= 3 else categories
    )

with col2:
    if not events.empty:
        event_types = sorted(events['Particulars'].unique())
        selected_events = st.multiselect(
            "📍 Select event types:",
            event_types,
            default=event_types[:4] if len(event_types) >= 4 else event_types
        )
    else:
        selected_events = []

if not selected_cats:
    st.warning("⚠️ Please select at least one category")
    st.stop()

# --- Event Color Map ---
color_map = {
    'Budget Annoucement': '#FF8C00',      # Dark Orange
    'Dashain': '#9370DB',                  # Medium Purple
    'General Election': '#000000',         # Black
    'Governor Change (Dr. Biswo Nath Poudel)': '#8B4513',  # Saddle Brown
    'First Lockdown Start': '#FF0000',     # Red
    'First Lockdown End': '#FF4500',       # Orange Red
    'Second Lockdown Start': '#8B0000',    # Dark Red
    'Second Lockdown End': '#A52A2A',      # Brown
    'New Finance minister- Surendra Pandey': '#008080',    # Teal
    'New Finance minister- Barsaman Pun': '#FF00FF'        # Magenta
}

# --- Plotly Figure ---
fig = go.Figure()

# --- Plot Category Lines ---
for cat in selected_cats:
    sub = df[df['Category'] == cat].copy()
    sub = sub.groupby('Date')['Close'].mean().reset_index()
    sub = sub.set_index('Date').asfreq('D')
    sub['Close'] = sub['Close'].interpolate()

    fig.add_trace(go.Scatter(
        x=sub.index,
        y=sub['Close'],
        mode='lines',
        name=cat,
        line=dict(width=2),
        hovertemplate='<b>%{fullData.name}</b><br>Date: %{x|%Y-%m-%d}<br>Close: %{y:.2f}<extra></extra>'
    ))

# --- Add Selected Event Lines ---
shapes, annotations = [], []
if not events.empty:
    for _, row in events.iterrows():
        event_type = row['Particulars']
        event_date = row['Date (A.D.)']
        if pd.notna(event_date) and event_type in selected_events:
            color = color_map.get(event_type, '#808080')  # Default gray
            shapes.append(dict(
                type='line',
                x0=event_date,
                x1=event_date,
                y0=0,
                y1=1,
                xref='x',
                yref='paper',
                line=dict(color=color, width=1.5, dash='dot')
            ))
            annotations.append(dict(
                x=event_date,
                y=1.03,
                yref='paper',
                text=event_type,
                showarrow=False,
                textangle=90,
                font=dict(color=color, size=9),
                xanchor='center'
            ))

fig.update_layout(shapes=shapes, annotations=annotations)

# --- Layout ---
fig.update_layout(
    title=dict(
        text="NEPSE Sector Trends with Important Events",
        x=0.5,
        xanchor='center',
        font=dict(size=18, color='#333')
    ),
    xaxis=dict(
        title="Date",
        showgrid=False,
        gridcolor='#f0f0f0'
    ),
    yaxis=dict(
        title="NEPSE Index",
        showgrid=False,
        gridcolor='#f0f0f0'
    ),
    template="plotly_white",
    legend=dict(
        orientation="h",
        yanchor="bottom",
        y=-0.2,
        xanchor="center",
        x=0.5,
        title_text="Toggle Sectors"
    ),
    height=700,
    hovermode='x unified'
)

# --- Display Chart ---
st.plotly_chart(fig, use_container_width=True)

# --- Event Legend ---
if not events.empty and selected_events:
    st.divider()
    st.subheader("📍 Event Legend")
    
    cols = st.columns(min(3, len(selected_events)))
    for idx, event in enumerate(selected_events):
        with cols[idx % 3]:
            color = color_map.get(event, '#808080')
            st.markdown(f'<div style="display: flex; align-items: center;">'
                       f'<div style="width: 20px; height: 3px; background-color: {color}; '
                       f'border: 1px dashed {color}; margin-right: 10px;"></div>'
                       f'<span>{event}</span></div>', unsafe_allow_html=True)

st.divider()
st.caption("💡 Tip: Click on legend items to toggle sectors on/off. Double-click to isolate a single sector.")

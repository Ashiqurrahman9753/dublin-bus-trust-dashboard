"""
Live Monitor Page - Last 2 Hours Data
======================================
Features:
- Live bus position map with color-coded routes
- Interactive time-series delay chart
- Route reliability analysis
- Problem area detection
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import folium_static
from datetime import datetime, timedelta
from collections import Counter
import numpy as np
from predictive_analysis import run_full_analysis

# Route categorization
MAIN_ROUTES = {'E1', 'E2', 'F1', 'F2', 'G1', 'G2', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'N4', '15', '39A', '41', '80'}
NON_PRIORITY = {'23', '24', '73', '82', '7', '16', '27', '27B', '39', '122', '150', 'S2', 'S4', 'S6', 'S8', 'W2', 'N2', 'N6', 'L12', 'L14', 'L89', 'L25'}

# Route family colors for map
ROUTE_COLORS = {
    'E': '#3498db',   # Blue - Spine E
    'F': '#2ecc71',   # Green - Spine F
    'G': '#9b59b6',   # Purple - Spine G
    'C': '#e74c3c',   # Red - C routes
    'N': '#f39c12',   # Orange - Night/N routes
    'S': '#1abc9c',   # Teal - S orbital
    'W': '#e91e63',   # Pink - W orbital
    'L': '#795548',   # Brown - Local
    '1': '#607d8b',   # Gray - Numbered (15, 16)
    '2': '#ff5722',   # Deep Orange - Numbered (23, 24, 27)
    '3': '#00bcd4',   # Cyan - Numbered (39, 39A)
    '4': '#8bc34a',   # Light Green - Numbered (41)
    '7': '#673ab7',   # Deep Purple - Numbered (7, 73)
    '8': '#ff9800',   # Amber - Numbered (80, 82)
    'default': '#666666'
}


def get_route_color(route):
    """Get color based on route family."""
    if not route:
        return ROUTE_COLORS['default']
    
    first_char = str(route)[0].upper()
    
    # Check for letter routes first
    if first_char in ['E', 'F', 'G', 'C', 'N', 'S', 'W', 'L']:
        return ROUTE_COLORS.get(first_char, ROUTE_COLORS['default'])
    
    # Numbered routes - group by first digit
    if first_char.isdigit():
        return ROUTE_COLORS.get(first_char, ROUTE_COLORS['default'])
    
    return ROUTE_COLORS['default']


@st.cache_data(ttl=60)
def load_trip_data():
    """Load trip data with 60s cache."""
    try:
        df = pd.read_csv('dublin_bus_data.csv')
        
        # Fix column names - handle both old and new naming
        column_mapping = {
            'Scheduled_Arrival_Time': 'Scheduled_Time',
            'Actual_GPS_Time': 'Actual_Time',
            'Stop_ID': 'Stop_Name'
        }
        
        for old, new in column_mapping.items():
            if old in df.columns and new not in df.columns:
                df.rename(columns={old: new}, inplace=True)
        
        # Parse datetime
        df['Scheduled_Time'] = pd.to_datetime(df['Scheduled_Time'])
        df['Actual_Time'] = pd.to_datetime(df['Actual_Time'], errors='coerce')
        
        # Add route priority
        df['Route_Priority'] = df['Route_Number'].apply(
            lambda x: 'Main Route' if x in MAIN_ROUTES else 'Non-Priority'
        )
        
        return df, datetime.now()
    except FileNotFoundError:
        st.error("❌ No trip data found. Run: `python fetch_nta_live_data.py`")
        st.stop()


@st.cache_data(ttl=60)
def load_bus_positions():
    """Load live bus position data."""
    try:
        df = pd.read_csv('bus_positions.csv')
        
        # Filter invalid coordinates (0,0 or outside Ireland)
        df = df[
            (df['Latitude'] > 53.0) & (df['Latitude'] < 53.6) &
            (df['Longitude'] > -6.8) & (df['Longitude'] < -5.8)
        ]
        
        return df
    except FileNotFoundError:
        return pd.DataFrame()


def calculate_metrics(df):
    """Calculate accurate metrics including Phase 1 predictive metrics."""
    total = len(df)

    if total == 0:
        return {
            'total': 0, 'ghost_count': 0, 'ghost_rate': 0,
            'severe_count': 0, 'severe_rate': 0,
            'avg_delay': 0, 'on_time_rate': 0,
            'high_ghost_risk': 0, 'bunching_count': 0
        }

    ghost = len(df[df['Status'].isin(['Ghost Bus', 'Cancelled/Ghost'])])
    severe = len(df[df['Status'] == 'Severely Delayed'])
    on_time = len(df[df['Status'].isin(['On Time', 'Early'])])

    # Avg delay excluding ghosts
    delays = df[df['Actual_Time'].notna()]['Delay_Minutes']
    avg_delay = delays.mean() if len(delays) > 0 else 0

    # Phase 1 metrics
    high_ghost_risk = 0
    bunching_count = 0

    if 'Ghost_Risk' in df.columns:
        high_ghost_risk = len(df[df['Ghost_Risk'].isin(['HIGH', 'CRITICAL'])])

    if 'Bunching_Flag' in df.columns:
        bunching_count = len(df[df['Bunching_Flag'] == True])

    return {
        'total': total,
        'ghost_count': ghost,
        'ghost_rate': (ghost / total) * 100,
        'severe_count': severe,
        'severe_rate': (severe / total) * 100,
        'avg_delay': avg_delay,
        'on_time_rate': (on_time / total) * 100,
        'high_ghost_risk': high_ghost_risk,
        'bunching_count': bunching_count
    }


def create_live_bus_map(positions_df, selected_routes=None):
    """Create live bus position map with color-coded markers."""
    
    if positions_df.empty:
        return None
    
    # Filter by selected routes if provided
    if selected_routes:
        positions_df = positions_df[positions_df['Route_Number'].isin(selected_routes)]
    
    if positions_df.empty:
        return None
    
    # Create map centered on Dublin
    m = folium.Map(
        location=[53.3498, -6.2603],
        zoom_start=12,
        tiles='cartodbpositron'
    )
    
    # Add bus markers
    for _, row in positions_df.iterrows():
        route = row['Route_Number']
        color = get_route_color(route)
        
        # Determine if it's a main route
        is_main = route in MAIN_ROUTES
        
        # Create custom icon
        icon = folium.DivIcon(
            html=f'''
                <div style="
                    background-color: {color};
                    color: white;
                    padding: 3px 6px;
                    border-radius: 12px;
                    font-size: 10px;
                    font-weight: bold;
                    border: 2px solid {'#FFD700' if is_main else 'white'};
                    white-space: nowrap;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.3);
                ">
                    🚌 {route}
                </div>
            ''',
            icon_size=(50, 20),
            icon_anchor=(25, 10)
        )
        
        folium.Marker(
            location=[row['Latitude'], row['Longitude']],
            icon=icon,
            popup=f"""
                <b>Route {route}</b><br>
                Vehicle: {row['Vehicle_ID']}<br>
                Priority: {'⭐ Main Route' if is_main else 'Standard'}<br>
                Updated: {row['Timestamp']}
            """
        ).add_to(m)
    
    # Add legend
    legend_html = '''
    <div style="
        position: fixed;
        bottom: 50px;
        left: 50px;
        z-index: 1000;
        background-color: white;
        padding: 10px;
        border-radius: 8px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.2);
        font-size: 12px;
    ">
        <b>🚌 Route Families</b><br>
        <span style="color:#3498db">●</span> E-Spine<br>
        <span style="color:#2ecc71">●</span> F-Spine<br>
        <span style="color:#9b59b6">●</span> G-Spine<br>
        <span style="color:#e74c3c">●</span> C-Routes<br>
        <span style="color:#1abc9c">●</span> S-Orbital<br>
        <span style="color:#f39c12">●</span> N-Routes<br>
        <span style="color:#FFD700">◉</span> = Main Route
    </div>
    '''
    m.get_root().html.add_child(folium.Element(legend_html))
    
    return m


def create_delay_timeline(df):
    """Create interactive time-series line graph showing delays over the 2-hour window."""
    
    if df.empty:
        return None
    
    # Group by time buckets (5-minute intervals) and route
    df_valid = df[df['Actual_Time'].notna()].copy()
    
    if df_valid.empty:
        return None
    
    # Create time buckets
    df_valid['Time_Bucket'] = df_valid['Scheduled_Time'].dt.floor('5min')
    
    # Calculate average delay per time bucket per route
    timeline_data = df_valid.groupby(['Time_Bucket', 'Route_Number']).agg({
        'Delay_Minutes': 'mean',
        'Trip_ID': 'count'
    }).reset_index()
    timeline_data.columns = ['Time', 'Route', 'Avg_Delay', 'Trip_Count']
    
    # Get top 10 routes by trip count for cleaner visualization
    top_routes = df_valid['Route_Number'].value_counts().head(10).index.tolist()
    timeline_filtered = timeline_data[timeline_data['Route'].isin(top_routes)]
    
    # Create line chart
    fig = px.line(
        timeline_filtered,
        x='Time',
        y='Avg_Delay',
        color='Route',
        markers=True,
        title='⏱️ Delay Trends Over Time (5-min intervals)',
        labels={
            'Avg_Delay': 'Average Delay (minutes)',
            'Time': 'Time',
            'Route': 'Route'
        },
        color_discrete_sequence=px.colors.qualitative.Set2
    )
    
    # Add reference lines
    fig.add_hline(y=0, line_dash="solid", line_color="green", 
                  annotation_text="On Time", annotation_position="right")
    fig.add_hline(y=2, line_dash="dash", line_color="orange", 
                  annotation_text="Minor Delay (+2min)", annotation_position="right")
    fig.add_hline(y=10, line_dash="dash", line_color="red", 
                  annotation_text="Severe (+10min)", annotation_position="right")
    
    fig.update_layout(
        height=450,
        hovermode='x unified',
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='right',
            x=1
        ),
        xaxis=dict(
            tickformat='%H:%M',
            title='Time'
        ),
        yaxis=dict(
            range=[-5, max(15, timeline_filtered['Avg_Delay'].max() + 2)]
        )
    )
    
    return fig


def create_overall_delay_timeline(df):
    """Create single line showing overall system delay over time."""
    
    if df.empty:
        return None
    
    df_valid = df[df['Actual_Time'].notna()].copy()
    
    if df_valid.empty:
        return None
    
    # Create time buckets (5-minute intervals)
    df_valid['Time_Bucket'] = df_valid['Scheduled_Time'].dt.floor('5min')
    
    # Calculate metrics per time bucket
    timeline = df_valid.groupby('Time_Bucket').agg({
        'Delay_Minutes': ['mean', 'std', 'count'],
        'Status': lambda x: (x.isin(['On Time', 'Early'])).sum() / len(x) * 100
    }).reset_index()
    
    timeline.columns = ['Time', 'Avg_Delay', 'Std_Delay', 'Trip_Count', 'On_Time_Rate']
    timeline['Std_Delay'] = timeline['Std_Delay'].fillna(0)
    
    # Create figure with secondary y-axis
    fig = go.Figure()
    
    # Average delay line
    fig.add_trace(go.Scatter(
        x=timeline['Time'],
        y=timeline['Avg_Delay'],
        mode='lines+markers',
        name='Avg Delay (min)',
        line=dict(color='#e74c3c', width=3),
        marker=dict(size=8),
        hovertemplate='<b>%{x|%H:%M}</b><br>Avg Delay: %{y:.1f} min<extra></extra>'
    ))
    
    # Add confidence band
    fig.add_trace(go.Scatter(
        x=list(timeline['Time']) + list(timeline['Time'][::-1]),
        y=list(timeline['Avg_Delay'] + timeline['Std_Delay']) + 
          list((timeline['Avg_Delay'] - timeline['Std_Delay'])[::-1]),
        fill='toself',
        fillcolor='rgba(231, 76, 60, 0.2)',
        line=dict(color='rgba(255,255,255,0)'),
        name='±1 Std Dev',
        hoverinfo='skip'
    ))
    
    # On-time rate on secondary axis
    fig.add_trace(go.Scatter(
        x=timeline['Time'],
        y=timeline['On_Time_Rate'],
        mode='lines+markers',
        name='On-Time %',
        line=dict(color='#2ecc71', width=2, dash='dot'),
        marker=dict(size=6),
        yaxis='y2',
        hovertemplate='<b>%{x|%H:%M}</b><br>On-Time: %{y:.1f}%<extra></extra>'
    ))
    
    # Reference lines
    fig.add_hline(y=0, line_dash="solid", line_color="gray", opacity=0.5)
    fig.add_hline(y=2, line_dash="dash", line_color="orange", opacity=0.5)
    fig.add_hline(y=10, line_dash="dash", line_color="red", opacity=0.5)
    
    fig.update_layout(
        title='📈 System Performance Timeline (Last 2 Hours)',
        height=400,
        hovermode='x unified',
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='center',
            x=0.5
        ),
        xaxis=dict(
            tickformat='%H:%M',
            title='Time'
        ),
        yaxis=dict(
            title='Average Delay (minutes)',
            range=[-2, max(12, timeline['Avg_Delay'].max() + 3)]
        ),
        yaxis2=dict(
            title='On-Time Rate (%)',
            overlaying='y',
            side='right',
            range=[0, 100],
            showgrid=False
        )
    )
    
    return fig


def create_route_performance(df):
    """Route reliability horizontal bar chart."""

    if df.empty:
        return None

    route_stats = df.groupby('Route_Number').agg({
        'Trip_ID': 'count',
        'Status': lambda x: (x.isin(['On Time', 'Early'])).sum()
    }).reset_index()

    route_stats.columns = ['Route', 'Total', 'OnTime']
    route_stats['Reliability'] = (route_stats['OnTime'] / route_stats['Total'] * 100).round(1)
    route_stats = route_stats.sort_values('Reliability')

    # Add route priority indicator
    route_stats['Priority'] = route_stats['Route'].apply(
        lambda x: '⭐ Main' if x in MAIN_ROUTES else 'Standard'
    )

    fig = go.Figure()

    fig.add_trace(go.Bar(
        y=route_stats['Route'],
        x=route_stats['Reliability'],
        orientation='h',
        marker=dict(
            color=route_stats['Reliability'],
            colorscale=[[0, '#e74c3c'], [0.5, '#f39c12'], [1, '#2ecc71']],
            showscale=True,
            colorbar=dict(title='Reliability %')
        ),
        text=[f"{r}% ({p})" for r, p in zip(route_stats['Reliability'], route_stats['Priority'])],
        textposition='outside',
        hovertemplate='<b>Route %{y}</b><br>Reliability: %{x:.1f}%<br>Trips: %{customdata}<extra></extra>',
        customdata=route_stats['Total']
    ))

    fig.update_layout(
        title='🚌 Route Reliability Ranking',
        xaxis_title='Reliability %',
        height=max(400, len(route_stats) * 28),
        showlegend=False,
        xaxis=dict(range=[0, 110])
    )

    return fig


def create_ghost_probability_chart(df):
    """Visualize ghost bus probability distribution."""

    if df.empty or 'Ghost_Probability' not in df.columns:
        return None

    # Create histogram of ghost probabilities
    fig = go.Figure()

    # Define risk categories
    risk_ranges = [
        (0, 20, 'LOW', '#2ecc71'),
        (20, 40, 'MODERATE', '#f39c12'),
        (40, 70, 'HIGH', '#e67e22'),
        (70, 100, 'CRITICAL', '#e74c3c')
    ]

    for min_val, max_val, label, color in risk_ranges:
        mask = (df['Ghost_Probability'] >= min_val) & (df['Ghost_Probability'] < max_val)
        count = mask.sum()

        fig.add_trace(go.Bar(
            x=[label],
            y=[count],
            name=label,
            marker_color=color,
            text=[count],
            textposition='outside',
            hovertemplate=f'<b>{label} Risk</b><br>Trips: %{{y}}<extra></extra>'
        ))

    fig.update_layout(
        title='🔮 Ghost Bus Risk Distribution',
        xaxis_title='Risk Level',
        yaxis_title='Number of Trips',
        height=350,
        showlegend=False
    )

    return fig


def create_bunching_alert_chart(df):
    """Visualize bus bunching incidents by route."""

    if df.empty or 'Bunching_Flag' not in df.columns:
        return None

    # Count bunching incidents by route
    bunching_by_route = df[df['Bunching_Flag'] == True].groupby('Route_Number').size().reset_index(name='Bunching_Count')

    if bunching_by_route.empty:
        return None

    bunching_by_route = bunching_by_route.sort_values('Bunching_Count', ascending=False)

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=bunching_by_route['Route_Number'],
        y=bunching_by_route['Bunching_Count'],
        marker=dict(
            color=bunching_by_route['Bunching_Count'],
            colorscale='Reds',
            showscale=True,
            colorbar=dict(title='Incidents')
        ),
        text=bunching_by_route['Bunching_Count'],
        textposition='outside',
        hovertemplate='<b>Route %{x}</b><br>Bunching Incidents: %{y}<extra></extra>'
    ))

    fig.update_layout(
        title='🚨 Bus Bunching Alerts by Route',
        xaxis_title='Route',
        yaxis_title='Bunching Incidents',
        height=350,
        showlegend=False
    )

    return fig


def show():
    """Main page function."""
    
    # Header
    st.markdown('<p class="main-header">🚌 Dublin Bus Live Monitor</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Real-Time Service Analysis | Last 2 Hours</p>', unsafe_allow_html=True)
    
    # Load data
    df, load_time = load_trip_data()
    positions_df = load_bus_positions()
    
    # Live indicator
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        bus_count = len(positions_df) if not positions_df.empty else 0
        st.markdown(f"""
            <center>
                <span class="live-badge">
                    🔴 LIVE | {load_time.strftime('%H:%M:%S')} | {bus_count} buses tracked
                </span>
            </center>
        """, unsafe_allow_html=True)
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # Sidebar filters
    st.sidebar.markdown("### 🎛️ Filters")
    
    # Route category filter
    route_category = st.sidebar.radio(
        "Route Priority:",
        ["All Routes", "Main Routes Only", "Non-Priority Only"],
        index=0
    )
    
    # Get available routes based on category
    if route_category == "Main Routes Only":
        available_routes = sorted([r for r in df['Route_Number'].unique() if r in MAIN_ROUTES])
    elif route_category == "Non-Priority Only":
        available_routes = sorted([r for r in df['Route_Number'].unique() if r in NON_PRIORITY])
    else:
        available_routes = sorted(df['Route_Number'].unique())
    
    # Route selection
    st.sidebar.markdown("**Select Routes:**")
    
    col1, col2 = st.sidebar.columns(2)
    with col1:
        if st.button("✅ Select All", use_container_width=True):
            st.session_state['selected_routes'] = available_routes
    with col2:
        if st.button("❌ Clear All", use_container_width=True):
            st.session_state['selected_routes'] = []
    
    if 'selected_routes' not in st.session_state:
        st.session_state['selected_routes'] = available_routes[:5]  # Default to first 5
    
    # Ensure selected routes are valid
    valid_selected = [r for r in st.session_state['selected_routes'] if r in available_routes]
    
    selected_routes = st.sidebar.multiselect(
        "Routes:",
        options=available_routes,
        default=valid_selected if valid_selected else available_routes[:5],
        key='route_select'
    )
    
    # Status filters
    st.sidebar.markdown("### 🚦 Status Filters")
    show_on_time = st.sidebar.checkbox("✅ On Time / Early", value=True)
    show_delayed = st.sidebar.checkbox("⚠️ Delayed", value=True)
    show_severe = st.sidebar.checkbox("🔴 Severely Delayed", value=True)
    show_ghost = st.sidebar.checkbox("👻 Ghost Buses", value=True)
    
    # Build filter
    status_filter = []
    if show_on_time:
        status_filter.extend(['On Time', 'Early'])
    if show_delayed:
        status_filter.append('Delayed')
    if show_severe:
        status_filter.append('Severely Delayed')
    if show_ghost:
        status_filter.append('Cancelled/Ghost')
    
    # Apply filters
    if len(selected_routes) == 0:
        st.warning("⚠️ Please select at least one route to view data")
        st.stop()
    
    filtered_df = df[
        (df['Route_Number'].isin(selected_routes)) &
        (df['Status'].isin(status_filter))
    ]
    
    if len(filtered_df) == 0:
        st.warning("⚠️ No data matches your filters")
        st.stop()
    
    # Calculate metrics
    metrics = calculate_metrics(filtered_df)

    # KPIs - Traditional Metrics
    st.markdown("### 📊 Key Metrics")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Trips", f"{metrics['total']:,}")

    with col2:
        st.metric(
            "👻 Ghost Buses",
            f"{metrics['ghost_count']}",
            delta=f"{metrics['ghost_rate']:.1f}%",
            delta_color="inverse"
        )

    with col3:
        st.metric(
            "🔴 Severely Delayed",
            f"{metrics['severe_count']}",
            delta=f"{metrics['severe_rate']:.1f}%",
            delta_color="inverse"
        )

    with col4:
        st.metric(
            "✅ On-Time Rate",
            f"{metrics['on_time_rate']:.1f}%"
        )

    # Phase 1 Predictive Metrics
    st.markdown("### 🔮 Predictive Intelligence (Phase 1)")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        if 'Ghost_Probability' in filtered_df.columns:
            avg_ghost_prob = filtered_df['Ghost_Probability'].mean()
            st.metric(
                "🎯 Avg Ghost Risk",
                f"{avg_ghost_prob:.1f}%",
                help="Average probability that scheduled buses won't arrive"
            )
        else:
            st.metric("🎯 Avg Ghost Risk", "N/A")

    with col2:
        st.metric(
            "⚠️ High Ghost Risk",
            f"{metrics['high_ghost_risk']}",
            help="Trips with HIGH or CRITICAL ghost probability"
        )

    with col3:
        st.metric(
            "🚨 Bunching Alerts",
            f"{metrics['bunching_count']}",
            help="Trips affected by bus bunching"
        )

    with col4:
        if 'Ghost_Probability' in filtered_df.columns:
            # Calculate estimated lost km
            ghost_trips = len(filtered_df[filtered_df['Status'].isin(['Ghost Bus', 'Cancelled/Ghost'])])
            estimated_lost_km = ghost_trips * 15  # 15km avg trip length
            st.metric(
                "📏 Est. Lost KM",
                f"{estimated_lost_km} km",
                help="Estimated kilometres of service not operated"
            )
        else:
            st.metric("📏 Est. Lost KM", "N/A")
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # ==================== LIVE BUS MAP ====================
    st.markdown("### 🗺️ Live Bus Positions")
    
    if not positions_df.empty:
        bus_map = create_live_bus_map(positions_df, selected_routes)
        if bus_map:
            folium_static(bus_map, width=900, height=500)
            
            # Bus count summary
            route_counts = positions_df[positions_df['Route_Number'].isin(selected_routes)]['Route_Number'].value_counts()
            st.caption(f"📍 Showing {route_counts.sum()} buses | Top routes: {', '.join([f'{r}: {c}' for r, c in route_counts.head(5).items()])}")
        else:
            st.info("No buses currently tracked for selected routes")
    else:
        st.warning("⚠️ No live position data available. Run `python fetch_nta_live_data.py` to fetch latest positions.")
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # ==================== DELAY TIMELINE ====================
    st.markdown("### 📈 Performance Timeline")
    
    # Tab selection for different timeline views
    timeline_tab1, timeline_tab2 = st.tabs(["📊 System Overview", "🚌 By Route"])
    
    with timeline_tab1:
        overall_chart = create_overall_delay_timeline(filtered_df)
        if overall_chart:
            st.plotly_chart(overall_chart, use_container_width=True)
        else:
            st.info("Not enough data for timeline visualization")
    
    with timeline_tab2:
        route_chart = create_delay_timeline(filtered_df)
        if route_chart:
            st.plotly_chart(route_chart, use_container_width=True)
        else:
            st.info("Not enough data for route timeline visualization")
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # ==================== ROUTE RELIABILITY ====================
    st.markdown("### 🏆 Route Reliability Analysis")

    perf_chart = create_route_performance(filtered_df)
    if perf_chart:
        st.plotly_chart(perf_chart, use_container_width=True, key="perf_chart")

    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)

    # ==================== PHASE 1 VISUALIZATIONS ====================
    st.markdown("### 🔮 Phase 1: Predictive Analytics")

    col1, col2 = st.columns(2)

    with col1:
        ghost_chart = create_ghost_probability_chart(filtered_df)
        if ghost_chart:
            st.plotly_chart(ghost_chart, use_container_width=True, key="ghost_prob_chart")
        else:
            st.info("📊 Ghost probability data not available. Run data fetcher to generate predictions.")

    with col2:
        bunching_chart = create_bunching_alert_chart(filtered_df)
        if bunching_chart:
            st.plotly_chart(bunching_chart, use_container_width=True, key="bunching_chart")
        else:
            st.info("📊 No bus bunching detected in current data window.")

    # ==================== DATA TABLE ====================
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    st.markdown("### 📋 Live Trip Data")
    
    # Status color mapping for dataframe
    def highlight_status(val):
        colors = {
            'On Time': 'background-color: #d4edda',
            'Early': 'background-color: #cce5ff',
            'Delayed': 'background-color: #fff3cd',
            'Severely Delayed': 'background-color: #f8d7da',
            'Cancelled/Ghost': 'background-color: #e2e3e5',
            'Ghost Bus': 'background-color: #e2e3e5'
        }
        return colors.get(val, '')

    # Select columns for display (include Phase 1 columns if available)
    base_columns = ['Trip_ID', 'Route_Number', 'Route_Priority', 'Stop_Name',
                    'Scheduled_Time', 'Actual_Time', 'Status', 'Delay_Minutes']

    # Add Phase 1 columns if they exist
    if 'Ghost_Probability' in filtered_df.columns:
        base_columns.append('Ghost_Probability')
    if 'Ghost_Risk' in filtered_df.columns:
        base_columns.append('Ghost_Risk')
    if 'Bunching_Flag' in filtered_df.columns:
        base_columns.append('Bunching_Flag')

    display_df = filtered_df[base_columns].copy()
    
    display_df = display_df.sort_values('Scheduled_Time', ascending=False).head(100)
    
    # Format times for display
    display_df['Scheduled_Time'] = display_df['Scheduled_Time'].dt.strftime('%H:%M:%S')
    display_df['Actual_Time'] = display_df['Actual_Time'].dt.strftime('%H:%M:%S')
    
    st.dataframe(
        display_df.style.applymap(highlight_status, subset=['Status']),
        use_container_width=True,
        height=400
    )
    
    # Download
    csv = filtered_df.to_csv(index=False)
    st.download_button(
        "📥 Download Filtered Data",
        data=csv,
        file_name=f"dublin_bus_live_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        mime="text/csv"
    )

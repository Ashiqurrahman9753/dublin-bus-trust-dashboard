"""
Live Monitor Page - Redesigned with Smart Filters & View Navigation
====================================================================
Features:
- Smart route filtering with preset groups
- View-based navigation (Overview, Live Map, Analytics, Data Table)
- Progressive disclosure for detailed information
- Simplified, user-friendly interface
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import folium
from streamlit_folium import folium_static
from datetime import datetime, timedelta
import numpy as np
from predictive_analysis import run_full_analysis

# Route categorization - Organized by family
ROUTE_FAMILIES = {
    '24hr Spine': {
        'E-Spine': ['E1', 'E2'],
        'F-Spine': ['F1', 'F2'],
        'G-Spine': ['G1', 'G2']
    },
    'C-Routes': {
        'C-Routes': ['C1', 'C2', 'C3', 'C4', 'C5', 'C6']
    },
    'Major Routes': {
        'Major': ['N4', '15', '39A', '41', '80']
    },
    'Radial Routes': {
        'Radial': ['23', '24', '73', '82', '7', '16', '27', '27B', '39', '122', '150']
    },
    'Orbital Routes': {
        'Orbital': ['S2', 'S4', 'S6', 'S8', 'W2', 'N2', 'N6']
    },
    'Local Routes': {
        'Local': ['L12', 'L14', 'L89', 'L25']
    }
}

# Flat list of main routes
MAIN_ROUTES = ['E1', 'E2', 'F1', 'F2', 'G1', 'G2', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'N4', '15', '39A', '41', '80']

# Route colors
ROUTE_COLORS = {
    'E': '#3498db', 'F': '#2ecc71', 'G': '#9b59b6', 'C': '#e74c3c',
    'N': '#f39c12', 'S': '#1abc9c', 'W': '#e91e63', 'L': '#795548',
    '1': '#607d8b', '2': '#ff5722', '3': '#00bcd4', '4': '#8bc34a',
    '7': '#673ab7', '8': '#ff9800', 'default': '#666666'
}


def get_route_color(route):
    """Get color based on route family."""
    if not route:
        return ROUTE_COLORS['default']
    first_char = str(route)[0].upper()
    if first_char in ['E', 'F', 'G', 'C', 'N', 'S', 'W', 'L']:
        return ROUTE_COLORS.get(first_char, ROUTE_COLORS['default'])
    if first_char.isdigit():
        return ROUTE_COLORS.get(first_char, ROUTE_COLORS['default'])
    return ROUTE_COLORS['default']


@st.cache_data(ttl=60)
def load_trip_data():
    """Load trip data with 60s cache."""
    try:
        df = pd.read_csv('dublin_bus_data.csv')
        df['Scheduled_Time'] = pd.to_datetime(df['Scheduled_Time'])
        df['Actual_Time'] = pd.to_datetime(df['Actual_Time'], errors='coerce')
        return df, datetime.now()
    except FileNotFoundError:
        st.error("❌ No trip data found. Run: `python fetch_nta_live_data.py`")
        st.stop()


@st.cache_data(ttl=60)
def load_bus_positions():
    """Load live bus position data."""
    try:
        df = pd.read_csv('bus_positions.csv')
        df = df[(df['Latitude'] > 53.0) & (df['Latitude'] < 53.6) &
                (df['Longitude'] > -6.8) & (df['Longitude'] < -5.8)]
        return df
    except FileNotFoundError:
        return pd.DataFrame()


def calculate_metrics(df):
    """Calculate metrics for display."""
    total = len(df)
    if total == 0:
        return {'total': 0, 'ghost_count': 0, 'ghost_rate': 0, 'severe_count': 0,
                'severe_rate': 0, 'avg_delay': 0, 'on_time_rate': 0,
                'high_ghost_risk': 0, 'bunching_count': 0}

    ghost = len(df[df['Status'].isin(['Ghost Bus', 'Cancelled/Ghost', 'Data Unavailable'])])
    severe = len(df[df['Status'] == 'Severely Delayed'])
    on_time = len(df[df['Status'].isin(['On Time', 'Early'])])
    delays = df[df['Actual_Time'].notna()]['Delay_Minutes']
    avg_delay = delays.mean() if len(delays) > 0 else 0

    high_ghost_risk = 0
    bunching_count = 0
    if 'Ghost_Risk' in df.columns:
        high_ghost_risk = len(df[df['Ghost_Risk'].isin(['HIGH', 'CRITICAL'])])
    if 'Bunching_Flag' in df.columns:
        bunching_count = len(df[df['Bunching_Flag'] == True])

    return {
        'total': total, 'ghost_count': ghost, 'ghost_rate': (ghost / total) * 100,
        'severe_count': severe, 'severe_rate': (severe / total) * 100,
        'avg_delay': avg_delay, 'on_time_rate': (on_time / total) * 100,
        'high_ghost_risk': high_ghost_risk, 'bunching_count': bunching_count
    }


def render_smart_filters(df):
    """Render smart route filtering UI in sidebar."""
    st.sidebar.markdown("### 🎛️ Smart Filters")

    # Quick preset groups
    st.sidebar.markdown("**Quick Select:**")
    col1, col2 = st.sidebar.columns(2)

    with col1:
        if st.button("⭐ Main Routes", use_container_width=True, help="E, F, G spines + C-routes + major routes"):
            st.session_state['selected_routes'] = MAIN_ROUTES
            st.rerun()

    with col2:
        if st.button("🌙 24hr Spine", use_container_width=True, help="E1, E2, F1, F2, G1, G2 only"):
            spine_routes = ['E1', 'E2', 'F1', 'F2', 'G1', 'G2']
            st.session_state['selected_routes'] = spine_routes
            st.rerun()

    col3, col4 = st.sidebar.columns(2)
    with col3:
        if st.button("🚨 Problems Only", use_container_width=True, help="Routes with delays or ghosts"):
            problem_routes = df[df['Status'].isin(['Delayed', 'Severely Delayed', 'Ghost Bus', 'Data Unavailable'])]['Route_Number'].unique().tolist()
            st.session_state['selected_routes'] = problem_routes if problem_routes else ['E1']
            st.rerun()

    with col4:
        if st.button("🌐 All Routes", use_container_width=True):
            st.session_state['selected_routes'] = sorted(df['Route_Number'].unique())
            st.rerun()

    st.sidebar.markdown("---")

    # Expandable route families
    with st.sidebar.expander("📍 Select by Route Family", expanded=False):
        st.markdown("**Choose specific route families:**")

        selected_families = []
        for family_name, subfamilies in ROUTE_FAMILIES.items():
            if st.checkbox(f"**{family_name}**", key=f"family_{family_name}"):
                for subfamily, routes in subfamilies.items():
                    selected_families.extend(routes)

        if selected_families:
            if st.button("Apply Family Selection", use_container_width=True):
                st.session_state['selected_routes'] = selected_families
                st.rerun()

    # Manual route selection (advanced)
    with st.sidebar.expander("🔧 Advanced: Manual Selection", expanded=False):
        all_routes = sorted(df['Route_Number'].unique())
        manual_selection = st.multiselect(
            "Choose specific routes:",
            options=all_routes,
            default=st.session_state.get('selected_routes', MAIN_ROUTES[:5])[:10],
            key='manual_route_select'
        )
        if st.button("Apply Manual Selection", use_container_width=True):
            st.session_state['selected_routes'] = manual_selection if manual_selection else MAIN_ROUTES[:5]
            st.rerun()

    st.sidebar.markdown("---")

    # Status filters
    with st.sidebar.expander("🚦 Status Filters", expanded=True):
        show_problems_only = st.checkbox("🚨 Show Problems Only", value=False,
                                         help="Show only delayed, severe, or missing buses")

        if not show_problems_only:
            show_on_time = st.checkbox("✅ On Time / Early", value=True)
            show_delayed = st.checkbox("⚠️ Delayed (2-10 min)", value=True)
            show_severe = st.checkbox("🔴 Severely Delayed (>10 min)", value=True)
            show_unavailable = st.checkbox("👻 Missing/Unavailable", value=True)
        else:
            show_on_time = False
            show_delayed = True
            show_severe = True
            show_unavailable = True

        return {
            'show_on_time': show_on_time,
            'show_delayed': show_delayed,
            'show_severe': show_severe,
            'show_unavailable': show_unavailable
        }


def apply_filters(df, selected_routes, status_filters):
    """Apply route and status filters to dataframe."""
    # Route filter
    filtered_df = df[df['Route_Number'].isin(selected_routes)]

    # Status filter
    status_list = []
    if status_filters['show_on_time']:
        status_list.extend(['On Time', 'Early'])
    if status_filters['show_delayed']:
        status_list.extend(['Delayed', 'Slight Delay'])
    if status_filters['show_severe']:
        status_list.append('Severely Delayed')
    if status_filters['show_unavailable']:
        status_list.extend(['Ghost Bus', 'Cancelled/Ghost', 'Data Unavailable'])

    filtered_df = filtered_df[filtered_df['Status'].isin(status_list)]
    return filtered_df


def create_live_bus_map(positions_df, selected_routes):
    """Create full-width interactive bus position map."""
    if positions_df.empty:
        return None

    positions_df = positions_df[positions_df['Route_Number'].isin(selected_routes)]
    if positions_df.empty:
        return None

    # Create map centered on Dublin
    m = folium.Map(location=[53.3498, -6.2603], zoom_start=12, tiles='cartodbpositron')

    # Add bus markers (no emoji, solid colored circles)
    for _, row in positions_df.iterrows():
        route = row['Route_Number']
        color = get_route_color(route)

        folium.CircleMarker(
            location=[row['Latitude'], row['Longitude']],
            radius=8,
            popup=f"<b>Route {route}</b><br>Vehicle: {row['Vehicle_ID']}<br>Updated: {row['Timestamp']}",
            color=color,
            fill=True,
            fillColor=color,
            fillOpacity=0.8,
            weight=2
        ).add_to(m)

    return m


def render_overview(filtered_df, metrics):
    """Render Overview tab - Big picture metrics + problem areas."""
    st.markdown("## 📊 Service Overview")

    # Hero metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        # Service health score (0-100)
        health_score = max(0, 100 - metrics['ghost_rate'] - (metrics['avg_delay'] * 2))
        health_color = "🟢" if health_score >= 80 else "🟡" if health_score >= 60 else "🔴"
        st.metric("Service Health", f"{health_score:.0f}/100", delta=health_color, help="Overall service quality score")

    with col2:
        st.metric("Total Trips", f"{metrics['total']:,}", help="Trips tracked in last 2 hours")

    with col3:
        ghost_delta = f"-{metrics['ghost_rate']:.1f}%" if metrics['ghost_rate'] > 0 else "All Good"
        st.metric("Missing Buses", metrics['ghost_count'], delta=ghost_delta, delta_color="inverse",
                  help="Scheduled buses not showing up")

    with col4:
        delay_delta = f"+{metrics['avg_delay']:.1f} min" if metrics['avg_delay'] > 0 else "On Time"
        st.metric("Avg Delay", f"{metrics['avg_delay']:.1f} min", delta=delay_delta, delta_color="inverse")

    st.markdown("---")

    # Quick status breakdown
    st.markdown("### 🚦 Quick Status Breakdown")
    col1, col2 = st.columns([2, 1])

    with col1:
        # Status distribution pie chart
        status_counts = filtered_df['Status'].value_counts()
        colors = {'On Time': '#28a745', 'Early': '#17a2b8', 'Slight Delay': '#ffc107',
                  'Delayed': '#fd7e14', 'Severely Delayed': '#dc3545',
                  'Data Unavailable': '#6c757d', 'Ghost Bus': '#343a40'}

        fig = go.Figure(data=[go.Pie(
            labels=status_counts.index,
            values=status_counts.values,
            marker=dict(colors=[colors.get(s, '#666666') for s in status_counts.index]),
            hole=0.4
        )])
        fig.update_layout(height=300, margin=dict(l=20, r=20, t=40, b=20),
                          title="Status Distribution")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("**Status Counts:**")
        for status, count in status_counts.items():
            pct = (count / len(filtered_df)) * 100
            st.markdown(f"- **{status}**: {count} ({pct:.1f}%)")

    st.markdown("---")

    # Top problem routes
    st.markdown("### 🚨 Top Problem Routes")
    problem_df = filtered_df[filtered_df['Status'].isin(['Delayed', 'Severely Delayed', 'Data Unavailable', 'Ghost Bus'])]

    if not problem_df.empty:
        route_problems = problem_df.groupby('Route_Number').agg({
            'Trip_ID': 'count',
            'Delay_Minutes': 'mean'
        }).sort_values('Trip_ID', ascending=False).head(5)
        route_problems.columns = ['Problem Trips', 'Avg Delay (min)']
        route_problems['Avg Delay (min)'] = route_problems['Avg Delay (min)'].round(1)

        st.dataframe(route_problems, use_container_width=True)
    else:
        st.success("✅ No problem routes detected! All services running smoothly.")

    # Expandable detailed insights
    with st.expander("📈 Show Detailed Insights", expanded=False):
        st.markdown("#### Predictive Analytics Summary")
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("High Ghost Risk Trips", metrics['high_ghost_risk'],
                      help="Trips with 40-100% probability of not arriving")

        with col2:
            st.metric("Bunching Incidents", metrics['bunching_count'],
                      help="Buses running too close together on same route")

        with col3:
            estimated_lost_km = metrics['ghost_count'] * 15
            st.metric("Est. Lost Service", f"{estimated_lost_km} km",
                      help="Estimated kilometres of cancelled service")


def render_live_map(positions_df, selected_routes):
    """Render Live Map tab - Full-width interactive map."""
    st.markdown("## 🗺️ Live Bus Positions")

    if not positions_df.empty:
        bus_map = create_live_bus_map(positions_df, selected_routes)
        if bus_map:
            # Full width map
            folium_static(bus_map, width=None, height=650)

            # Bus count summary
            route_counts = positions_df[positions_df['Route_Number'].isin(selected_routes)]['Route_Number'].value_counts()
            st.info(f"📍 **{route_counts.sum()} buses** currently tracked | Top routes: {', '.join([f'**{r}**: {c}' for r, c in route_counts.head(5).items()])}")
        else:
            st.warning("No buses currently tracked for selected routes")
    else:
        st.warning("⚠️ No live position data available. Run `python fetch_nta_live_data.py` to fetch latest positions.")


def render_analytics(filtered_df):
    """Render Analytics tab - Charts and visualizations."""
    st.markdown("## 📈 Predictive Analytics")

    st.info("💡 **What is this?** Smart predictions about bus reliability based on real-time data patterns.")

    # Ghost probability analysis
    st.markdown("### 🎯 Will My Bus Arrive? (Cancellation Risk)")

    if 'Ghost_Probability' in filtered_df.columns:
        col1, col2 = st.columns([3, 1])

        with col1:
            # Histogram of ghost probabilities
            fig = go.Figure()
            fig.add_trace(go.Histogram(
                x=filtered_df['Ghost_Probability'],
                nbinsx=20,
                marker=dict(color='#e74c3c', line=dict(color='white', width=1))
            ))
            fig.update_layout(
                title="Distribution of Cancellation Risk Across All Trips",
                xaxis_title="Cancellation Risk (%)",
                yaxis_title="Number of Trips",
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.markdown("**Risk Levels:**")
            low = len(filtered_df[filtered_df['Ghost_Risk'] == 'LOW'])
            mod = len(filtered_df[filtered_df['Ghost_Risk'] == 'MODERATE'])
            high = len(filtered_df[filtered_df['Ghost_Risk'] == 'HIGH'])
            crit = len(filtered_df[filtered_df['Ghost_Risk'] == 'CRITICAL'])

            st.metric("🟢 LOW", low, help="0-20% risk")
            st.metric("🟡 MODERATE", mod, help="20-40% risk")
            st.metric("🟠 HIGH", high, help="40-70% risk")
            st.metric("🔴 CRITICAL", crit, help="70-100% risk")

        with st.expander("ℹ️ What does this mean?", expanded=False):
            st.markdown("""
**Cancellation Risk** estimates the probability (0-100%) that a scheduled bus won't actually arrive.

**How it works:**
- Checks if bus has GPS tracking (no GPS = higher risk)
- Analyzes historical cancellation patterns for each route
- Considers current weather and service conditions
- Combines all factors into a single risk score

**For passengers:**
- LOW risk (0-20%): Bus very likely to arrive
- MODERATE risk (20-40%): Some uncertainty
- HIGH risk (40-70%): May want backup plan
- CRITICAL risk (70-100%): Consider alternative transport
""")
    else:
        st.warning("Ghost probability data not available. Run data fetcher to generate predictions.")

    st.markdown("---")

    # Bunching analysis
    st.markdown("### 🚌🚌 Buses Running Too Close (Bunching)")

    if 'Bunching_Flag' in filtered_df.columns:
        bunched_df = filtered_df[filtered_df['Bunching_Flag'] == True]

        if not bunched_df.empty:
            bunching_by_route = bunched_df.groupby('Route_Number').size().sort_values(ascending=False).head(10)

            fig = go.Figure(data=[go.Bar(
                x=bunching_by_route.values,
                y=bunching_by_route.index,
                orientation='h',
                marker=dict(color='#f39c12')
            )])
            fig.update_layout(
                title="Routes with Most Bunching Incidents",
                xaxis_title="Number of Bunched Trips",
                yaxis_title="Route",
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)

            with st.expander("ℹ️ What is bunching?", expanded=False):
                st.markdown("""
**Bus Bunching** happens when two or more buses on the same route end up traveling very close together, instead of being evenly spaced.

**Why it's bad:**
- Creates big gaps in service (long waits for next bus)
- First bus gets overcrowded, second bus is empty
- Wastes service capacity

**What causes it:**
- Traffic delays affect first bus
- Passengers take longer to board crowded bus
- Second bus catches up because it has fewer passengers

**Current threshold:** Buses are flagged as "bunched" when they're less than 50% of the scheduled time gap apart.
""")
        else:
            st.success("✅ No bunching detected in current data window!")
    else:
        st.warning("Bunching analysis not available.")


def render_data_table(filtered_df):
    """Render Data Table tab - Simplified table with column selector."""
    st.markdown("## 📋 Live Trip Data")

    # Column selector
    col1, col2 = st.columns([3, 1])

    with col1:
        st.markdown("**Showing data for selected routes and filters**")

    with col2:
        view_mode = st.selectbox("View Mode:", ["Compact", "Detailed", "Full"])

    # Define column sets
    compact_cols = ['Trip_ID', 'Route_Number', 'Scheduled_Time', 'Status', 'Delay_Minutes']
    detailed_cols = compact_cols + ['Stop_Name', 'Actual_Time', 'Ghost_Probability', 'Bunching_Flag']
    full_cols = filtered_df.columns.tolist()

    # Select columns based on view mode
    if view_mode == "Compact":
        display_cols = [c for c in compact_cols if c in filtered_df.columns]
    elif view_mode == "Detailed":
        display_cols = [c for c in detailed_cols if c in filtered_df.columns]
    else:
        display_cols = full_cols

    # Format times for display
    display_df = filtered_df[display_cols].copy()
    if 'Scheduled_Time' in display_df.columns:
        display_df['Scheduled_Time'] = display_df['Scheduled_Time'].dt.strftime('%H:%M')
    if 'Actual_Time' in display_df.columns:
        display_df['Actual_Time'] = display_df['Actual_Time'].dt.strftime('%H:%M')

    # Display with pagination
    page_size = st.slider("Rows per page:", 10, 100, 25, 5)
    total_pages = (len(display_df) - 1) // page_size + 1

    if total_pages > 1:
        page = st.number_input("Page:", min_value=1, max_value=total_pages, value=1)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        display_df = display_df.iloc[start_idx:end_idx]

    # Color-code status
    def highlight_status(row):
        if row['Status'] in ['On Time', 'Early']:
            return ['background-color: #d4edda'] * len(row)
        elif row['Status'] in ['Delayed', 'Slight Delay']:
            return ['background-color: #fff3cd'] * len(row)
        elif row['Status'] == 'Severely Delayed':
            return ['background-color: #f8d7da'] * len(row)
        elif row['Status'] in ['Data Unavailable', 'Ghost Bus']:
            return ['background-color: #e2e3e5'] * len(row)
        return [''] * len(row)

    styled_df = display_df.style.apply(highlight_status, axis=1)
    st.dataframe(styled_df, use_container_width=True, height=600)

    # Download button
    csv = filtered_df.to_csv(index=False)
    st.download_button(
        label="📥 Download Full Dataset (CSV)",
        data=csv,
        file_name=f"dublin_bus_data_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        mime="text/csv",
        use_container_width=True
    )


def show():
    """Main function to render the live monitor page."""

    # Get selected view from session state (set by app.py)
    selected_view = st.session_state.get('selected_view', '📊 Overview')

    # Load data
    df, load_time = load_trip_data()
    positions_df = load_bus_positions()

    # Live indicator at top
    bus_count = len(positions_df) if not positions_df.empty else 0
    st.markdown(f"""
        <center>
            <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                        color: white; padding: 15px; border-radius: 10px;
                        font-weight: bold; font-size: 1.1rem; margin-bottom: 20px;">
                🔴 LIVE | {load_time.strftime('%H:%M:%S')} | {bus_count} buses tracked
            </div>
        </center>
    """, unsafe_allow_html=True)

    # Render smart filters in sidebar
    status_filters = render_smart_filters(df)

    # Initialize selected routes if not exists
    if 'selected_routes' not in st.session_state:
        st.session_state['selected_routes'] = MAIN_ROUTES[:5]

    selected_routes = st.session_state.get('selected_routes', MAIN_ROUTES[:5])

    # Validate selection
    if len(selected_routes) == 0:
        st.warning("⚠️ Please select at least one route using the sidebar filters")
        st.stop()

    # Apply filters
    filtered_df = apply_filters(df, selected_routes, status_filters)

    if len(filtered_df) == 0:
        st.warning("⚠️ No data matches your current filters. Try adjusting the status filters.")
        st.stop()

    # Calculate metrics
    metrics = calculate_metrics(filtered_df)

    # Render appropriate view
    if selected_view == "📊 Overview":
        render_overview(filtered_df, metrics)
    elif selected_view == "🗺️ Live Map":
        render_live_map(positions_df, selected_routes)
    elif selected_view == "📈 Analytics":
        render_analytics(filtered_df)
    elif selected_view == "📋 Data Table":
        render_data_table(filtered_df)

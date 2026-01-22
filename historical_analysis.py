"""
Historical Analysis Page - Full Day Data
=========================================
Trends, patterns, and insights from complete day's operations.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

# Route categorization
MAIN_ROUTES = {'E1', 'E2', 'F1', 'F2', 'G1', 'G2', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'N4', '15', '39A', '41', '80'}


def show():
    """Historical analysis page."""
    
    st.markdown('<p class="main-header">📈 Historical Analysis</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Full Day Performance & Trends</p>', unsafe_allow_html=True)
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # Try to auto-load data
    try:
        df = pd.read_csv('dublin_bus_data.csv')
        
        # Fix column names
        column_mapping = {
            'Scheduled_Arrival_Time': 'Scheduled_Time',
            'Actual_GPS_Time': 'Actual_Time'
        }
        for old, new in column_mapping.items():
            if old in df.columns and new not in df.columns:
                df.rename(columns={old: new}, inplace=True)
        
        df['Scheduled_Time'] = pd.to_datetime(df['Scheduled_Time'])
        df['Actual_Time'] = pd.to_datetime(df['Actual_Time'], errors='coerce')
        
        data_loaded = True
        st.success(f"✅ Loaded {len(df):,} records from current dataset")
        
    except FileNotFoundError:
        data_loaded = False
        df = None
    
    if not data_loaded:
        # Info box for no data
        st.info("""
        **📊 Historical Data Features**
        
        This section provides full-day analysis including:
        - Hourly performance trends
        - Peak problem hours
        - Route comparison over time
        - Day-over-day comparisons
        
        **📄 Data Refresh**
        
        To fetch data, run the fetch script first.
        """)
        
        if st.button("🔄 Check for Data Again", use_container_width=True):
            st.rerun()
        return
    
    # ==================== METRICS ====================
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    st.markdown("### 📊 Summary Metrics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Trips", f"{len(df):,}")
    
    with col2:
        ghost = len(df[df['Status'] == 'Cancelled/Ghost'])
        st.metric("👻 Ghost Buses", ghost, f"{ghost/len(df)*100:.1f}%")
    
    with col3:
        severe = len(df[df['Status'] == 'Severely Delayed'])
        st.metric("🔴 Severe Delays", severe, f"{severe/len(df)*100:.1f}%")
    
    with col4:
        on_time = len(df[df['Status'].isin(['On Time', 'Early'])])
        st.metric("✅ On-Time Rate", f"{on_time/len(df)*100:.1f}%")
    
    # ==================== HOURLY TREND ====================
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    st.markdown("### 📈 Performance Over Time")
    
    # Create time buckets
    df['Hour'] = df['Scheduled_Time'].dt.hour
    df['Time_Bucket'] = df['Scheduled_Time'].dt.floor('10min')
    
    # Hourly aggregation
    hourly = df.groupby('Time_Bucket').agg({
        'Trip_ID': 'count',
        'Status': lambda x: (x.isin(['On Time', 'Early'])).sum() / len(x) * 100,
        'Delay_Minutes': 'mean'
    }).reset_index()
    hourly.columns = ['Time', 'Trip_Count', 'OnTimeRate', 'AvgDelay']
    
    # Create dual-axis chart
    fig = go.Figure()
    
    # On-time rate area
    fig.add_trace(go.Scatter(
        x=hourly['Time'],
        y=hourly['OnTimeRate'],
        mode='lines',
        fill='tozeroy',
        name='On-Time Rate %',
        line=dict(color='#2ecc71', width=2),
        fillcolor='rgba(46, 204, 113, 0.3)'
    ))
    
    # Average delay line
    fig.add_trace(go.Scatter(
        x=hourly['Time'],
        y=hourly['AvgDelay'],
        mode='lines+markers',
        name='Avg Delay (min)',
        line=dict(color='#e74c3c', width=3),
        marker=dict(size=6),
        yaxis='y2'
    ))
    
    fig.update_layout(
        title='System Performance Timeline',
        xaxis=dict(title='Time', tickformat='%H:%M'),
        yaxis=dict(title='On-Time Rate (%)', range=[0, 100], side='left'),
        yaxis2=dict(title='Avg Delay (min)', overlaying='y', side='right', range=[-2, 15]),
        height=450,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5),
        hovermode='x unified'
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # ==================== ROUTE COMPARISON ====================
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    st.markdown("### 🚌 Route Performance Comparison")
    
    # Route aggregation
    route_compare = df.groupby('Route_Number').agg({
        'Trip_ID': 'count',
        'Status': lambda x: (x.isin(['On Time', 'Early'])).sum(),
        'Delay_Minutes': ['mean', 'std']
    }).reset_index()
    
    route_compare.columns = ['Route', 'Total', 'OnTime', 'AvgDelay', 'StdDelay']
    route_compare['Reliability'] = (route_compare['OnTime'] / route_compare['Total'] * 100).round(1)
    route_compare['Priority'] = route_compare['Route'].apply(lambda x: '⭐ Main' if x in MAIN_ROUTES else 'Standard')
    route_compare = route_compare.sort_values('Reliability', ascending=True)
    
    # Interactive scatter plot
    fig = px.scatter(
        route_compare,
        x='AvgDelay',
        y='Reliability',
        size='Total',
        color='Priority',
        hover_name='Route',
        hover_data=['Total', 'AvgDelay', 'StdDelay'],
        title='Route Performance Matrix (Size = Trip Volume)',
        labels={
            'AvgDelay': 'Average Delay (min)',
            'Reliability': 'Reliability %',
            'Total': 'Trip Count'
        },
        color_discrete_map={'⭐ Main': '#667eea', 'Standard': '#95a5a6'}
    )
    
    # Add quadrant lines
    fig.add_hline(y=80, line_dash="dash", line_color="gray", opacity=0.5)
    fig.add_vline(x=2, line_dash="dash", line_color="gray", opacity=0.5)
    
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)
    
    # Performance table
    st.markdown("#### 📋 Route Rankings")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**🏆 Best Performers**")
        best = route_compare.nlargest(5, 'Reliability')[['Route', 'Reliability', 'Total', 'Priority']]
        st.dataframe(best, use_container_width=True, hide_index=True)
    
    with col2:
        st.markdown("**⚠️ Needs Improvement**")
        worst = route_compare.nsmallest(5, 'Reliability')[['Route', 'Reliability', 'Total', 'Priority']]
        st.dataframe(worst, use_container_width=True, hide_index=True)
    
    # ==================== STATUS BREAKDOWN ====================
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    st.markdown("### 📊 Status Distribution")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Pie chart
        status_counts = df['Status'].value_counts()
        
        fig = px.pie(
            values=status_counts.values,
            names=status_counts.index,
            title='Overall Status Distribution',
            color=status_counts.index,
            color_discrete_map={
                'On Time': '#2ecc71',
                'Early': '#3498db',
                'Delayed': '#f39c12',
                'Severely Delayed': '#e74c3c',
                'Cancelled/Ghost': '#95a5a6'
            }
        )
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Status by route heatmap
        status_route = df.groupby(['Route_Number', 'Status']).size().unstack(fill_value=0)
        
        # Normalize to percentages
        status_route_pct = status_route.div(status_route.sum(axis=1), axis=0) * 100
        
        # Sort by on-time rate
        if 'On Time' in status_route_pct.columns:
            sort_order = status_route_pct['On Time'].sort_values(ascending=False).index
            status_route_pct = status_route_pct.reindex(sort_order)
        
        fig = px.imshow(
            status_route_pct.head(15),  # Top 15 routes
            title='Status by Route (Top 15)',
            color_continuous_scale='RdYlGn',
            aspect='auto',
            labels=dict(x='Status', y='Route', color='%')
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # ==================== DELAY DISTRIBUTION ====================
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    st.markdown("### 📉 Delay Distribution Analysis")
    
    valid_delays = df[df['Delay_Minutes'].notna()]['Delay_Minutes']
    
    fig = go.Figure()
    
    fig.add_trace(go.Histogram(
        x=valid_delays,
        nbinsx=50,
        name='Delay Distribution',
        marker_color='#667eea'
    ))
    
    # Add vertical lines for thresholds
    fig.add_vline(x=0, line_dash="solid", line_color="green", 
                  annotation_text="On Time", annotation_position="top")
    fig.add_vline(x=2, line_dash="dash", line_color="orange", 
                  annotation_text="+2 min", annotation_position="top")
    fig.add_vline(x=10, line_dash="dash", line_color="red", 
                  annotation_text="+10 min (Severe)", annotation_position="top")
    
    fig.update_layout(
        title='Distribution of Delays',
        xaxis_title='Delay (minutes)',
        yaxis_title='Count',
        height=350,
        bargap=0.1
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Key stats
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Median Delay", f"{valid_delays.median():.1f} min")
    with col2:
        st.metric("95th Percentile", f"{valid_delays.quantile(0.95):.1f} min")
    with col3:
        st.metric("Max Delay", f"{valid_delays.max():.1f} min")
    
    # ==================== DOWNLOAD ====================
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    csv = df.to_csv(index=False)
    st.download_button(
        "📥 Download Full Dataset",
        data=csv,
        file_name=f"dublin_bus_historical_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv",
        use_container_width=True
    )
    
    # Instructions
    st.markdown("""
    ---
    ### 💡 Analysis Tips
    
    - **Route Matrix**: Routes in top-right quadrant (high reliability, low delay) are best performers
    - **Timeline**: Look for patterns - rush hours typically show lower on-time rates
    - **Heatmap**: Green = good performance, Red = needs attention
    - Compare **Main Routes** (⭐) vs Standard routes for priority analysis
    """)

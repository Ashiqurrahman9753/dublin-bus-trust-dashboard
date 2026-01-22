# 🚌 Dublin Bus Commuter Trust Dashboard

**Dublin Bus Innovation Challenge 2026 - CS Masters Portfolio Project**

A real-time dashboard visualizing the "Ghost Bus" phenomenon (gap between scheduled and actual arrival times) to demonstrate skills in Data Reliability and Business Intelligence.

## 📸 Features

### Live Monitor
- **🗺️ Live Bus Position Map**: Real-time GPS tracking with color-coded route markers
- **📈 Performance Timeline**: Interactive time-series showing delays over 2-hour window
- **📊 Route Reliability**: Comparative analysis of route performance
- **🚦 Status Filtering**: Filter by On Time, Delayed, Severe, Ghost buses

### Historical Analysis
- **📉 Day Trends**: Hourly performance patterns
- **🏆 Route Rankings**: Best and worst performers
- **📊 Status Distribution**: Pie charts and heatmaps
- **📥 Data Export**: Download filtered datasets

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Fetch Live Data
```bash
python fetch_nta_live_data.py
```

### 3. Run Dashboard
```bash
streamlit run app.py
```

## 📁 Project Structure

```
dublin_bus_dashboard/
├── app.py                    # Main Streamlit app with navigation
├── live_monitor.py           # Live monitoring page (2hr window)
├── historical_analysis.py    # Historical trends & analysis
├── fetch_nta_live_data.py    # NTA API data fetcher
├── dublin_bus_data.csv       # Trip update data
├── bus_positions.csv         # Live GPS coordinates
└── requirements.txt          # Python dependencies
```

## 🎯 Target Routes

| Category | Routes |
|----------|--------|
| **Spine (24hr)** | E1, E2, F1, F2, G1, G2 |
| **C-Routes** | C1, C2, C3, C4, C5, C6 |
| **Main** | N4, 15, 39A, 41, 80 |
| **Radials** | 23, 24, 73, 82 |
| **Popular** | 7, 16, 27, 27B, 39, 122, 150 |
| **Orbitals** | S2, S4, S6, S8, W2, N2, N6 |
| **Local** | L12, L14, L89, L25 |

## 🚦 Status Thresholds

| Status | Definition |
|--------|------------|
| ✅ **On Time** | Within ±2 minutes |
| ⚠️ **Delayed** | 2-10 minutes late |
| 🔴 **Severely Delayed** | >10 minutes late |
| 👻 **Ghost Bus** | Cancelled/No GPS data |

## 📊 Data Sources

- **NTA GTFS-Realtime API**: Trip updates & vehicle positions
- **GTFS Static**: Route names, stop information
- **Update Frequency**: 60 seconds

## 🛠️ Technical Stack

- **Frontend**: Streamlit
- **Visualization**: Plotly, Folium
- **Data**: Pandas, NumPy
- **API**: GTFS-Realtime Protocol Buffers

## 📝 Trip ID Format

Trip IDs are formatted as `{Route}-{Departure_Time}`:
- `E1-08:30` = E1 route departing at 08:30
- `39A-17:20` = 39A route departing at 17:20

---

**Author**: CS Masters Student  
**Challenge**: Dublin Bus Innovation Challenge 2026  
**Pillars**: Data Visualization & Smart Cities

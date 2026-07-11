import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

# =====================================================================
# Page Configuration
# =====================================================================
st.set_page_config(
    page_title="Executive Overview - Groww Investor Retention",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for premium styling, matching Groww aesthetics
st.markdown("""
<style>
    /* Clean white background and premium fonts */
    .reportview-container {
        background: #FFFFFF;
    }
    h1, h2, h3, h4, p, span {
        font-family: 'Inter', sans-serif !important;
    }
    
    /* Card Styling */
    div[data-testid="stMetric"] {
        background-color: #F8F9FA;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0px 4px 6px rgba(0, 0, 0, 0.05);
        border: 1px solid #E9ECEF;
    }
    div[data-testid="stMetric"]:hover {
        box-shadow: 0px 6px 10px rgba(0, 0, 0, 0.1);
        transition: 0.3s;
    }
    div[data-testid="stMetricValue"] {
        font-size: 28px !important;
        font-weight: 700 !important;
        color: #212529 !important;
    }
    
    /* Insight Cards */
    .insight-card {
        background-color: #F8F9FA;
        border-left: 5px solid #00D09C;
        padding: 20px;
        border-radius: 8px;
        margin-bottom: 20px;
        box-shadow: 0px 2px 4px rgba(0, 0, 0, 0.05);
    }
    .insight-card h4 {
        color: #343A40;
        margin-top: 0;
        margin-bottom: 10px;
        font-weight: 600;
    }
    .insight-card p {
        color: #495057;
        margin-bottom: 0;
        font-size: 15px;
        line-height: 1.5;
    }
    
    /* Executive Summary Box */
    .exec-summary {
        background-color: #EBF8F5;
        border: 1px solid #00D09C;
        border-radius: 10px;
        padding: 24px;
        margin-top: 20px;
    }
    .exec-summary h3 {
        color: #00D09C;
        margin-top: 0;
    }
    .exec-summary li {
        color: #212529;
        font-size: 16px;
        margin-bottom: 8px;
    }
</style>
""", unsafe_allow_html=True)

# =====================================================================
# Data Loading & Processing
# =====================================================================
@st.cache_data
def load_and_process_data():
    try:
        df = pd.read_csv('segmentation_output.csv')
    except FileNotFoundError:
        st.error("Data file 'segmentation_output.csv' not found. Please ensure the data pipeline has run.")
        return pd.DataFrame()
        
    # Map Risk Tiers as approved in the implementation plan
    def map_dashboard_risk_tier(row):
        if row['segment'] in ['active_panic', 'disengaged']:
            return 'High Risk'
        elif row['segment'] == 'engaged_holder':
            return 'Medium Risk'
        elif row['segment'] == 'no_panic' and str(row['risk_tier']).startswith('watch_'):
            return 'Watchlist'
        else:
            return 'Low Risk'
            
    df['dashboard_risk_tier'] = df.apply(map_dashboard_risk_tier, axis=1)
    
    return df

def calculate_dashboard_metrics(df):
    if df.empty:
        return {}
        
    total_users = len(df)
    
    # Users Requiring Immediate Action
    intervention_mask = df['recommended_intervention'].notna() & (df['recommended_intervention'] != 'None') & (df['recommended_intervention'] != '') & (df['recommended_intervention'] != 'NaN')
    intervention_df = df[intervention_mask]
    users_requiring_action = len(intervention_df)
    
    coverage_pct = (users_requiring_action / total_users * 100) if total_users > 0 else 0
    
    # Active Panic
    active_panic_users = len(df[df['segment'] == 'active_panic'])
    
    # Watchlist Users
    watchlist_users = len(df[df['dashboard_risk_tier'] == 'Watchlist'])
    
    # Average Risk Score
    if 'panic_probability' in df.columns:
        average_risk_score = df['panic_probability'].mean() * 100
    elif 'prob_active_panic' in df.columns:
        average_risk_score = df['prob_active_panic'].mean() * 100
    else:
        average_risk_score = df['risk_score'].mean() * 100
        
    # Intervention Distribution
    decision_coach_count = len(intervention_df[intervention_df['recommended_intervention'] == 'Decision Coach'])
    market_companion_count = len(intervention_df[intervention_df['recommended_intervention'] == 'Market Companion'])
    lifeos_count = len(intervention_df[intervention_df['recommended_intervention'] == 'LifeOS'])
    
    no_panic_count = len(df[df['segment'] == 'no_panic'])
    
    return {
        'total_users': total_users,
        'users_requiring_action': users_requiring_action,
        'coverage_pct': coverage_pct,
        'active_panic_users': active_panic_users,
        'watchlist_users': watchlist_users,
        'average_risk_score': average_risk_score,
        'decision_coach_count': decision_coach_count,
        'market_companion_count': market_companion_count,
        'lifeos_count': lifeos_count,
        'no_panic_count': no_panic_count
    }

df = load_and_process_data()
metrics = calculate_dashboard_metrics(df)

# Colors for charts
COLOR_MAP = {
    'No Panic': '#00D09C',        # Groww Green
    'Active Panic': '#FF4B4B',    # Red
    'Engaged Holder': '#FFA500',  # Orange
    'Disengaged': '#1E90FF',      # Blue
    
    'High Risk': '#FF4B4B',       # Red
    'Medium Risk': '#FFA500',     # Orange
    'Watchlist': '#FFC107',       # Yellow/Amber
    'Low Risk': '#00D09C'         # Groww Green
}

# Ensure display names are capitalized
segment_map = {
    'no_panic': 'No Panic',
    'active_panic': 'Active Panic',
    'engaged_holder': 'Engaged Holder',
    'disengaged': 'Disengaged'
}

if not df.empty:
    df['display_segment'] = df['segment'].map(segment_map)

# =====================================================================
# Sidebar Navigation
# =====================================================================
with st.sidebar:
    st.title("Dashboard Navigation")
    
    st.radio(
        "Menu",
        ["Executive Overview", "Investor Segmentation", "Persona Behaviour Profiles", "Intervention Strategy"],
        index=0,
        key="navigation"
    )
    
if st.session_state.navigation == "Investor Segmentation":
    import investor_segmentation
    investor_segmentation.render()
    st.stop()
elif st.session_state.navigation == "Persona Behaviour Profiles":
    import persona_behaviour_profiles
    persona_behaviour_profiles.render()
    st.stop()
elif st.session_state.navigation == "Intervention Strategy":
    import intervention_strategy
    intervention_strategy.render()
    st.stop()
elif st.session_state.navigation != "Executive Overview":
    st.info(f"The '{st.session_state.navigation}' page is a placeholder and not yet implemented.")
    st.stop()

# =====================================================================
# Main Content
# =====================================================================

# Section 1 — Dashboard Header
col1, col2 = st.columns([3, 1])
with col1:
    st.title("Groww Investor Retention Platform")
    st.markdown("##### *Predicting investor panic during market downturns and enabling proactive retention interventions.*")
with col2:
    st.markdown(f"<div style='text-align: right; color: #6C757D; padding-top: 20px;'>Last Updated:<br><b>{datetime.now().strftime('%b %d, %Y - %H:%M')}</b></div>", unsafe_allow_html=True)

st.markdown("<hr style='margin-top: 10px; margin-bottom: 30px;'>", unsafe_allow_html=True)

if df.empty:
    st.stop()

# Section 2 — Executive KPI Cards
col1, col2, col3, col4, col5, col6 = st.columns(6)

with col1:
    st.metric(
        label="Total Investors", 
        value=f"{metrics.get('total_users', 0):,}", 
        help="Investors currently being monitored."
    )
    st.markdown("<p style='font-size:12px; color:#6C757D; margin-top:-15px;'>Currently monitored</p>", unsafe_allow_html=True)
    
with col2:
    st.metric(
        label="Users Requiring Immediate Action", 
        value=f"{metrics.get('users_requiring_action', 0):,}",
        help="Users requiring immediate attention."
    )
    st.markdown(f"<p style='font-size:12px; color:#FF4B4B; margin-top:-15px; font-weight: 600;'>Coverage: {metrics.get('coverage_pct', 0):.1f}%</p>", unsafe_allow_html=True)

with col3:
    st.metric(
        label="Active Panic", 
        value=f"{metrics.get('active_panic_users', 0):,}",
        help="Users predicted to permanently exit. Highest priority intervention group."
    )
    active_panic_pct = (metrics.get('active_panic_users', 0) / metrics.get('total_users', 1) * 100) if metrics.get('total_users', 0) > 0 else 0
    st.markdown(f"<p style='font-size:12px; color:#FF4B4B; margin-top:-15px; font-weight: 600;'>{active_panic_pct:.1f}% of monitored investors</p>", unsafe_allow_html=True)

with col4:
    st.metric(
        label="Watchlist Users", 
        value=f"{metrics.get('watchlist_users', 0):,}",
        help="Users with moderate risk. Monitor closely before escalation."
    )
    st.markdown("<p style='font-size:12px; color:#FFA500; margin-top:-15px; font-weight: 600;'>Potential future intervention</p>", unsafe_allow_html=True)

with col5:
    st.metric(
        label="Average Risk Score", 
        value=f"{metrics.get('average_risk_score', 0):.1f}%",
        help="Mean probability of risk across all users."
    )
    st.markdown("<p style='font-size:12px; color:#6C757D; margin-top:-15px;'>Population average</p>", unsafe_allow_html=True)

with col6:
    st.metric(
        label="Intervention Queue", 
        value=f"{metrics.get('users_requiring_action', 0):,} Users",
        help="Number of users that will receive interventions today."
    )
    st.markdown(f"""
    <div style='font-size:12px; color:#343A40; margin-top:-15px;'>
        Decision Coach : {metrics.get('decision_coach_count', 0):,}<br>
        Market Companion : {metrics.get('market_companion_count', 0):,}<br>
        LifeOS : {metrics.get('lifeos_count', 0):,}
    </div>
    """, unsafe_allow_html=True)


st.markdown("<br>", unsafe_allow_html=True)

# Section 3 — Population Overview
st.markdown("### Population Overview")
st.markdown("<p style='color: #6C757D; margin-bottom: 20px;'>High-level breakdown of the currently monitored investor base by behavioral segment and risk tier.</p>", unsafe_allow_html=True)

col1, col2 = st.columns(2)

with col1:
    segment_counts = df['display_segment'].value_counts().reset_index()
    segment_counts.columns = ['Segment', 'Count']
    
    fig1 = px.pie(
        segment_counts, 
        names='Segment', 
        values='Count',
        hole=0.6,
        color='Segment',
        color_discrete_map=COLOR_MAP,
        title='Investor Segment Distribution'
    )
    fig1.update_traces(
        textposition='inside', 
        textinfo='percent',
        hovertemplate="<b>%{label}</b><br>Count: %{value:,}<br>Share: %{percent}<extra></extra>"
    )
    fig1.update_layout(
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5),
        margin=dict(t=40, b=0, l=0, r=0),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)'
    )
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    tier_counts = df['dashboard_risk_tier'].value_counts().reset_index()
    tier_counts.columns = ['Risk Tier', 'Count']
    
    # Sort tiers logically
    tier_order = {'High Risk': 0, 'Medium Risk': 1, 'Watchlist': 2, 'Low Risk': 3}
    tier_counts['sort'] = tier_counts['Risk Tier'].map(tier_order)
    tier_counts = tier_counts.sort_values('sort').drop('sort', axis=1)
    
    fig2 = px.pie(
        tier_counts, 
        names='Risk Tier', 
        values='Count',
        hole=0.6,
        color='Risk Tier',
        color_discrete_map=COLOR_MAP,
        title='Risk Tier Distribution'
    )
    fig2.update_traces(
        textposition='inside', 
        textinfo='percent',
        hovertemplate="<b>%{label}</b><br>Count: %{value:,}<br>Share: %{percent}<extra></extra>"
    )
    fig2.update_layout(
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5),
        margin=dict(t=40, b=0, l=0, r=0),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)'
    )
    st.plotly_chart(fig2, use_container_width=True)


st.markdown("<br>", unsafe_allow_html=True)

# Section 4 — Key Business Insights
st.markdown("### Key Business Insights")
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div class="insight-card">
        <h4>Behavior Before Panic</h4>
        <p>People who repeatedly checked their portfolio and sell page before the downturn were significantly more likely to permanently exit.</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="insight-card">
        <h4>Return Cushion Matters</h4>
        <p>The strongest predictor of panic was not the market itself, but whether the investor's own portfolio entered a loss.</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="insight-card">
        <h4>Intervention Opportunity</h4>
        <p>Personalized interventions can be delivered before panic behaviour begins.</p>
    </div>
    """, unsafe_allow_html=True)


# Section 5 — Executive Summary
if metrics:
    active_panic_pct = (metrics.get('active_panic_users', 0) / metrics.get('total_users', 1) * 100) if metrics.get('total_users', 0) > 0 else 0
    st.markdown(f"""
    <div class="exec-summary">
        <h3>Executive Summary</h3>
        <ul>
            <li><b>{metrics.get('total_users', 0):,}</b> investors are currently monitored.</li>
            <li><b>{metrics.get('users_requiring_action', 0):,}</b> users require proactive intervention.</li>
            <li>Active Panic users represent <b>{active_panic_pct:.1f}%</b> of the monitored base and remain the highest business priority.</li>
            <li>Decision Coach should be prioritized, followed by LifeOS and Market Companion.</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

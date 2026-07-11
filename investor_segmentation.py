import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Ensure consistent colors
COLOR_MAP = {
    'No Panic': '#00D09C',        # Groww Green
    'Active Panic': '#FF4B4B',    # Red
    'Engaged Holder': '#FFA500',  # Orange
    'Disengaged': '#1E90FF',      # Blue
}

@st.cache_data
def load_and_merge_data():
    try:
        seg_df = pd.read_csv('segmentation_output.csv')
        master_df = pd.read_csv('data/processed/master_dataset_final_clean.csv')
        
        # Merge on user_id
        df = pd.merge(seg_df, master_df, on='user_id', how='inner')
        
        # Clean segment names for display
        segment_map = {
            'no_panic': 'No Panic',
            'active_panic': 'Active Panic',
            'engaged_holder': 'Engaged Holder',
            'disengaged': 'Disengaged'
        }
        df['display_segment'] = df['segment'].map(segment_map)
        
        # Risk Tier Map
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
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return pd.DataFrame()

def calculate_segment_summary(df):
    summary = {}
    total_users = len(df)
    
    for seg in ['No Panic', 'Active Panic', 'Engaged Holder', 'Disengaged']:
        seg_df = df[df['display_segment'] == seg]
        count = len(seg_df)
        pct = (count / total_users * 100) if total_users > 0 else 0
        
        if seg == 'No Panic':
            intervention = 'None'
            sentence = 'Largest segment of resilient investors.' if count > 0 else 'No resilient investors found.'
        elif seg == 'Active Panic':
            intervention = 'Decision Coach'
            sentence = 'Highest business priority due to permanent exit risk.' if count > 0 else 'No active panic risk.'
        elif seg == 'Engaged Holder':
            intervention = 'Market Companion'
            sentence = 'Active but anxious; requires reassurance and education.' if count > 0 else 'No engaged holders.'
        elif seg == 'Disengaged':
            intervention = 'LifeOS'
            sentence = 'Drifting away; requires re-engagement through broader financial goals.' if count > 0 else 'No disengaged users.'
            
        summary[seg] = {
            'count': count,
            'pct': pct,
            'intervention': intervention,
            'sentence': sentence
        }
    return summary

def create_experience_chart(df):
    if df.empty: return go.Figure(), "No data available."
    exp_counts = df.groupby(['display_segment', 'investment_experience']).size().reset_index(name='count')
    seg_totals = df.groupby('display_segment').size().reset_index(name='total')
    exp_counts = pd.merge(exp_counts, seg_totals, on='display_segment')
    exp_counts['percentage'] = (exp_counts['count'] / exp_counts['total']) * 100
    
    fig = px.bar(
        exp_counts,
        x='display_segment',
        y='count',
        color='investment_experience',
        title='Investment Experience by Segment',
        barmode='stack',
        category_orders={"display_segment": ["No Panic", "Active Panic", "Engaged Holder", "Disengaged"]},
        custom_data=['percentage']
    )
    fig.update_traces(hovertemplate='<b>%{x}</b><br>Count: %{y:,}<br>Percentage: %{customdata[0]:.1f}%<extra></extra>')
    fig.update_layout(xaxis_title="Segment", yaxis_title="Number of Users", legend_title="Experience",
                      plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
                      
    ap_df = df[df['display_segment'] == 'Active Panic']
    if not ap_df.empty and not ap_df['investment_experience'].empty:
        most_common = ap_df['investment_experience'].mode()[0]
        obs = f"Active Panic investors are predominantly concentrated among investors with <b>{most_common}</b> experience."
    else:
        obs = "Active Panic investors show varied experience levels."
        
    return fig, obs

def create_risk_profile_chart(df):
    if df.empty: return go.Figure(), "No data available."
    risk_counts = df.groupby(['display_segment', 'risk_profile']).size().reset_index(name='count')
    seg_totals = df.groupby('display_segment').size().reset_index(name='total')
    risk_counts = pd.merge(risk_counts, seg_totals, on='display_segment')
    risk_counts['percentage'] = (risk_counts['count'] / risk_counts['total']) * 100
    
    fig = px.bar(
        risk_counts,
        x='display_segment',
        y='count',
        color='risk_profile',
        title='Risk Profile by Segment',
        barmode='group',
        category_orders={"display_segment": ["No Panic", "Active Panic", "Engaged Holder", "Disengaged"]},
        custom_data=['percentage']
    )
    fig.update_traces(hovertemplate='<b>%{x}</b><br>Count: %{y:,}<br>Percentage: %{customdata[0]:.1f}%<extra></extra>')
    fig.update_layout(xaxis_title="Segment", yaxis_title="Number of Users", legend_title="Risk Profile",
                      plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
                      
    ap_df = df[df['display_segment'] == 'Active Panic']
    if not ap_df.empty and not ap_df['risk_profile'].empty:
        most_common = ap_df['risk_profile'].mode()[0]
        obs = f"Even among Active Panic investors, the most common self-declared risk profile is <b>{most_common}</b>, showing a mismatch between stated tolerance and actual behavior."
    else:
        obs = "Self-declared risk profile may differ from actual downturn behavior."
        
    return fig, obs

def create_occupation_chart(df):
    if df.empty: return go.Figure(), "No data available."
    top_occupations = df['occupation'].value_counts().nlargest(8).index
    filtered_df = df[df['occupation'].isin(top_occupations)]
    
    occ_counts = filtered_df.groupby(['display_segment', 'occupation']).size().reset_index(name='count')
    seg_totals = filtered_df.groupby('display_segment').size().reset_index(name='total')
    occ_counts = pd.merge(occ_counts, seg_totals, on='display_segment')
    occ_counts['percentage'] = (occ_counts['count'] / occ_counts['total']) * 100
    
    fig = px.bar(
        occ_counts,
        y='occupation',
        x='count',
        color='display_segment',
        title='Top 8 Occupations by Segment',
        barmode='group',
        orientation='h',
        color_discrete_map=COLOR_MAP,
        category_orders={"display_segment": ["No Panic", "Active Panic", "Engaged Holder", "Disengaged"]},
        custom_data=['percentage']
    )
    fig.update_traces(hovertemplate='<b>%{y}</b><br>Count: %{x:,}<br>Percentage: %{customdata[0]:.1f}%<extra></extra>')
    fig.update_layout(xaxis_title="Number of Users", yaxis_title="Occupation", legend_title="Segment",
                      plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
                      
    if not df.empty and not df['occupation'].empty:
        overall_top = df['occupation'].mode()[0]
        obs = f"Across segments, <b>{overall_top}</b> represents a significant demographic, requiring tailored engagement strategies."
    else:
        obs = "Occupations drive different baseline engagement levels."
        
    return fig, obs

def create_income_chart(df):
    if df.empty: return go.Figure(), "No data available."
    
    df_copy = df.copy()
    if pd.api.types.is_numeric_dtype(df_copy['annual_income']):
        df_copy['income_bracket'] = pd.qcut(df_copy['annual_income'], q=4, labels=['Low', 'Medium', 'High', 'Very High'], duplicates='drop')
        income_col = 'income_bracket'
    else:
        income_col = 'annual_income'
        
    inc_counts = df_copy.groupby(['display_segment', income_col]).size().reset_index(name='count')
    seg_totals = df_copy.groupby('display_segment').size().reset_index(name='total')
    inc_counts = pd.merge(inc_counts, seg_totals, on='display_segment')
    inc_counts['percentage'] = (inc_counts['count'] / inc_counts['total']) * 100
    
    fig = px.bar(
        inc_counts,
        x='display_segment',
        y='count',
        color=income_col,
        title='Annual Income Distribution by Segment',
        barmode='group',
        category_orders={"display_segment": ["No Panic", "Active Panic", "Engaged Holder", "Disengaged"]},
        custom_data=['percentage']
    )
    fig.update_traces(hovertemplate='<b>%{x}</b><br>Count: %{y:,}<br>Percentage: %{customdata[0]:.1f}%<extra></extra>')
    fig.update_layout(xaxis_title="Segment", yaxis_title="Number of Users", legend_title="Income Bracket",
                      plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
                      
    ap_df = df_copy[df_copy['display_segment'] == 'Active Panic']
    if not ap_df.empty and not ap_df[income_col].empty:
        most_common = ap_df[income_col].mode()[0]
        obs = f"Active Panic investors most frequently fall into the <b>{most_common}</b> income bracket, affecting their overall loss tolerance."
    else:
        obs = "Income brackets influence absolute loss tolerance."
        
    return fig, obs

def create_profile_table(df):
    segments = ["No Panic", "Active Panic", "Engaged Holder", "Disengaged"]
    table_data = []
    
    for seg in segments:
        seg_df = df[df['display_segment'] == seg]
        if seg_df.empty:
            continue
            
        users = len(seg_df)
        avg_age = round(seg_df['age'].mean(), 1) if 'age' in seg_df.columns else "N/A"
        most_common_occ = seg_df['occupation'].mode()[0] if ('occupation' in seg_df.columns and not seg_df['occupation'].empty) else "N/A"
        most_common_risk = seg_df['risk_profile'].mode()[0] if ('risk_profile' in seg_df.columns and not seg_df['risk_profile'].empty) else "N/A"
        most_common_exp = seg_df['investment_experience'].mode()[0] if ('investment_experience' in seg_df.columns and not seg_df['investment_experience'].empty) else "N/A"
        
        avg_return = f"{seg_df['obs_return_pct'].mean():.2f}%" if 'obs_return_pct' in seg_df.columns else "N/A"
        avg_port = f"₹{seg_df['obs_portfolio_value'].mean():,.0f}" if 'obs_portfolio_value' in seg_df.columns else "N/A"
        avg_opens = f"{seg_df['obs_avg_app_opens'].mean():.1f}" if 'obs_avg_app_opens' in seg_df.columns else "N/A"
        
        if seg == 'No Panic':
            intervention = 'None'
        elif seg == 'Active Panic':
            intervention = 'Decision Coach'
        elif seg == 'Engaged Holder':
            intervention = 'Market Companion'
        elif seg == 'Disengaged':
            intervention = 'LifeOS'
            
        table_data.append({
            "Segment": seg,
            "Users": f"{users:,}",
            "Average Age": avg_age,
            "Most Common Occupation": most_common_occ,
            "Most Common Risk Profile": most_common_risk,
            "Most Common Inv Experience": most_common_exp,
            "Average Return %": avg_return,
            "Average Portfolio Value": avg_port,
            "Average App Opens": avg_opens,
            "Recommended Intervention": intervention
        })
        
    return pd.DataFrame(table_data)

def render():
    st.title("Investor Segmentation")
    st.markdown("##### *Understand the characteristics of each investor segment and identify who is most vulnerable during market downturns.*")
    st.markdown("<hr style='margin-top: 10px; margin-bottom: 30px;'>", unsafe_allow_html=True)
    
    df = load_and_merge_data()
    if df.empty:
        st.stop()
        
    # Section 2 - Global Filters
    st.markdown("### Filters")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        segment_filter = st.selectbox("Predicted Segment", ["All"] + sorted(list(df['display_segment'].dropna().unique())))
    with col2:
        risk_filter = st.selectbox("Risk Tier", ["All"] + sorted(list(df['dashboard_risk_tier'].dropna().unique())))
    with col3:
        occ_filter = st.selectbox("Occupation", ["All"] + sorted(list(df['occupation'].dropna().unique())))
    with col4:
        exp_filter = st.selectbox("Investment Experience", ["All"] + sorted(list(df['investment_experience'].dropna().unique())))
    with col5:
        profile_filter = st.selectbox("Risk Profile", ["All"] + sorted(list(df['risk_profile'].dropna().unique())))
        
    filtered_df = df.copy()
    if segment_filter != "All":
        filtered_df = filtered_df[filtered_df['display_segment'] == segment_filter]
    if risk_filter != "All":
        filtered_df = filtered_df[filtered_df['dashboard_risk_tier'] == risk_filter]
    if occ_filter != "All":
        filtered_df = filtered_df[filtered_df['occupation'] == occ_filter]
    if exp_filter != "All":
        filtered_df = filtered_df[filtered_df['investment_experience'] == exp_filter]
    if profile_filter != "All":
        filtered_df = filtered_df[filtered_df['risk_profile'] == profile_filter]
        
    st.markdown("<br>", unsafe_allow_html=True)
    
    if filtered_df.empty:
        st.warning("No users match the selected filters.")
        st.stop()
        
    # Section 3 - Segment Profile Summary
    st.markdown("### Segment Profile Summary")
    summary = calculate_segment_summary(filtered_df)
    
    col1, col2, col3, col4 = st.columns(4)
    cols = [col1, col2, col3, col4]
    segments_to_show = ["No Panic", "Active Panic", "Engaged Holder", "Disengaged"]
    
    for i, seg in enumerate(segments_to_show):
        with cols[i]:
            card_data = summary[seg]
            color = COLOR_MAP[seg]
            
            st.markdown(f"""
            <div style='background-color: #F8F9FA; border-left: 5px solid {color}; padding: 20px; border-radius: 8px; box-shadow: 0px 2px 4px rgba(0, 0, 0, 0.05); height: 100%;'>
                <h4 style='color: #343A40; margin-top: 0;'>{seg}</h4>
                <h2 style='color: #212529; margin-bottom: 5px;'>{card_data['count']:,}</h2>
                <p style='color: #6C757D; font-weight: 600; font-size: 14px; margin-bottom: 10px;'>{card_data['pct']:.1f}% of selected users</p>
                <div style='background-color: #E9ECEF; padding: 5px 10px; border-radius: 4px; font-size: 12px; font-weight: 600; display: inline-block; margin-bottom: 15px;'>
                    Intervention: {card_data['intervention']}
                </div>
                <p style='color: #495057; font-size: 14px; line-height: 1.4; margin-bottom: 0;'>{card_data['sentence']}</p>
            </div>
            """, unsafe_allow_html=True)
            
    st.markdown("<br><hr><br>", unsafe_allow_html=True)
    
    # Section 4 - Charts
    st.markdown("### Who are these investors?")
    
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        fig_exp, obs_exp = create_experience_chart(filtered_df)
        st.plotly_chart(fig_exp, use_container_width=True)
        st.markdown(f"""
        <div style='background-color: #F8F9FA; padding: 15px; border-radius: 8px; font-size: 14px;'>
            <b style='color: #343A40;'>Business Question:</b> Which experience level dominates each segment?<br>
            <b style='color: #343A40;'>Insight:</b> {obs_exp}
        </div>
        """, unsafe_allow_html=True)
        
    with chart_col2:
        fig_risk, obs_risk = create_risk_profile_chart(filtered_df)
        st.plotly_chart(fig_risk, use_container_width=True)
        st.markdown(f"""
        <div style='background-color: #F8F9FA; padding: 15px; border-radius: 8px; font-size: 14px;'>
            <b style='color: #343A40;'>Business Question:</b> Do self-declared aggressive investors actually panic less?<br>
            <b style='color: #343A40;'>Insight:</b> {obs_risk}
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("<br>", unsafe_allow_html=True)
    chart_col3, chart_col4 = st.columns(2)
    
    with chart_col3:
        fig_occ, obs_occ = create_occupation_chart(filtered_df)
        st.plotly_chart(fig_occ, use_container_width=True)
        st.markdown(f"""
        <div style='background-color: #F8F9FA; padding: 15px; border-radius: 8px; font-size: 14px;'>
            <b style='color: #343A40;'>Business Question:</b> Which occupations dominate every segment?<br>
            <b style='color: #343A40;'>Insight:</b> {obs_occ}
        </div>
        """, unsafe_allow_html=True)
        
    with chart_col4:
        fig_inc, obs_inc = create_income_chart(filtered_df)
        st.plotly_chart(fig_inc, use_container_width=True)
        st.markdown(f"""
        <div style='background-color: #F8F9FA; padding: 15px; border-radius: 8px; font-size: 14px;'>
            <b style='color: #343A40;'>Business Question:</b> Does income appear related to panic behaviour?<br>
            <b style='color: #343A40;'>Insight:</b> {obs_inc}
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("<br><hr><br>", unsafe_allow_html=True)
    
    # Section 5 - Segment Comparison Table
    st.markdown("### Segment Comparison Table")
    profile_table = create_profile_table(filtered_df)
    st.dataframe(profile_table, use_container_width=True, hide_index=True)

import streamlit as st

def render():
    st.title("Predict → Intervene → Retain")
    st.markdown("##### *Translating behavioral insights into personalized product interventions to reduce panic-driven investor churn.*")
    st.markdown("<hr style='margin-top: 10px; margin-bottom: 30px;'>", unsafe_allow_html=True)

    # Custom CSS
    st.markdown("""
    <style>
        /* General styling for this page */
        h1, h2, h3, h4, h5, p, span, div {
            font-family: 'Inter', sans-serif !important;
        }
        
        /* Section 1: Process Flow */
        .process-flow {
            display: flex;
            align-items: stretch;
            justify-content: space-between;
            margin-bottom: 2rem;
            margin-top: 1rem;
            gap: 10px;
        }
        .process-step {
            flex: 1;
            text-align: center;
            padding: 1.5rem 1rem;
            background: #FFFFFF;
            border: 1px solid #E9ECEF;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.05);
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: flex-start;
        }
        .process-arrow {
            display: flex;
            align-items: center;
            font-size: 1.5rem;
            color: #ADB5BD;
        }
        .process-icon {
            font-size: 2.2rem;
            margin-bottom: 0.8rem;
        }
        .process-title {
            font-weight: 600;
            margin-bottom: 0.5rem;
            color: #212529;
            font-size: 1.05rem;
        }
        .process-desc {
            font-size: 0.85rem;
            color: #6C757D;
            line-height: 1.4;
        }
        
        /* Section 2: Matrix Table */
        .matrix-table-container {
            overflow-x: auto;
            margin: 20px 0;
            box-shadow: 0 4px 10px rgba(0, 0, 0, 0.05);
            border-radius: 10px;
        }
        .matrix-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.95em;
            background-color: #FFFFFF;
            min-width: 800px;
        }
        .matrix-table th {
            background-color: #F8F9FA;
            color: #212529;
            text-align: left;
            font-weight: 600;
            padding: 15px 20px;
            border-bottom: 2px solid #E9ECEF;
            text-transform: uppercase;
            font-size: 0.85rem;
            letter-spacing: 0.5px;
        }
        .matrix-table td {
            padding: 15px 20px;
            border-bottom: 1px solid #E9ECEF;
            vertical-align: top;
            color: #495057;
            line-height: 1.6;
        }
        .matrix-table tr:last-child td {
            border-bottom: none;
        }
        
        /* Badges */
        .badge {
            padding: 6px 12px;
            border-radius: 20px;
            font-weight: 600;
            font-size: 0.85em;
            display: inline-block;
            white-space: nowrap;
        }
        .badge-red { background-color: #FFEAEA; color: #FF4B4B; border: 1px solid #FFC2C2; }
        .badge-orange { background-color: #FFF3CD; color: #FFA500; border: 1px solid #FFE69C; }
        .badge-blue { background-color: #E2F0FF; color: #1E90FF; border: 1px solid #B8DAFF; }
        .badge-green { background-color: #EBF8F5; color: #00D09C; border: 1px solid #BEECE0; }
        
        /* Section 3: Persona Cards */
        .persona-card {
            background: #FFFFFF;
            border: 1px solid #E9ECEF;
            border-radius: 12px;
            padding: 24px;
            margin-bottom: 24px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.05);
            height: 95%;
        }
        .persona-card:hover {
            box-shadow: 0 8px 15px rgba(0,0,0,0.08);
            transition: all 0.3s ease;
        }
        .persona-card-title {
            margin-bottom: 1rem;
        }
        .persona-section-title {
            font-size: 0.85rem;
            font-weight: 700;
            color: #495057;
            margin-top: 1.2rem;
            margin-bottom: 0.5rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            border-bottom: 1px solid #F1F3F5;
            padding-bottom: 5px;
        }
        .persona-card ul {
            padding-left: 20px;
            margin-bottom: 10px;
            color: #495057;
            font-size: 0.95rem;
        }
        .persona-card li {
            margin-bottom: 5px;
        }
        .persona-feature {
            margin-bottom: 8px;
            font-size: 0.95rem;
            color: #495057;
        }
        .persona-feature-title {
            font-weight: 600;
            color: #212529;
        }
        
        /* Section 4: KPI Cards */
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E9ECEF;
            border-radius: 12px;
            padding: 20px 15px;
            text-align: center;
            box-shadow: 0 4px 6px rgba(0,0,0,0.05);
            margin-bottom: 20px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            height: 160px;
        }
        .kpi-icon {
            font-size: 2rem;
            margin-bottom: 5px;
        }
        .kpi-trend {
            font-size: 1.5rem;
            font-weight: 900;
            margin-bottom: 5px;
        }
        .trend-positive { color: #00D09C; }
        .trend-negative { color: #FF4B4B; }
        .kpi-title {
            font-weight: 600;
            font-size: 1rem;
            color: #212529;
            margin-bottom: 5px;
            line-height: 1.2;
        }
        .kpi-desc {
            font-size: 0.8rem;
            color: #6C757D;
            line-height: 1.3;
        }
        
        /* Section 5: Executive Summary */
        .exec-rec-box {
            background: linear-gradient(135deg, #F8F9FA 0%, #FFFFFF 100%);
            border-left: 5px solid #00D09C;
            border-top: 1px solid #E9ECEF;
            border-right: 1px solid #E9ECEF;
            border-bottom: 1px solid #E9ECEF;
            border-radius: 8px;
            padding: 30px;
            margin-top: 10px;
            margin-bottom: 30px;
            box-shadow: 0 6px 12px rgba(0,0,0,0.05);
        }
        .exec-rec-title {
            font-size: 1.25rem;
            font-weight: 700;
            color: #212529;
            margin-bottom: 15px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .exec-rec-body {
            color: #495057;
            font-size: 1.05rem;
            line-height: 1.7;
        }
        .exec-rec-body p {
            margin-bottom: 12px;
        }
        
        /* Footer Flow */
        .footer-container {
            margin-top: 60px;
            margin-bottom: 20px;
            padding: 20px;
            background-color: #F8F9FA;
            border-radius: 12px;
            border: 1px dashed #DEE2E6;
        }
        .footer-flow {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 15px;
            font-weight: 600;
            color: #495057;
            flex-wrap: wrap;
            font-size: 0.95rem;
        }
        .footer-arrow {
            color: #00D09C;
            font-weight: bold;
        }
        .footer-title {
            text-align: center;
            color: #6C757D;
            font-size: 0.8rem;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 15px;
            font-weight: 700;
        }
    </style>
    """, unsafe_allow_html=True)

    # =====================================================================
    # SECTION 1: Behaviour → Prediction → Intervention Pipeline
    # =====================================================================
    st.markdown("### Behaviour → Prediction → Intervention Pipeline")
    
    st.markdown("""
    <div class="process-flow">
        <div class="process-step">
            <div class="process-icon">📉</div>
            <div class="process-title">Market Correction</div>
            <div class="process-desc">Investor experiences market volatility.</div>
        </div>
        <div class="process-arrow">➔</div>
        <div class="process-step">
            <div class="process-icon">👀</div>
            <div class="process-title">Behaviour Monitoring</div>
            <div class="process-desc">Platform observes signals: portfolio refreshes, sell attempts, SIP pauses, login frequency, holding period.</div>
        </div>
        <div class="process-arrow">➔</div>
        <div class="process-step">
            <div class="process-icon">🤖</div>
            <div class="process-title">ML Prediction</div>
            <div class="process-desc">Behavioral features fed into model to estimate each investor's panic withdrawal risk.</div>
        </div>
        <div class="process-arrow">➔</div>
        <div class="process-step">
            <div class="process-icon">🎯</div>
            <div class="process-title">Persona Classification</div>
            <div class="process-desc">Users mapped into behavioural personas (Active Panic, Engaged Holder, etc.).</div>
        </div>
        <div class="process-arrow">➔</div>
        <div class="process-step">
            <div class="process-icon">💬</div>
            <div class="process-title">Personalized Intervention</div>
            <div class="process-desc">Groww delivers targeted interventions specific to the investor's pattern.</div>
        </div>
        <div class="process-arrow">➔</div>
        <div class="process-step" style="border: 2px solid #00D09C; background-color: #F4FDF9;">
            <div class="process-icon">❤️</div>
            <div class="process-title">Retention</div>
            <div class="process-desc">Reduce panic withdrawals, increase confidence, and encourage long-term investing.</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # =====================================================================
    # SECTION 2: Behavioural Intervention Matrix
    # =====================================================================
    st.markdown("### Behavioural Intervention Matrix")
    
    st.markdown("""
    <div class="matrix-table-container">
        <table class="matrix-table">
            <thead>
                <tr>
                    <th style="width: 15%;">Persona</th>
                    <th style="width: 35%;">Behavioural Signals (Observed in Dataset)</th>
                    <th style="width: 25%;">Product Intervention</th>
                    <th style="width: 25%;">Business Objective</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td><span class="badge badge-red">Active Panic</span></td>
                    <td>
                        • Highest portfolio refresh frequency<br>
                        • Frequent sell attempts<br>
                        • High SIP pause activity<br>
                        • Short holding periods<br>
                        • High withdrawal tendency after market corrections
                    </td>
                    <td>
                        • Decision Coach<br>
                        • Market Companion<br>
                        • Historical Recovery Insights<br>
                        • Personalized reassurance notifications
                    </td>
                    <td><strong>Prevent panic withdrawal</strong></td>
                </tr>
                <tr>
                    <td><span class="badge badge-orange">Engaged Holder</span></td>
                    <td>
                        • Consistent login activity<br>
                        • Long holding periods<br>
                        • High SIP continuation<br>
                        • Low sell attempts<br>
                        • Regular investments
                    </td>
                    <td>
                        • Goal Tracker<br>
                        • Portfolio Analytics<br>
                        • Advanced Insights<br>
                        • Premium educational content
                    </td>
                    <td><strong>Increase engagement<br>Reward disciplined investing</strong></td>
                </tr>
                <tr>
                    <td><span class="badge badge-blue">Disengaged</span></td>
                    <td>
                        • Low login frequency<br>
                        • Minimal portfolio monitoring<br>
                        • Few investment actions<br>
                        • Low application engagement
                    </td>
                    <td>
                        • Monthly portfolio summary<br>
                        • Re-engagement campaigns<br>
                        • Educational nudges<br>
                        • Personalized reminders
                    </td>
                    <td><strong>Reactivate inactive investors</strong></td>
                </tr>
                <tr>
                    <td><span class="badge badge-green">No Panic</span></td>
                    <td>
                        • Balanced behaviour<br>
                        • Stable holding periods<br>
                        • Low sell attempts<br>
                        • Consistent investment habits
                    </td>
                    <td>
                        • Minimal intervention<br>
                        • Reward consistency<br>
                        • Portfolio milestone celebrations
                    </td>
                    <td><strong>Maintain healthy investing habits</strong></td>
                </tr>
            </tbody>
        </table>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # =====================================================================
    # SECTION 3: Why These Interventions? (Persona Cards)
    # =====================================================================
    st.markdown("### Why These Interventions?")
    
    col1, col2 = st.columns(2)
    
    with col1:
        with st.container(border=True):
            st.markdown("#### 🔴 Active Panic")
            st.markdown("**Behavioural Profile**")
            st.markdown("- Refreshes portfolio excessively\n- Attempts to sell frequently\n- Pauses SIPs\n- Holds investments for shorter durations")
            st.markdown("*These patterns indicate anxiety during volatile markets.*")
            st.markdown("**Recommended Features**")
            st.markdown("- **🧠 Decision Coach:** Provides personalized long-term investment guidance before a sell action.\n- **📊 Market Companion:** Explains market events and historical recoveries.\n- **📈 SIP Confidence Meter:** Visualizes how continuing SIPs benefits long-term wealth creation.")
            st.markdown("**Expected Outcome**\n\nReduce panic withdrawals while improving investor confidence.")
            
        with st.container(border=True):
            st.markdown("#### 🔵 Disengaged")
            st.markdown("**Behavioural Profile**")
            st.markdown("- Logs in infrequently\n- Rarely monitors portfolio\n- Makes very few investment actions\n- Shows low overall application engagement")
            st.markdown("*These patterns indicate a disconnect from wealth creation goals.*")
            st.markdown("**Recommended Features**")
            st.markdown("- **📅 Monthly Portfolio Summary:** Digestible, high-level overview of portfolio health.\n- **👋 Re-engagement Campaigns:** Targeted nudges based on past investment interests.\n- **🔔 Personalized Reminders:** Gentle prompts to review financial goals.")
            st.markdown("**Expected Outcome**\n\nReactivate inactive investors and rebuild consistent platform usage.")

    with col2:
        with st.container(border=True):
            st.markdown("#### 🟠 Engaged Holder")
            st.markdown("**Behavioural Profile**")
            st.markdown("- Consistently logs in to monitor\n- Maintains long holding periods\n- Continues SIPs through market volatility\n- Makes regular, disciplined investments")
            st.markdown("*These patterns indicate a disciplined, long-term mindset.*")
            st.markdown("**Recommended Features**")
            st.markdown("- **🎯 Goal Tracker:** Visualizes progress towards long-term financial milestones.\n- **🔬 Portfolio Analytics:** Advanced insights into portfolio composition and risk.\n- **🎓 Premium Content:** Access to deep-dive educational materials and webinars.")
            st.markdown("**Expected Outcome**\n\nIncrease engagement, platform loyalty, and reward disciplined investing.")
            
        with st.container(border=True):
            st.markdown("#### 🟢 No Panic")
            st.markdown("**Behavioural Profile**")
            st.markdown("- Exhibits balanced platform usage\n- Keeps stable holding periods\n- Shows low sell attempts during normal periods\n- Maintains consistent investment habits")
            st.markdown("*These patterns indicate healthy, steady-state investing behavior.*")
            st.markdown("**Recommended Features**")
            st.markdown("- **🤫 Minimal Intervention:** Avoid over-messaging to prevent alert fatigue.\n- **🏆 Reward Consistency:** Acknowledge streaks of uninterrupted SIPs.\n- **🎉 Milestone Celebrations:** Celebrate hitting specific portfolio value benchmarks.")
            st.markdown("**Expected Outcome**\n\nMaintain healthy investing habits without disrupting the user experience.")

    st.markdown("<br>", unsafe_allow_html=True)

    # =====================================================================
    # SECTION 4: Expected Business Impact
    # =====================================================================
    st.markdown("### Expected Business Impact")
    
    k1, k2, k3 = st.columns(3)
    k4, k5, k6 = st.columns(3)
    
    with k1:
        st.markdown("""
        <div class="kpi-card">
            <div class="kpi-icon">📉</div>
            <div class="kpi-trend trend-positive">↓</div>
            <div class="kpi-title">Reduced Panic Withdrawals</div>
            <div class="kpi-desc">Fewer impulsive liquidations.</div>
        </div>
        """, unsafe_allow_html=True)
    with k2:
        st.markdown("""
        <div class="kpi-card">
            <div class="kpi-icon">🛡️</div>
            <div class="kpi-trend trend-positive">↑</div>
            <div class="kpi-title">Higher D30 Investor Retention</div>
            <div class="kpi-desc">More users staying active 30 days post-downturn.</div>
        </div>
        """, unsafe_allow_html=True)
    with k3:
        st.markdown("""
        <div class="kpi-card">
            <div class="kpi-icon">💰</div>
            <div class="kpi-trend trend-positive">↑</div>
            <div class="kpi-title">Higher SIP Continuation</div>
            <div class="kpi-desc">Fewer users pausing systematic investments.</div>
        </div>
        """, unsafe_allow_html=True)
        
    with k4:
        st.markdown("""
        <div class="kpi-card">
            <div class="kpi-icon">🧠</div>
            <div class="kpi-trend trend-positive">↑</div>
            <div class="kpi-title">Improved Investor Confidence</div>
            <div class="kpi-desc">Better understanding of market cycles.</div>
        </div>
        """, unsafe_allow_html=True)
    with k5:
        st.markdown("""
        <div class="kpi-card">
            <div class="kpi-icon">🎧</div>
            <div class="kpi-trend trend-positive">↓</div>
            <div class="kpi-title">Lower Support Requests</div>
            <div class="kpi-desc">Fewer anxiety-driven tickets to customer support.</div>
        </div>
        """, unsafe_allow_html=True)
    with k6:
        st.markdown("""
        <div class="kpi-card">
            <div class="kpi-icon">🌱</div>
            <div class="kpi-trend trend-positive">↑</div>
            <div class="kpi-title">Higher Long-Term Portfolio Growth</div>
            <div class="kpi-desc">Increased average holding period.</div>
        </div>
        """, unsafe_allow_html=True)

    # =====================================================================
    # SECTION 5: Final Executive Summary
    # =====================================================================
    st.markdown("""
    <div class="exec-rec-box">
        <div class="exec-rec-title">
            <span style="font-size: 1.5rem;">💡</span> Executive Recommendation
        </div>
        <div class="exec-rec-body">
            <p>The predictive model should not be viewed merely as a churn prediction system. <strong>Its true value lies in enabling proactive behavioural interventions.</strong></p>
            <p>Instead of waiting until investors withdraw funds, Groww can continuously monitor behavioural signals such as <em>portfolio refresh frequency, sell attempts, SIP pauses, and holding periods</em> to identify rising anxiety.</p>
            <p>These behavioural insights allow the platform to deliver personalized interventions that improve investor confidence, reduce panic-driven decisions, and strengthen long-term investor retention.</p>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # =====================================================================
    # FOOTER: From Insight to Action
    # =====================================================================
    st.markdown("""
    <div class="footer-container">
        <div class="footer-title">From Insight to Action</div>
        <div class="footer-flow">
            <span>Behavioral Signals</span>
            <span class="footer-arrow">➔</span>
            <span>ML Risk Score</span>
            <span class="footer-arrow">➔</span>
            <span>Persona Identification</span>
            <span class="footer-arrow">➔</span>
            <span>Personalized Intervention</span>
            <span class="footer-arrow">➔</span>
            <span>Improved Investor Retention</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    render()

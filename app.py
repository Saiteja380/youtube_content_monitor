import streamlit as st
import pandas as pd
import plotly.express as px
from trend_engine import get_trends_data, analyze_risk
import time

# --- 1. PRO UI CONFIGURATION ---
st.set_page_config(
    page_title="YouTube Safety Intelligence", 
    page_icon="🛡️", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS to hide default bulky headers and make it look cleaner
st.markdown("""
    <style>
    .block-container {padding-top: 2rem;}
    </style>
    """, unsafe_allow_html=True)

# --- 2. SIDEBAR CONTROLS ---
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # A. Multi-Topic Input
    st.subheader("1. Content Targets")
    topics_input = st.text_area(
        "Enter topics (comma-separated)", 
        value="Minecraft, Roblox, Fortnite",
        help="Example: Minecraft, Crypto, Elections"
    )
    topics_list = [x.strip() for x in topics_input.split(',')]
    
    # B. Region & Sensitivity
    st.subheader("2. Filters")
    region_options = {'🇺🇸 USA': 'US', '🇮🇳 India': 'IN', '🇬🇧 UK': 'GB', '🌍 Global': ''}
    region_name = st.selectbox("Select Region", list(region_options.keys()))
    region_code = region_options[region_name]
    
    st.subheader("3. Risk Sensitivity")
    # A slider to adjust how "strict" the AI is
    sensitivity = st.slider(
        "Strictness Level", 
        min_value=0.1, max_value=0.9, value=0.5,
        help="Higher values flag more content as 'Negative'."
    )
    
    st.divider()
    run_btn = st.button("🚀 Run Intelligence Scan", type="primary", use_container_width=True)
    st.caption(f"Monitoring: {len(topics_list)} topics")

# --- 3. MAIN DASHBOARD LOGIC ---
st.title("🛡️ YouTube Trust & Safety Intelligence")
st.markdown("Real-time threat detection for emerging content trends.")

if run_btn:
    all_data = []
    
    # Create a progress bar
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    # Loop through each topic
    for i, topic in enumerate(topics_list):
        status_text.text(f"📡 Scanning ecosystem for: {topic}...")
        
        # Fetch Data
        df = get_trends_data(topic, region_code)
        
        if not df.empty:
            df['source_topic'] = topic  # Tag the data so we know which topic it came from
            all_data.append(df)
            
        # Update progress
        progress_bar.progress((i + 1) / len(topics_list))
        time.sleep(1) # Small pause to be nice to Google API

    status_text.empty()
    progress_bar.empty()

    # Process results if we have data
    if all_data:
        # Combine all small dataframes into one big master dataframe
        master_df = pd.concat(all_data, ignore_index=True)
        
        # Analyze Risk using the user's sensitivity setting
        final_df = analyze_risk(master_df, strictness_level=sensitivity)
        
        # --- TABBED LAYOUT ---
        tab1, tab2, tab3 = st.tabs(["📊 Executive Dashboard", "📋 Raw Data inspector", "ℹ️ About"])
        
        with tab1:
            # -- Top Metrics --
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Trends Scanned", len(final_df))
            c2.metric("Toxic/Profane", len(final_df[final_df['risk_status'] == "🔴 Toxic/Profane"]), "Critical")
            c3.metric("Negative Sentiment", len(final_df[final_df['risk_status'] == "🟠 Negative Sentiment"]), "Warning")
            c4.metric("Safe Trends", len(final_df[final_df['risk_status'] == "🟢 Safe"]))
            
            st.divider()
            
            # -- Charts Area --
            col_chart1, col_chart2 = st.columns([2, 1])
            
            with col_chart1:
                st.subheader("🔥 High Velocity Trends (Risk Heatmap)")
                # Filter top 15 trends by volume
                top_trends = final_df.sort_values(by='value', ascending=False).head(15)
                
                fig = px.bar(
                    top_trends, 
                    x='value', y='query', color='risk_status',
                    orientation='h',
                    color_discrete_map={
                        "🟢 Safe": "#00CC96", 
                        "🟠 Negative Sentiment": "#FFA15A", 
                        "🔴 Toxic/Profane": "#EF553B"
                    },
                    hover_data=['source_topic', 'sentiment_score']
                )
                fig.update_layout(yaxis=dict(autorange="reversed"), height=400)
                st.plotly_chart(fig, use_container_width=True)
                
            with col_chart2:
                st.subheader("🚨 Risk Distribution")
                pie_fig = px.pie(final_df, names='risk_status', hole=0.4, 
                                 color='risk_status',
                                 color_discrete_map={
                                    "🟢 Safe": "#00CC96", 
                                    "🟠 Negative Sentiment": "#FFA15A", 
                                    "🔴 Toxic/Profane": "#EF553B"
                                 })
                st.plotly_chart(pie_fig, use_container_width=True)

        with tab2:
            st.markdown("### 🔍 Interactive Data Explorer")
            st.caption("Sort, filter, and search through the live dataset.")
            
            # Interactive Table with visual enhancements
            st.data_editor(
                final_df,
                column_config={
                    "risk_status": st.column_config.SelectboxColumn(
                        "Risk Level",
                        help="The AI-assessed risk category",
                        width="medium",
                        options=["🟢 Safe", "🟠 Negative Sentiment", "🔴 Toxic/Profane"],
                    ),
                    "sentiment_score": st.column_config.ProgressColumn(
                        "Sentiment",
                        help="Polarity score from -1 (Negative) to +1 (Positive)",
                        format="%.2f",
                        min_value=-1,
                        max_value=1,
                    ),
                    "value": st.column_config.NumberColumn(
                        "Search Volume",
                        format="%d %%" # Shows as percentage increase
                    )
                },
                hide_index=True,
                use_container_width=True,
                height=600
            )

        with tab3:
            st.markdown("""
            **Methodology**
            1. **Extraction:** Real-time data fetched via Google Trends API based on user-defined inputs.
            2. **NLP Analysis:** `TextBlob` calculates polarity; `better_profanity` scans for hate speech/toxic terms.
            3. **Scoring:** Dynamic thresholds adjusted by the 'Strictness Level' slider.
            """)
            
    else:
        st.error("No data found. Try broader topics or a different region.")

else:
    # Empty State (What shows when you first load the page)
    st.info("👈 Add your topics in the sidebar and click **'Run Intelligence Scan'** to begin.")
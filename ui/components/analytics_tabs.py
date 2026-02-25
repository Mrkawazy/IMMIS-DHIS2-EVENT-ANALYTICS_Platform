import streamlit as st
import pandas as pd
from models.immis_analytics import IMMISAnalyticsEngine
from utils.llm_interface import LLMQueryInterface
from utils.helpers import aggregate_t9_data, display_t9_form, convert_df_to_csv, convert_df_to_excel, convert_df_to_json, get_tableau_connection_string, get_powerbi_connection_string
from datetime import datetime

def render_immis_analytics_tab(cleaned_df):
    st.header("📊 IMMIS Chapter 6 Analytics")
    
    if cleaned_df.empty:
        st.info("No data available")
        return
    
    st.success(f"✅ Using cleaned dataset with {len(cleaned_df)} records")
    
    with st.expander("⚙️ Analytics Configuration", expanded=True):
        col1, col2 = st.columns(2)
        
        with col1:
            diagnosis_field = st.selectbox(
                "Select Diagnosis/ICD Field",
                options=['None'] + cleaned_df.columns.tolist(),
                key='immis_diagnosis'
            )
            
            age_group_field = st.selectbox(
                "Select Age Group Field (Optional)",
                options=['None'] + cleaned_df.columns.tolist(),
                key='immis_age_group'
            )
            
            outcome_field = st.selectbox(
                "Select Outcome Field (for mortality)",
                options=['None'] + cleaned_df.columns.tolist(),
                key='immis_outcome'
            )
        
        with col2:
            admission_field = st.selectbox(
                "Select Admission Date Field (for LOS)",
                options=['None'] + cleaned_df.columns.tolist(),
                key='immis_admission'
            )
            
            discharge_field = st.selectbox(
                "Select Discharge Date Field (for LOS)",
                options=['None'] + cleaned_df.columns.tolist(),
                key='immis_discharge'
            )
            
            los_field = st.selectbox(
                "Select Length of Stay Field (if available)",
                options=['None'] + cleaned_df.columns.tolist(),
                key='immis_los'
            )
        
        if st.button("📊 Generate IMMIS Report", type="primary", use_container_width=True):
            if diagnosis_field == 'None':
                st.error("Please select a diagnosis field")
                return
            
            with st.spinner("Generating IMMIS report..."):
                engine = IMMISAnalyticsEngine(
                    df=cleaned_df,
                    diagnosis_field=diagnosis_field,
                    age_group_field=age_group_field if age_group_field != 'None' else None,
                    outcome_field=outcome_field if outcome_field != 'None' else None,
                    los_field=los_field if los_field != 'None' else None,
                    admission_field=admission_field if admission_field != 'None' else None,
                    discharge_field=discharge_field if discharge_field != 'None' else None
                )
                
                report = engine.generate_immis_report()
                st.session_state.immis_report = report
                
                figs = engine.create_immis_visualizations(report)
                st.session_state.immis_figs = figs
                
                st.success("✅ IMMIS report generated successfully!")
    
    if st.session_state.get('immis_report'):
        report = st.session_state.immis_report
        figs = st.session_state.get('immis_figs', {})
        
        st.subheader("📈 Summary Statistics")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Cases", f"{report['summary']['total_cases']:,}")
        with col2:
            st.metric("Total Deaths", f"{report['summary']['total_deaths']:,}")
        with col3:
            mortality_rate = (report['summary']['total_deaths'] / max(report['summary']['total_cases'], 1) * 100)
            st.metric("Mortality Rate", f"{mortality_rate:.1f}%")
        with col4:
            st.metric("Avg LOS", f"{report['summary']['avg_los']:.1f} days")
        
        tab1, tab2, tab3, tab4 = st.tabs([
            "📋 Morbidity Tables", 
            "⚰️ Mortality Tables", 
            "📊 Visualizations",
            "⏱️ Length of Stay"
        ])
        
        with tab1:
            st.subheader("Top Diseases by Age Group")
            for age_group, df in report['top_diseases'].items():
                if df is not None and not df.empty:
                    with st.expander(f"📊 {age_group}", expanded=True):
                        st.dataframe(df, use_container_width=True)
                        csv = convert_df_to_csv(df)
                        st.download_button(
                            f"Download {age_group} Data",
                            csv,
                            f"top_diseases_{age_group.replace(' ', '_')}.csv",
                            "text/csv"
                        )
        
        with tab2:
            if 'top_mortality' in report:
                st.subheader("Top Causes of Mortality by Age Group")
                for age_group, df in report['top_mortality'].items():
                    if df is not None and not df.empty:
                        with st.expander(f"⚰️ {age_group}", expanded=True):
                            st.dataframe(df, use_container_width=True)
                            csv = convert_df_to_csv(df)
                            st.download_button(
                                f"Download {age_group} Mortality",
                                csv,
                                f"top_mortality_{age_group.replace(' ', '_')}.csv",
                                "text/csv"
                            )
        
        with tab3:
            st.subheader("IMMIS Chapter 6 Visualizations")
            fig_order = ['fig_6_1', 'fig_6_2', 'fig_6_3', 'fig_6_4', 
                        'fig_6_5', 'fig_6_6', 'fig_6_7', 'fig_6_8', 'fig_6_9']
            
            for fig_name in fig_order:
                if fig_name in figs:
                    st.plotly_chart(figs[fig_name], use_container_width=True)
        
        with tab4:
            if report.get('longest_stay') is not None and not report['longest_stay'].empty:
                st.subheader("Top Causes of Longest Hospital Stay")
                st.dataframe(report['longest_stay'], use_container_width=True)

def render_llm_query_tab(cleaned_df):
    st.header("🤖 AI Health Analytics Assistant")
    
    if cleaned_df.empty:
        st.info("No data available")
        return
    
    if 'llm_interface' not in st.session_state:
        st.session_state.llm_interface = LLMQueryInterface(
            api_key=st.session_state.openai_api_key if st.session_state.llm_api_configured else None
        )
        
        if st.session_state.get('immis_report'):
            st.session_state.llm_interface.set_context(
                st.session_state.immis_report,
                st.session_state.immis_report['summary']
            )
    
    with st.expander("⚙️ LLM Configuration", expanded=False):
        col1, col2 = st.columns(2)
        
        with col1:
            use_openai = st.checkbox("Use OpenAI (requires API key)", value=False)
            if use_openai:
                api_key = st.text_input("OpenAI API Key", type="password")
                if api_key:
                    st.session_state.openai_api_key = api_key
                    st.session_state.llm_api_configured = True
                else:
                    st.warning("Please enter your OpenAI API key")
                    st.session_state.llm_api_configured = False
            else:
                st.session_state.llm_api_configured = False
                st.info("Using template-based responses")
    
    st.subheader("💬 Conversation")
    
    for message in st.session_state.llm_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    user_query = st.chat_input("Ask about the health data...")
    
    if user_query:
        st.session_state.llm_messages.append({"role": "user", "content": user_query})
        
        with st.chat_message("user"):
            st.markdown(user_query)
        
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = st.session_state.llm_interface.query(user_query)
                st.markdown(response)
        
        st.session_state.llm_messages.append({"role": "assistant", "content": response})
    
    with st.expander("💡 Suggested Questions"):
        st.markdown("""
        - What are the top diseases in under 1 year age group?
        - Show me the mortality rate and total deaths
        - Which conditions have the longest hospital stays?
        - Compare diseases between 1-4 years and 5+ years
        - What's the average length of stay?
        - Which conditions have the highest mortality?
        """)

def render_t9_tab(cleaned_df):
    st.header("🏥 T9 Inpatient Morbidity Form")
    
    if cleaned_df.empty:
        st.info("No data available")
        return
    
    st.success(f"✅ Using cleaned dataset with {len(cleaned_df)} records")
    
    available_columns = cleaned_df.columns.tolist()
    
    col1, col2, col3 = st.columns(3)
    with col1: 
        diagnosis_field = st.selectbox("Select Diagnosis/ICD-10 Field", options=available_columns, key='t9_diagnosis')
    with col2: 
        age_field = st.selectbox("Select Age Field (Years)", options=['None'] + available_columns, key='t9_age')
    with col3: 
        gender_field = st.selectbox("Select Gender Field", options=['None'] + available_columns, key='t9_gender')
    
    patient_days_field = st.selectbox("Select Patient Days Field", options=['None'] + available_columns, key='t9_days')
    
    if st.button("📊 Generate T9 Form", type="primary", use_container_width=True):
        with st.spinner("Aggregating data into T9 format..."):
            agg_df = cleaned_df.copy()
            if patient_days_field != 'None':
                agg_df = agg_df.rename(columns={patient_days_field: 'Patient days'})
            
            t9_result = aggregate_t9_data(
                agg_df, 
                diagnosis_field=diagnosis_field,
                age_field=age_field if age_field != 'None' else None,
                gender_field=gender_field if gender_field != 'None' else None
            )
            
            if t9_result is not None:
                st.session_state.t9_data = t9_result
                st.success("✅ T9 form generated successfully!")
            else:
                st.error("Failed to generate T9 form")
    
    if st.session_state.get('t9_data') is not None:
        st.markdown("---")
        display_t9_form(st.session_state.t9_data)

def render_download_tab(cleaned_df):
    st.header("📥 Download Cleaned Data")
    
    if cleaned_df.empty:
        st.info("No data available")
        return
    
    st.success(f"✅ Downloading cleaned dataset with {len(cleaned_df)} records")
    
    col1, col2, col3 = st.columns(3)
    with col1: 
        st.metric("Records", len(cleaned_df))
    with col2: 
        st.metric("Columns", len(cleaned_df.columns))
    with col3: 
        st.metric("Memory", f"{cleaned_df.memory_usage(deep=True).sum() / 1024:.1f} KB")
    
    st.subheader("Data Preview")
    st.dataframe(cleaned_df.head(100), use_container_width=True)
    
    st.subheader("Download Options")
    
    csv_data = convert_df_to_csv(cleaned_df)
    excel_data = convert_df_to_excel(cleaned_df)
    json_data = convert_df_to_json(cleaned_df)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.download_button(
            "📥 Download as CSV",
            csv_data,
            f"cleaned_data_{datetime.now():%Y%m%d_%H%M%S}.csv",
            "text/csv",
            use_container_width=True
        )
    
    with col2:
        st.download_button(
            "📥 Download as Excel",
            excel_data,
            f"cleaned_data_{datetime.now():%Y%m%d_%H%M%S}.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
    
    with col3:
        st.download_button(
            "📥 Download as JSON",
            json_data,
            f"cleaned_data_{datetime.now():%Y%m%d_%H%M%S}.json",
            "application/json",
            use_container_width=True
        )

def render_tableau_tab(cleaned_df):
    st.header("🔌 Tableau Connector")
    st.markdown(get_tableau_connection_string())
    
    if cleaned_df is not None and not cleaned_df.empty:
        st.subheader("Quick Export for Tableau")
        csv_data = convert_df_to_csv(cleaned_df)
        st.download_button(
            "📥 Download CSV for Tableau",
            csv_data,
            f"tableau_ready_{datetime.now():%Y%m%d_%H%M%S}.csv",
            "text/csv",
            use_container_width=True
        )

def render_powerbi_tab(cleaned_df):
    st.header("🔌 Power BI Connector")
    st.markdown(get_powerbi_connection_string())
    
    if cleaned_df is not None and not cleaned_df.empty:
        st.subheader("Quick Export for Power BI")
        csv_data = convert_df_to_csv(cleaned_df)
        st.download_button(
            "📥 Download CSV for Power BI",
            csv_data,
            f"powerbi_ready_{datetime.now():%Y%m%d_%H%M%S}.csv",
            "text/csv",
            use_container_width=True
        )

def render_disease_trends_tab(cleaned_df):
    st.header("📈 Disease Trends Analysis")
    
    if cleaned_df.empty:
        st.info("No data available")
        return
    
    st.success(f"✅ Using cleaned dataset with {len(cleaned_df)} records")
    st.info("Disease trends analysis will be implemented here")
import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Import session state initialization
from ui.session_state import initialize_session_state

# Import UI components
from ui.components.data_source import render_data_source_selection
from ui.components.upload_tab import render_upload_tab
from ui.components.extraction_tab import render_data_extraction_tab
from ui.components.data_quality_step import render_data_quality_step
from ui.components.analytics_tabs import (
    render_immis_analytics_tab,
    render_llm_query_tab,
    render_t9_tab,
    render_download_tab,
    render_tableau_tab,
    render_powerbi_tab,
    render_disease_trends_tab
)

# Import clients
from clients.dhis2_client import DHIS2Client

# Import utilities
from utils.helpers import load_programs_and_org_units, convert_df_to_csv, convert_df_to_excel, convert_df_to_json, safe_excel_export

def main():
    st.set_page_config(
        page_title="DHIS2 ICD Analytics Hub",
        page_icon="📊",
        layout="wide"
    )
    
    # Initialize session state
    initialize_session_state()
    
    st.title("📊 DHIS2 ICD Analytics Hub")
    st.markdown("---")
    
    # Sidebar
    with st.sidebar:
        st.header("🔐 Connection Settings")
        
        with st.expander("Advanced Options", expanded=False):
            timeout = st.slider("Timeout (seconds)", min_value=30, max_value=300, value=120, step=30)
            verify_ssl = st.checkbox("Verify SSL Certificate", value=True)
            auto_load_data = st.checkbox("Auto-load data after login", value=True)
            use_cors_proxy = st.checkbox("Use CORS Proxy (for development only)", value=False)
            debug_mode = st.checkbox("Debug Mode", value=False)
            api_version = st.text_input("API Version", value="40")
            st.session_state.api_version = api_version
            st.session_state.debug_mode = debug_mode
        
        if not st.session_state.authenticated:
            with st.form("auth_form"):
                st.markdown("**Select or enter your DHIS2 instance URL**")
                
                known_urls = [
                    "https://hmis.mohcc.org.zw/nhis",
                    "https://hmis.mohcc.org.zw/cbs",
                    "https://hmis.mohcc.org.zw/campaign",
                    "Custom URL..."
                ]
                
                url_selection = st.selectbox(
                    "Select DHIS2 Instance",
                    options=known_urls,
                    index=0
                )
                
                if url_selection == "Custom URL...":
                    base_url = st.text_input(
                        "Enter Custom DHIS2 URL",
                        placeholder="https://your-dhis2-instance.org"
                    )
                else:
                    base_url = url_selection
                    st.info(f"Selected: {base_url}")
                
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                
                if st.form_submit_button("🔌 Connect"):
                    if base_url and username and password:
                        with st.spinner("Connecting..."):
                            client = DHIS2Client(base_url, username, password, timeout, verify_ssl, use_cors_proxy)
                            success, message = client.test_connection()
                            
                            if success:
                                st.session_state.client = client
                                st.session_state.authenticated = True
                                st.session_state.base_url = base_url
                                st.success(f"✅ Connected to {base_url}!")
                                
                                if auto_load_data:
                                    load_programs_and_org_units()
                                
                                st.rerun()
                            else:
                                st.error(f"❌ Connection failed: {message}")
                    else:
                        st.error("Please fill in all fields")
        else:
            st.success(f"✅ Connected to {st.session_state.base_url}")
            st.caption(f"API Version: {st.session_state.api_version} | Timeout: {timeout}s")
            
            if st.button("🔌 Disconnect", use_container_width=True):
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.rerun()
            
            st.markdown("---")
            st.markdown("### 📊 Data Status")
            
            if st.session_state.get('programs'):
                st.caption(f"✅ Programs: {len(st.session_state.programs)}")
            else:
                st.caption("❌ Programs: Not loaded")
                
            if st.session_state.get('org_units_loaded'):
                st.caption(f"✅ Org units: Loaded")
            else:
                st.caption("❌ Org units: Not loaded")
            
            if st.button("🔄 Load Programs", use_container_width=True):
                with st.spinner("Loading programs..."):
                    programs = st.session_state.client.get_programs()
                    if programs:
                        st.session_state.programs = programs
                        st.success(f"✅ Loaded {len(programs)} programs")
                        st.rerun()
            
            if st.button("🔄 Load Org Units", use_container_width=True):
                with st.spinner("Loading organisation units..."):
                    orgs = st.session_state.client.get_org_units_fast()
                    if orgs:
                        st.session_state.org_unit_tree = orgs
                        st.session_state.org_units_loaded = True
                        st.success(f"✅ Org units loaded")
                        st.rerun()
    
    # Main content area - REORGANIZED FLOW
    if not st.session_state.authenticated and st.session_state.data_source != 'upload':
        # Step 0: Data Source Selection
        render_data_source_selection()

    elif st.session_state.data_df is None and not st.session_state.get('show_data_preview', False):
        # Step 1: Data Loading based on source
        if st.session_state.data_source == 'upload':
            render_upload_tab()
        else:
            render_data_extraction_tab()

    elif st.session_state.get('show_data_preview', False) and st.session_state.get('raw_fetched_data') is not None:
        # Step 2: Data Preview and Download
        import pandas as pd
        import plotly.express as px
        from datetime import datetime
        from utils.helpers import convert_df_to_csv, convert_df_to_excel, convert_df_to_json, safe_excel_export
        
        st.header("👁️ Step 2: Data Preview & Download")
        st.info("Review your fetched data below. You can download it in various formats or proceed to data quality checks.")
        
        df = st.session_state.raw_fetched_data
        
        # Check if df exists and is not empty
        if df is None or df.empty:
            st.error("No data available to preview")
            if st.button("◀️ Back to Extraction"):
                st.session_state.show_data_preview = False
                st.session_state.raw_fetched_data = None
                st.rerun()
        else:
            # Summary metrics
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Records", f"{len(df):,}")
            with col2:
                st.metric("Total Columns", len(df.columns))
            with col3:
                st.metric("Memory Usage", f"{df.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")
            with col4:
                # Count rows with any null values
                null_count = df.isnull().any(axis=1).sum()
                st.metric("Rows with Missing Data", f"{null_count:,}")
            
            # Add hierarchy info if available - BUT CHECK IF DF EXISTS FIRST
            if df is not None and not df.empty:
                if 'Province' in df.columns or 'District' in df.columns or 'Facility' in df.columns:
                    with st.expander("🏢 Organisation Unit Hierarchy Summary", expanded=False):
                        hierarchy_cols = []
                        col_a, col_b, col_c, col_d = st.columns(4)
                        
                        with col_a:
                            if 'Province' in df.columns:
                                province_count = df['Province'].nunique()
                                st.metric("Provinces", province_count)
                                hierarchy_cols.append('Province')
                        
                        with col_b:
                            if 'District' in df.columns:
                                district_count = df['District'].nunique()
                                st.metric("Districts", district_count)
                                hierarchy_cols.append('District')
                        
                        with col_c:
                            if 'Facility' in df.columns:
                                facility_count = df['Facility'].nunique()
                                st.metric("Facilities", facility_count)
                                hierarchy_cols.append('Facility')
                        
                        with col_d:
                            if 'Org Unit Level' in df.columns:
                                level_count = df['Org Unit Level'].nunique()
                                st.metric("Levels", level_count)
                                hierarchy_cols.append('Org Unit Level')
                        
                        # Show sample hierarchy if we have at least 2 hierarchy columns
                        if len(hierarchy_cols) >= 2:
                            st.write("**Sample Hierarchy:**")
                            sample_cols = [col for col in ['Province', 'District', 'Facility'] if col in df.columns]
                            if sample_cols:
                                hierarchy_sample = df[sample_cols].drop_duplicates().head(10)
                                st.dataframe(hierarchy_sample, use_container_width=True)
            
            # Data preview tabs
            preview_tab1, preview_tab2, preview_tab3 = st.tabs(["📋 Data Preview", "📊 Column Statistics", "📥 Download Options"])
            
            with preview_tab1:
                st.subheader("First 100 rows of fetched data")
                st.dataframe(df.head(100), use_container_width=True)
                
                # Show data types
                with st.expander("📊 Column Data Types"):
                    dtypes_df = pd.DataFrame({
                        'Column': df.columns,
                        'Data Type': df.dtypes.astype(str),
                        'Non-Null Count': df.count().values,
                        'Null Count': df.isnull().sum().values
                    })
                    st.dataframe(dtypes_df, use_container_width=True)
            
            with preview_tab2:
                st.subheader("Column Statistics")
                
                # Select column for statistics
                if len(df.columns) > 0:
                    selected_col = st.selectbox("Select a column to view statistics", options=df.columns)
                    
                    if selected_col:
                        col_data = df[selected_col]
                        
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.markdown(f"**Basic Info for '{selected_col}'**")
                            st.write(f"• Data Type: {col_data.dtype}")
                            st.write(f"• Unique Values: {col_data.nunique()}")
                            st.write(f"• Missing Values: {col_data.isnull().sum()} ({col_data.isnull().sum()/len(df)*100:.1f}%)")
                            
                            if col_data.dtype in ['int64', 'float64']:
                                st.write(f"• Min Value: {col_data.min()}")
                                st.write(f"• Max Value: {col_data.max()}")
                                st.write(f"• Mean Value: {col_data.mean():.2f}")
                                st.write(f"• Median Value: {col_data.median():.2f}")
                            else:
                                st.write(f"• Most Common: {col_data.mode().iloc[0] if not col_data.mode().empty else 'N/A'}")
                                st.write(f"• Frequency: {col_data.value_counts().iloc[0] if not col_data.value_counts().empty else 'N/A'}")
                        
                        with col2:
                            if col_data.dtype in ['int64', 'float64']:
                                st.markdown(f"**Distribution of '{selected_col}'**")
                                fig_data = col_data.dropna()
                                if len(fig_data) > 0:
                                    fig = px.histogram(fig_data, x=selected_col, nbins=30, title=f"Distribution of {selected_col}")
                                    st.plotly_chart(fig, use_container_width=True)
                            else:
                                st.markdown(f"**Top 10 Values in '{selected_col}'**")
                                value_counts = col_data.value_counts().head(10)
                                st.dataframe(value_counts.reset_index().rename(columns={'index': 'Value', selected_col: 'Count'}))
                else:
                    st.warning("No columns available for statistics")
            
            with preview_tab3:
                st.subheader("Download Data")
                
                csv_data = convert_df_to_csv(df)
                excel_data = safe_excel_export(df)  # Using safe export function
                json_data = convert_df_to_json(df)
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.download_button(
                        "📥 Download as CSV",
                        csv_data,
                        f"dhis2_data_{datetime.now():%Y%m%d_%H%M%S}.csv",
                        "text/csv",
                        use_container_width=True
                    )
                
                with col2:
                    st.download_button(
                        "📥 Download as Excel",
                        excel_data,
                        f"dhis2_data_{datetime.now():%Y%m%d_%H%M%S}.xlsx",
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                
                with col3:
                    st.download_button(
                        "📥 Download as JSON",
                        json_data,
                        f"dhis2_data_{datetime.now():%Y%m%d_%H%M%S}.json",
                        "application/json",
                        use_container_width=True
                    )
                
                st.markdown("---")
                st.subheader("Sample Download")
                st.dataframe(df.head(5), use_container_width=True)
            
            # Navigation buttons
            st.markdown("---")
            col1, col2, col3 = st.columns([1, 1, 1])
            
            with col1:
                if st.button("◀️ Back to Extraction", use_container_width=True):
                    st.session_state.show_data_preview = False
                    st.session_state.raw_fetched_data = None
                    st.rerun()
            
            with col2:
                if st.button("✅ Accept Data & Continue to Quality Checks", type="primary", use_container_width=True):
                    st.session_state.data_df = st.session_state.raw_fetched_data
                    st.session_state.data_quality_passed = False
                    st.session_state.show_data_preview = False
                    st.success("✅ Data accepted! Proceeding to data quality checks...")
                    st.rerun()
            
            with col3:
                if st.button("🔄 Fetch New Data", use_container_width=True):
                    st.session_state.show_data_preview = False
                    st.session_state.raw_fetched_data = None
                    st.rerun()

    elif not st.session_state.data_quality_passed:
        # Step 3: DATA QUALITY - Runs immediately after loading
        render_data_quality_step()

    else:
        # Step 4: ANALYTICS - Only shown after data quality passes
        st.success("✅ Data quality check passed! Ready for analytics.")
        
        # Show data quality summary
        if st.session_state.get('data_quality_report'):
            with st.expander("📋 Data Quality Summary"):
                report = st.session_state.data_quality_report
                st.metric("Issues Found", report['issue_count'])
                if not report['issues_df'].empty:
                    st.dataframe(report['issues_df'], use_container_width=True)
        
        # Analytics Tabs
        tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
            "📊 IMMIS Chapter 6",
            "🤖 LLM Query",
            "🏥 T9 Form",
            "📈 Disease Trends",
            "📥 Download",
            "🔌 Tableau",
            "🔌 Power BI"
        ])
        
        with tab1:
            render_immis_analytics_tab(st.session_state.cleaned_data_df)
        
        with tab2:
            render_llm_query_tab(st.session_state.cleaned_data_df)
        
        with tab3:
            render_t9_tab(st.session_state.cleaned_data_df)
        
        with tab4:
            render_disease_trends_tab(st.session_state.cleaned_data_df)
        
        with tab5:
            render_download_tab(st.session_state.cleaned_data_df)
        
        with tab6:
            render_tableau_tab(st.session_state.cleaned_data_df)
        
        with tab7:
            render_powerbi_tab(st.session_state.cleaned_data_df)
    
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center'>
        <p>DHIS2 ICD Analytics Hub | Data Quality First Approach | IMMIS Chapter 6 Compliant</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
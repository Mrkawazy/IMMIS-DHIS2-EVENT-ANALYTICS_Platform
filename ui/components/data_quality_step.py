import streamlit as st
import pandas as pd
from models.data_quality_engine import DataQualityEngine

def render_data_quality_step():
    """This runs AFTER data is loaded but BEFORE analytics tabs"""
    st.header("🔍 STEP 1: Data Quality Assessment")
    st.info("Checking data quality before proceeding to analytics...")
    
    if st.session_state.data_df is None or st.session_state.data_df.empty:
        st.error("No data loaded. Please load data first.")
        return False
    
    # Initialize data quality engine
    dq_engine = DataQualityEngine()
    
    # Run quality checks
    with st.spinner("Running comprehensive data quality checks..."):
        quality_results = dq_engine.run_quality_checks(st.session_state.data_df)
        st.session_state.data_quality_report = quality_results
    
    # Display summary
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Records", len(st.session_state.data_df))
    with col2:
        st.metric("Issues Found", quality_results['issue_count'])
    with col3:
        status = "✅ Passed" if not quality_results['has_issues'] else "⚠️ Issues Detected"
        st.metric("Status", status)
    
    # Show issues if any
    if quality_results['has_issues'] and not quality_results['issues_df'].empty:
        st.warning(f"⚠️ Found {quality_results['issue_count']} data quality issues")
        
        st.subheader("📋 Quality Issues Summary")
        st.dataframe(quality_results['issues_df'], use_container_width=True)
        
        # Show recommendations
        if quality_results['recommendations']:
            st.subheader("💡 Recommendations")
            for rec in quality_results['recommendations']:
                st.markdown(f"- {rec}")
        
        # Correction options
        st.subheader("🛠️ Correction Options")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("✨ Auto-Correct Issues", use_container_width=True):
                with st.spinner("Applying automatic corrections..."):
                    corrected_df, corrections = dq_engine.auto_correct_data(
                        st.session_state.data_df, quality_results
                    )
                    st.session_state.cleaned_data_df = corrected_df
                    
                    if corrections:
                        st.success("✅ Auto-corrections applied:")
                        for corr in corrections:
                            st.info(f"- {corr}")
                    
                    st.session_state.data_quality_passed = True
                    st.rerun()
        
        with col2:
            # Allow manual correction upload
            correction_file = st.file_uploader(
                "Upload Corrected Data (CSV)",
                type=['csv'],
                key="correction_upload"
            )
            
            if correction_file is not None:
                try:
                    corrected_df = pd.read_csv(correction_file)
                    st.session_state.cleaned_data_df = corrected_df
                    st.session_state.data_quality_passed = True
                    st.success("✅ Corrected data loaded! Proceeding to analytics...")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error loading corrected file: {str(e)}")
    
    else:
        st.success("✅ No data quality issues found! Data is ready for analytics.")
        st.session_state.cleaned_data_df = st.session_state.data_df
        st.session_state.data_quality_passed = True
        
        if st.button("📊 Proceed to Analytics", type="primary", use_container_width=True):
            st.rerun()
    
    return st.session_state.data_quality_passed
import streamlit as st
import pandas as pd
from models.icd_classifier import detect_icd_version_from_data

def validate_immis_data(df):
    """Validate if uploaded file contains IMMIS data with ICD codes"""
    validation_results = {
        'is_valid': False,
        'has_icd_codes': False,
        'has_demographics': False,
        'has_dates': False,
        'has_outcomes': False,
        'icd_version': None,
        'diagnosis_field': None,
        'message': '',
        'details': {}
    }
    
    icd_keywords = ['diagnosis', 'icd', 'code', 'cause', 'condition', 'disease']
    potential_icd_fields = []
    
    for col in df.columns:
        col_lower = col.lower()
        if any(keyword in col_lower for keyword in icd_keywords):
            potential_icd_fields.append(col)
    
    if potential_icd_fields:
        validation_results['has_icd_codes'] = True
        validation_results['diagnosis_field'] = potential_icd_fields[0]
        validation_results['icd_version'] = detect_icd_version_from_data(df, potential_icd_fields[0])
    
    demo_keywords = ['age', 'gender', 'sex', 'dob', 'birth']
    demo_fields = [col for col in df.columns if any(k in col.lower() for k in demo_keywords)]
    if demo_fields:
        validation_results['has_demographics'] = True
        validation_results['details']['demographic_fields'] = demo_fields
    
    date_keywords = ['date', 'admission', 'discharge', 'visit', 'encounter']
    date_fields = [col for col in df.columns if any(k in col.lower() for k in date_keywords)]
    if date_fields:
        validation_results['has_dates'] = True
        validation_results['details']['date_fields'] = date_fields
    
    outcome_keywords = ['outcome', 'status', 'discharge', 'result', 'death', 'died']
    outcome_fields = [col for col in df.columns if any(k in col.lower() for k in outcome_keywords)]
    if outcome_fields:
        validation_results['has_outcomes'] = True
        validation_results['details']['outcome_fields'] = outcome_fields
    
    validation_results['is_valid'] = (
        validation_results['has_icd_codes'] and 
        (validation_results['has_demographics'] or validation_results['has_dates'])
    )
    
    if validation_results['is_valid']:
        validation_results['message'] = "✅ File validated successfully - Contains IMMIS data"
    else:
        validation_results['message'] = "❌ File does not appear to contain valid IMMIS data"
    
    return validation_results

def render_upload_tab():
    st.header("📤 Upload IMMIS Data")
    
    uploaded_file = st.file_uploader(
        "Choose a file",
        type=['csv', 'xlsx', 'xls'],
        help="Upload Excel or CSV file containing IMMIS data with ICD codes"
    )
    
    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            
            st.subheader("📋 Data Preview")
            st.dataframe(df.head(10), use_container_width=True)
            
            st.subheader("✅ Data Validation")
            validation_results = validate_immis_data(df)
            st.session_state.validation_results = validation_results
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Validation Status**")
                if validation_results['is_valid']:
                    st.success(validation_results['message'])
                else:
                    st.error(validation_results['message'])
                
                st.markdown("**ICD Codes**")
                if validation_results['has_icd_codes']:
                    st.success(f"✓ ICD codes found in column: {validation_results['diagnosis_field']}")
                    if validation_results['icd_version']:
                        st.info(f"Detected version: {validation_results['icd_version']}")
                else:
                    st.error("✗ No ICD code columns detected")
            
            with col2:
                st.markdown("**Data Components**")
                if validation_results['has_demographics']:
                    st.success("✓ Demographic fields present")
                else:
                    st.warning("⚠ No demographic fields detected")
                
                if validation_results['has_dates']:
                    st.success("✓ Date fields present")
                else:
                    st.warning("⚠ No date fields detected")
                
                if validation_results['has_outcomes']:
                    st.success("✓ Outcome fields present")
                else:
                    st.warning("⚠ No outcome fields detected")
            
            if validation_results['is_valid'] and st.button("📥 Load Data for Analysis", type="primary", use_container_width=True):
                st.session_state.uploaded_df = df
                st.session_state.data_df = df
                st.session_state.data_quality_passed = False
                st.success("✅ Data loaded successfully! Proceeding to Data Quality checks...")
                st.rerun()
                
        except Exception as e:
            st.error(f"Error reading file: {str(e)}")
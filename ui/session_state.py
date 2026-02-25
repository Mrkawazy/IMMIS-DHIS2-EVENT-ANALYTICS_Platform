import streamlit as st

def initialize_session_state():
    """Initialize all session state variables"""
    
    session_defaults = {
        'authenticated': False,
        'base_url': '',
        'client': None,
        'programs': [],
        'program_stages': {},
        'data_elements': {},
        'id_to_name': {},
        'org_unit_tree': [],
        'selected_org_units': [],
        'org_unit_map': {},
        'org_unit_hierarchy': {},
        'data_df': None,
        'raw_fetched_data': None,  # New: Raw data before preview
        'show_data_preview': False,  # New: Show preview step
        'cleaned_data_df': None,
        'uploaded_df': None,
        'data_source': None,
        'last_refresh': None,
        'org_units_loaded': False,
        'program_types': {},
        'debug_mode': False,
        'api_version': '40',
        'filters': {},
        'filter_values': {},
        't9_data': None,
        'diagnosis_mapping': {},
        'data_quality_report': None,
        'quality_issues_df': None,
        'excluded_records': set(),
        'corrected_records': {},
        'icd10_mapping': {},
        'icd11_mapping': {},
        'reviewed_ill_defined': [],
        'selected_exclusions': [],
        'custom_garbage_codes': {},
        'normalization_log': [],
        'org_unit_cache': {},
        'data_cache': {},
        'last_fetch_params': None,
        'org_unit_levels': {},
        'patient_identifier_fields': [],
        'analytics_dashboard': None,
        'nlp_summary': None,
        'openai_api_key': None,
        'age_processed_df': None,
        'age_normalization_log': [],
        'selected_program_id': None,
        'selected_program_type': None,
        'trends_results': None,
        'icd_version': 'ICD-10',
        'validation_results': None,
        'llm_messages': [],
        'llm_api_configured': False,
        'immis_report': None,
        'immis_figs': {},
        'data_quality_passed': False
    }
    
    for key, default_value in session_defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default_value
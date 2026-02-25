import streamlit as st
import pandas as pd
import io
import re
from datetime import datetime

def convert_df_to_csv(df):
    """Convert DataFrame to CSV"""
    return df.to_csv(index=False).encode('utf-8')

def convert_df_to_excel(df):
    """Convert DataFrame to Excel with fallback options"""
    output = io.BytesIO()
    
    # Try different Excel engines
    engines = ['openpyxl', 'xlsxwriter']
    
    for engine in engines:
        try:
            with pd.ExcelWriter(output, engine=engine) as writer:
                df.to_excel(writer, index=False, sheet_name='Data')
            return output.getvalue()
        except ImportError:
            continue
        except Exception as e:
            if engine == engines[-1]:  # Last engine
                st.warning(f"Excel export failed with {engine}: {str(e)}")
            continue
    
    # If all engines fail, return CSV as fallback
    st.warning("Excel export failed. Returning CSV instead.")
    return convert_df_to_csv(df)

def safe_excel_export(df):
    """Safely export DataFrame to Excel with multiple fallback options"""
    try:
        return convert_df_to_excel(df)
    except Exception as e:
        st.error(f"Excel export error: {str(e)}")
        # Return CSV as fallback
        return convert_df_to_csv(df)

def convert_df_to_json(df):
    """Convert DataFrame to JSON"""
    return df.to_json(orient='records', indent=2).encode('utf-8')

def get_tableau_connection_string():
    return """
    ### 🔌 Tableau Connection Instructions
    
    #### Method 1: Direct CSV Import (Recommended)
    1. Download your data as CSV from the Download tab
    2. In Tableau Desktop, go to **Data > New Data Source > Text File**
    3. Select your downloaded CSV file
    4. Tableau will automatically detect the schema
    5. Start creating visualizations
    """

def get_powerbi_connection_string():
    return """
    ### 🔌 Power BI Connection Instructions
    
    #### Method 1: CSV Import
    1. Download your data as CSV from the Download tab
    2. In Power BI Desktop, go to **Home > Get Data > Text/CSV**
    3. Select your downloaded CSV file
    4. Review the data preview and click **Load**
    """

def clear_data_states(exclude_auth=True):
    keys_to_clear = ['programs', 'program_stages', 'data_elements', 'id_to_name', 'org_unit_tree',
                    'selected_org_units', 'org_unit_map', 'org_unit_hierarchy', 'data_df', 
                    'raw_fetched_data', 'show_data_preview', 'cleaned_data_df', 'uploaded_df', 
                    'data_source', 'org_units_loaded', 'program_types', 'filters', 'filter_values', 
                    't9_data', 'diagnosis_mapping', 'data_quality_report', 'quality_issues_df', 
                    'excluded_records', 'corrected_records', 'icd10_mapping', 'icd11_mapping', 
                    'reviewed_ill_defined', 'selected_exclusions', 'custom_garbage_codes', 
                    'normalization_log', 'patient_identifier_fields', 'analytics_dashboard', 
                    'nlp_summary', 'age_processed_df', 'age_normalization_log', 'selected_program_id', 
                    'selected_program_type', 'trends_results', 'icd_version', 'validation_results', 
                    'llm_messages', 'immis_report', 'immis_figs', 'data_quality_passed']
    for key in keys_to_clear:
        if key in st.session_state and not (exclude_auth and key in ['authenticated', 'client', 'base_url', 'api_version']):
            if isinstance(st.session_state[key], list):
                st.session_state[key] = []
            elif isinstance(st.session_state[key], dict):
                st.session_state[key] = {}
            elif isinstance(st.session_state[key], set):
                st.session_state[key] = set()
            else:
                st.session_state[key] = False if key == 'org_units_loaded' else None

def is_inpatient_program(program_id):
    if not program_id or program_id not in st.session_state.program_types:
        return False
    
    program_name = ""
    for p in st.session_state.programs:
        if p['id'] == program_id:
            program_name = p['displayName'].lower()
            break
    
    inpatient_keywords = ['inpatient', 'morbidity', 'mortality', 'hospital', 'admission', 'discharge', 'death', 'mater', 'paed']
    is_inpatient = any(keyword in program_name for keyword in inpatient_keywords)
    
    return is_inpatient

def load_programs_and_org_units():
    success = True
    if not st.session_state.get('programs'):
        with st.spinner("Loading programs..."):
            programs = st.session_state.client.get_programs()
            if programs:
                st.session_state.programs = programs
                event_count = sum(1 for p in programs if st.session_state.program_types.get(p['id'], 'UNKNOWN') != 'WITH_REGISTRATION')
                tracker_count = sum(1 for p in programs if st.session_state.program_types.get(p['id'], 'UNKNOWN') == 'WITH_REGISTRATION')
                st.success(f"✅ Loaded {len(programs)} programs ({event_count} event, {tracker_count} tracker)")
            else:
                st.warning("⚠️ No programs found")
                success = False
    
    if not st.session_state.get('org_units_loaded'):
        with st.spinner("Loading organisation units..."):
            orgs = st.session_state.client.get_org_units_fast()
            if orgs:
                st.session_state.org_unit_tree = orgs
                st.session_state.org_units_loaded = True
                st.success(f"✅ Org units loaded")
            else:
                st.warning("⚠️ No organisation units found")
                success = False
    return success

def build_org_unit_tree_widget(org_units, selected_ids=None, level=0):
    """
    Build organisation unit tree widget with all expanders collapsed by default
    """
    import streamlit as st
    
    if selected_ids is None:
        selected_ids = set(st.session_state.get('selected_org_units', []))
    
    selected = []
    
    # Track expander state - initialize all to False (collapsed) if not set
    expander_state_key = f"expander_state_{level}"
    if expander_state_key not in st.session_state:
        st.session_state[expander_state_key] = {}
    
    for ou in org_units:
        ou_key = f"ou_{ou['id']}_{level}"
        has_children = ou.get('children') and len(ou.get('children', [])) > 0
        
        if has_children:
            # Default to False (collapsed) if not explicitly set
            default_expanded = st.session_state[expander_state_key].get(ou['id'], False)
            
            # Create expander with current state
            with st.expander(f"📁 {ou['displayName']}", expanded=default_expanded):
                # When expander is opened, update state
                if not default_expanded:
                    st.session_state[expander_state_key][ou['id']] = True
                
                is_selected = ou['id'] in selected_ids
                col1, col2 = st.columns([0.1, 0.9])
                with col1:
                    if st.checkbox("", value=is_selected, key=f"cb_parent_{ou_key}"):
                        if ou['id'] not in selected:
                            selected.append(ou['id'])
                            st.session_state.org_unit_map[ou['id']] = ou['displayName']
                            selected_ids.add(ou['id'])
                    else:
                        if ou['id'] in selected_ids:
                            selected_ids.remove(ou['id'])
                with col2:
                    st.write(f"**{ou['displayName']}**")
                
                if ou.get('children'):
                    child_selected = build_org_unit_tree_widget(ou['children'], selected_ids, level + 1)
                    selected.extend(child_selected)
        else:
            is_selected = ou['id'] in selected_ids
            col1, col2 = st.columns([0.1, 0.9])
            with col1:
                if st.checkbox("", value=is_selected, key=f"cb_leaf_{ou_key}"):
                    if ou['id'] not in selected:
                        selected.append(ou['id'])
                        st.session_state.org_unit_map[ou['id']] = ou['displayName']
                        selected_ids.add(ou['id'])
                else:
                    if ou['id'] in selected_ids:
                        selected_ids.remove(ou['id'])
            with col2:
                st.write(f"📍 {ou['displayName']}")
    
    return selected

def map_diagnosis_to_t9_category(diagnosis_code):
    from config.settings import T9_DIAGNOSIS_CODES
    
    if pd.isna(diagnosis_code):
        return None, None
    code_str = str(diagnosis_code).strip()
    numeric_match = re.search(r'(\d+)', code_str)
    if numeric_match:
        code_num = int(numeric_match.group(1))
        if 1 <= code_num <= 139: return '001-139', 'Infectious and Parasitic Diseases'
        elif 140 <= code_num <= 239: return '140-239', 'Neoplasms'
        elif 240 <= code_num <= 279: return '240-279', 'Endocrine, Nutritional and Metabolic Diseases'
        elif 280 <= code_num <= 289: return '280-289', 'Diseases of Blood and Blood-forming Organs'
        elif 290 <= code_num <= 319: return '290-319', 'Mental Disorders'
        elif 320 <= code_num <= 389: return '320-389', 'Diseases of Nervous System and Sense Organs'
        elif 390 <= code_num <= 459: return '390-459', 'Diseases of Circulatory System'
        elif 460 <= code_num <= 519: return '460-519', 'Diseases of Respiratory System'
        elif 520 <= code_num <= 579: return '520-579', 'Diseases of Digestive System'
        elif 580 <= code_num <= 629: return '580-629', 'Diseases of Genitourinary System'
        elif 630 <= code_num <= 679: return '630-679', 'Pregnancy, Childbirth and Puerperium'
        elif 680 <= code_num <= 709: return '680-709', 'Diseases of Skin and Subcutaneous Tissue'
        elif 710 <= code_num <= 739: return '710-739', 'Diseases of Musculoskeletal System and Connective Tissue'
        elif 740 <= code_num <= 759: return '740-759', 'Congenital Anomalies'
        elif 760 <= code_num <= 779: return '760-779', 'Certain Conditions Originating in the Perinatal Period'
        elif 780 <= code_num <= 799: return '780-799', 'Symptoms, Signs and Ill-defined Conditions'
        elif 800 <= code_num <= 999: return '800-999', 'Injury and Poisoning'
    if code_str.upper().startswith('E'):
        return 'E800-E999', 'External Causes of Morbidity and Mortality'
    return '999', 'Other/Unspecified'

def aggregate_t9_data(df, diagnosis_field, age_field=None, gender_field=None):
    from config.settings import T9_DIAGNOSIS_CODES
    
    if df.empty:
        return None
    
    t9_data = []
    for code_range, description in T9_DIAGNOSIS_CODES.items():
        t9_data.append({
            'Disease/Condition': f"{code_range} - {description}",
            'Under 1 year - Male': 0, 'Under 1 year - Female': 0,
            '1-4 years - Male': 0, '1-4 years - Female': 0,
            '5 years and over - Male': 0, '5 years and over - Female': 0,
            'Patient days': 0
        })
    t9_data.append({
        'Disease/Condition': 'All other diseases',
        'Under 1 year - Male': 0, 'Under 1 year - Female': 0,
        '1-4 years - Male': 0, '1-4 years - Female': 0,
        '5 years and over - Male': 0, '5 years and over - Female': 0,
        'Patient days': 0
    })
    
    t9_df = pd.DataFrame(t9_data)
    
    for _, row in df.iterrows():
        diagnosis = row.get(diagnosis_field)
        if pd.isna(diagnosis):
            continue
        
        category, _ = map_diagnosis_to_t9_category(diagnosis)
        age_group, gender = '5 years and over', 'Male'
        
        if age_field and age_field in row and pd.notna(row[age_field]):
            try:
                age_years = float(row[age_field])
                age_group = 'Under 1 year' if age_years < 1 else '1-4 years' if age_years < 5 else '5 years and over'
            except:
                pass
        
        if gender_field and gender_field in row:
            gender_val = str(row[gender_field]).upper()
            gender = 'Female' if gender_val in ['F', 'FEMALE'] else 'Male'
        
        if category:
            for i, t9_row in enumerate(t9_df.to_dict('records')):
                if category in t9_row['Disease/Condition']:
                    col_name = f"{age_group} - {gender}"
                    t9_df.at[i, col_name] += 1
                    if 'Patient days' in row and pd.notna(row['Patient days']):
                        try:
                            t9_df.at[i, 'Patient days'] += float(row['Patient days'])
                        except:
                            pass
                    break
            else:
                for i, t9_row in enumerate(t9_df.to_dict('records')):
                    if t9_row['Disease/Condition'] == 'All other diseases':
                        col_name = f"{age_group} - {gender}"
                        t9_df.at[i, col_name] += 1
                        if 'Patient days' in row and pd.notna(row['Patient days']):
                            try:
                                t9_df.at[i, 'Patient days'] += float(row['Patient days'])
                            except:
                                pass
                        break
    return t9_df

def display_t9_form(t9_df):
    import streamlit as st
    
    if t9_df is None or t9_df.empty:
        st.warning("No T9 data available")
        return
    
    st.subheader("📋 Inpatient Morbidity and Mortality (T9 Form)")
    total_admissions = t9_df.iloc[:, 1:7].sum().sum()
    total_patient_days = t9_df['Patient days'].sum()
    
    col1, col2, col3 = st.columns(3)
    with col1: st.metric("Total Admissions", f"{total_admissions:,.0f}")
    with col2: st.metric("Total Patient Days", f"{total_patient_days:,.0f}")
    with col3: st.metric("Diagnosis Categories", len(t9_df[t9_df.iloc[:, 1:7].sum(axis=1) > 0]))
    
    st.dataframe(t9_df, use_container_width=True, height=600)
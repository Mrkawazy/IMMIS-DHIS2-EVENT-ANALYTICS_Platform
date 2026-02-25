import streamlit as st

def render_data_source_selection():
    st.header("📁 Data Source Selection")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🔌 Connect to DHIS2", use_container_width=True):
            st.session_state.data_source = 'dhis2'
            st.rerun()
    
    with col2:
        if st.button("📤 Upload IMMIS File", use_container_width=True):
            st.session_state.data_source = 'upload'
            st.rerun()
    
    if st.session_state.data_source:
        st.info(f"Current data source: **{st.session_state.data_source.upper()}**")
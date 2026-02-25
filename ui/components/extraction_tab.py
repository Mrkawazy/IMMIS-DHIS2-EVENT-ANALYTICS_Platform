import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from utils.helpers import is_inpatient_program, build_org_unit_tree_widget, load_programs_and_org_units

def render_filter_configuration(data_elements):
    """Render filter configuration UI for selected data elements"""
    st.subheader("🔍 Data Filters")
    st.caption("Configure filters to narrow down your data")
    
    filters = {}
    
    if not data_elements:
        st.info("No data elements available for filtering")
        return filters
    
    # Group data elements by type for better organization
    text_elements = []
    numeric_elements = []
    date_elements = []
    option_elements = []
    
    for name, element in data_elements.items():
        value_type = element.get('valueType', 'TEXT').upper()
        if value_type in ['TEXT', 'LONG_TEXT', 'STRING']:
            text_elements.append((name, element))
        elif value_type in ['NUMBER', 'INTEGER', 'INTEGER_POSITIVE', 'INTEGER_NEGATIVE', 'INTEGER_ZERO_OR_POSITIVE', 'UNITS']:
            numeric_elements.append((name, element))
        elif value_type in ['DATE', 'DATETIME', 'TIME']:
            date_elements.append((name, element))
        elif value_type in ['TRUE_ONLY', 'BOOLEAN']:
            option_elements.append((name, element))
    
    with st.expander("⚙️ Configure Filters", expanded=False):
        if not any([text_elements, numeric_elements, date_elements, option_elements]):
            st.info("No filterable elements available")
            return filters
            
        col1, col2 = st.columns(2)
        
        with col1:
            if text_elements:
                st.markdown("**📝 Text Filters**")
                for name, element in text_elements[:5]:  # Limit to first 5 to avoid UI clutter
                    filter_type = st.radio(
                        f"Filter for {name}",
                        options=["None", "Equals", "Contains", "Starts with"],
                        key=f"filter_type_{element['id']}",
                        horizontal=True
                    )
                    
                    if filter_type != "None":
                        filter_value = st.text_input(
                            f"Value for {name}",
                            key=f"filter_value_{element['id']}"
                        )
                        if filter_value and filter_value.strip():
                            if filter_type == "Equals":
                                filters[element['id']] = {"operator": "EQ", "value": filter_value.strip()}
                            elif filter_type == "Contains":
                                filters[element['id']] = {"operator": "LIKE", "value": f"%{filter_value.strip()}%"}
                            elif filter_type == "Starts with":
                                filters[element['id']] = {"operator": "LIKE", "value": f"{filter_value.strip()}%"}
            
            if numeric_elements:
                st.markdown("**🔢 Numeric Filters**")
                for name, element in numeric_elements[:5]:
                    filter_type = st.radio(
                        f"Filter for {name}",
                        options=["None", "Equals", "Greater than", "Less than", "Between"],
                        key=f"num_filter_type_{element['id']}",
                        horizontal=True
                    )
                    
                    if filter_type == "Equals":
                        value = st.number_input(
                            f"Value for {name}",
                            key=f"num_filter_value_{element['id']}",
                            step=1.0
                        )
                        if value is not None:
                            filters[element['id']] = {"operator": "EQ", "value": value}
                    
                    elif filter_type == "Greater than":
                        value = st.number_input(
                            f"Minimum value for {name}",
                            key=f"num_filter_min_{element['id']}",
                            step=1.0
                        )
                        if value is not None:
                            filters[element['id']] = {"operator": "GT", "value": value}
                    
                    elif filter_type == "Less than":
                        value = st.number_input(
                            f"Maximum value for {name}",
                            key=f"num_filter_max_{element['id']}",
                            step=1.0
                        )
                        if value is not None:
                            filters[element['id']] = {"operator": "LT", "value": value}
                    
                    elif filter_type == "Between":
                        col_a, col_b = st.columns(2)
                        with col_a:
                            min_val = st.number_input(
                                f"Min",
                                key=f"num_filter_between_min_{element['id']}",
                                step=1.0
                            )
                        with col_b:
                            max_val = st.number_input(
                                f"Max",
                                key=f"num_filter_between_max_{element['id']}",
                                step=1.0
                            )
                        if min_val is not None and max_val is not None and min_val <= max_val:
                            filters[element['id']] = {
                                "operator": "BETWEEN", 
                                "value": [min_val, max_val]
                            }
        
        with col2:
            if date_elements:
                st.markdown("**📅 Date Filters**")
                for name, element in date_elements[:5]:
                    filter_type = st.radio(
                        f"Filter for {name}",
                        options=["None", "Equals", "After", "Before", "Between"],
                        key=f"date_filter_type_{element['id']}",
                        horizontal=True
                    )
                    
                    if filter_type == "Equals":
                        date_val = st.date_input(
                            f"Date for {name}",
                            key=f"date_filter_value_{element['id']}"
                        )
                        if date_val:
                            filters[element['id']] = {
                                "operator": "EQ", 
                                "value": date_val.strftime("%Y-%m-%d")
                            }
                    
                    elif filter_type == "After":
                        date_val = st.date_input(
                            f"After date for {name}",
                            key=f"date_filter_after_{element['id']}"
                        )
                        if date_val:
                            filters[element['id']] = {
                                "operator": "GT", 
                                "value": date_val.strftime("%Y-%m-%d")
                            }
                    
                    elif filter_type == "Before":
                        date_val = st.date_input(
                            f"Before date for {name}",
                            key=f"date_filter_before_{element['id']}"
                        )
                        if date_val:
                            filters[element['id']] = {
                                "operator": "LT", 
                                "value": date_val.strftime("%Y-%m-%d")
                            }
                    
                    elif filter_type == "Between":
                        col_a, col_b = st.columns(2)
                        with col_a:
                            start_date = st.date_input(
                                f"Start",
                                key=f"date_filter_start_{element['id']}"
                            )
                        with col_b:
                            end_date = st.date_input(
                                f"End",
                                key=f"date_filter_end_{element['id']}"
                            )
                        if start_date and end_date and start_date <= end_date:
                            filters[element['id']] = {
                                "operator": "BETWEEN",
                                "value": [
                                    start_date.strftime("%Y-%m-%d"),
                                    end_date.strftime("%Y-%m-%d")
                                ]
                            }
            
            if option_elements:
                st.markdown("**✅ Option Filters**")
                for name, element in option_elements[:5]:
                    filter_value = st.checkbox(
                        f"Include only {name} = Yes",
                        key=f"option_filter_{element['id']}"
                    )
                    if filter_value:
                        filters[element['id']] = {"operator": "EQ", "value": "true"}
    
    return filters

def render_data_extraction_tab():
    st.header("📥 Data Extraction from DHIS2")
    
    if st.session_state.data_source != 'dhis2':
        st.info("Please select 'Connect to DHIS2' as your data source first.")
        return
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Refresh All Data", use_container_width=True):
            from utils.helpers import clear_data_states
            clear_data_states()
            st.rerun()
    with col2:
        if st.button("🗑️ Clear Selection", use_container_width=True):
            st.session_state.selected_org_units = []
            st.session_state.filters = {}
            st.session_state.filter_values = {}
            st.rerun()
    
    if not st.session_state.get('programs'):
        st.warning("Programs not loaded. Click 'Load Programs' in the sidebar.")
        if st.button("Load Programs Now"):
            with st.spinner("Loading programs..."):
                programs = st.session_state.client.get_programs()
                if programs:
                    st.session_state.programs = programs
                    st.success(f"✅ Loaded {len(programs)} programs")
                    st.rerun()
    
    if st.session_state.get('programs'):
        program_options = {}
        for p in st.session_state.programs:
            prog_type = st.session_state.program_types.get(p['id'], 'UNKNOWN')
            icon = "📊" if prog_type != 'WITH_REGISTRATION' else "👤"
            program_options[f"{icon} {p['displayName']}"] = p['id']
        
        selected_program_display = st.selectbox(
            "Select Program",
            options=list(program_options.keys()),
            key="program_select"
        )
        
        if selected_program_display:
            program_id = program_options[selected_program_display]
            st.session_state.selected_program_id = program_id
            st.session_state.selected_program_type = st.session_state.program_types.get(program_id, 'UNKNOWN')
            
            is_inpatient = is_inpatient_program(program_id)
            if is_inpatient:
                st.info("🏥 Inpatient program detected - All analytics features are available")
            else:
                st.info("📊 General program detected - Only download and connector features are available")
            
            stages = st.session_state.program_stages.get(program_id, [])
            
            if stages:
                stage_options = {s['displayName']: s['id'] for s in stages}
                selected_stage_display = st.selectbox(
                    "Select Program Stage",
                    options=list(stage_options.keys()),
                    key="stage_select"
                )
                stage_id = stage_options[selected_stage_display]
                
                if st.button("📋 Load Data Elements", use_container_width=True):
                    with st.spinner("Loading data elements..."):
                        all_data_elements = {}
                        stage_elements = st.session_state.client.get_data_elements_for_program(program_id)
                        if stage_elements: 
                            all_data_elements.update(stage_elements)
                        
                        prog_type = st.session_state.program_types.get(program_id, 'UNKNOWN')
                        if prog_type == 'WITH_REGISTRATION':
                            attributes = st.session_state.client.get_tracked_entity_attributes(program_id)
                            if attributes: 
                                all_data_elements.update(attributes)
                        
                        indicators = st.session_state.client.get_program_indicators(program_id)
                        if indicators: 
                            all_data_elements.update(indicators)
                        
                        if all_data_elements:
                            st.session_state.data_elements = all_data_elements
                            st.success(f"✅ Found {len(all_data_elements)} data elements")
                        else:
                            st.warning("No data elements found for this program")
            
            selected_dimension_ids = []
            selected_dims = []
            if st.session_state.get('data_elements'):
                de_options = list(st.session_state.data_elements.keys())
                if de_options:
                    selected_dims = st.multiselect(
                        "📊 Select Data Elements to include in query", 
                        options=de_options, 
                        key="data_element_select"
                    )
                    for name in selected_dims:
                        value = st.session_state.data_elements[name]
                        selected_dimension_ids.append(value.get('id', '') if isinstance(value, dict) else value)
                    
                    # Show filter configuration if data elements are selected
                    if selected_dims:
                        # Create a filtered dictionary of selected data elements
                        selected_elements = {
                            name: st.session_state.data_elements[name] 
                            for name in selected_dims
                        }
                        
                        # Render filter configuration
                        filters = render_filter_configuration(selected_elements)
                        st.session_state.filters = filters
                        
                        # Show active filters summary
                        if filters and st.session_state.client:
                            active_count = st.session_state.client.get_active_filter_count(filters)
                            if active_count > 0:
                                st.success(f"✅ {active_count} active filters configured")
                                with st.expander("🔍 Active Filters Summary"):
                                    for element_id, filter_config in filters.items():
                                        # Find the element name
                                        element_name = "Unknown"
                                        for name, elem in selected_elements.items():
                                            if elem['id'] == element_id:
                                                element_name = name
                                                break
                                        st.write(f"- **{element_name}**: {filter_config['operator']} {filter_config['value']}")
            
            st.subheader("📅 Date Range")
            date_preset = st.radio(
                "Quick select:",
                options=["Custom", "Last 30 days", "Last 90 days", "Last 365 days", "This year", "Last 2 years"],
                horizontal=True,
                key="date_preset_extract"
            )
            
            today = datetime.now()
            preset_dates = {
                "Last 30 days": (today - timedelta(days=30), today),
                "Last 90 days": (today - timedelta(days=90), today),
                "Last 365 days": (today - timedelta(days=365), today),
                "Last 2 years": (today - timedelta(days=730), today),
                "This year": (datetime(today.year, 1, 1), today),
                "Custom": (today - timedelta(days=365), today)
            }
            default_start, default_end = preset_dates.get(date_preset, (today - timedelta(days=365), today))
            
            col1, col2 = st.columns(2)
            with col1: 
                start_date = st.date_input("Start Date", value=default_start, key="start_date_extract")
            with col2: 
                end_date = st.date_input("End Date", value=default_end, key="end_date_extract")
            
            st.subheader("🏢 Organisation Units")
            if st.session_state.get('org_unit_tree'):
                if not st.session_state.get('org_units_loaded'):
                    if st.button("Load Organisation Units", use_container_width=True):
                        with st.spinner("Loading..."):
                            orgs = st.session_state.client.get_org_units_fast()
                            if orgs:
                                st.session_state.org_unit_tree = orgs
                                st.session_state.org_units_loaded = True
                                st.rerun()
                else:
                    col1, col2 = st.columns([2, 1])
                    with col1:
                        st.markdown("### Organisation Unit Hierarchy")
                        st.caption("Click 📁 to expand, check boxes to select")
                        
                        if st.button("Clear All", use_container_width=True):
                            st.session_state.selected_org_units = []
                            st.rerun()
                        
                        selected = build_org_unit_tree_widget(st.session_state.org_unit_tree)
                        if selected:
                            current = set(st.session_state.get('selected_org_units', []))
                            new = set(selected)
                            if current != new:
                                st.session_state.selected_org_units = list(new)
                                st.rerun()
                            
                            st.success(f"✅ {len(st.session_state.selected_org_units)} selected")
                    
                    with col2:
                        st.markdown("### Selected")
                        if st.session_state.get('selected_org_units'):
                            with st.container(height=300):
                                for ou_id in st.session_state.selected_org_units[:15]:
                                    name = st.session_state.org_unit_map.get(ou_id, ou_id)
                                    st.write(f"✅ {name}")
                                if len(st.session_state.selected_org_units) > 15:
                                    st.write(f"... and {len(st.session_state.selected_org_units) - 15} more")
            else:
                if st.button("Load Organisation Units", use_container_width=True):
                    with st.spinner("Loading..."):
                        orgs = st.session_state.client.get_org_units_fast()
                        if orgs:
                            st.session_state.org_unit_tree = orgs
                            st.session_state.org_units_loaded = True
                            st.rerun()
            
            if program_id and stage_id and st.session_state.get('selected_org_units'):
                st.markdown("---")
                
                # Add hierarchy option
                col1, col2 = st.columns([1, 1])
                with col1:
                    include_hierarchy = st.checkbox(
                        "🏢 Include Organisation Unit Hierarchy", 
                        value=True,
                        help="Add Province, District, and Facility columns to the output"
                    )
                
                # Summary of all selections
                with st.expander("📋 Query Summary", expanded=False):
                    st.write(f"**Program:** {selected_program_display}")
                    st.write(f"**Stage:** {selected_stage_display}")
                    st.write(f"**Date Range:** {start_date} to {end_date}")
                    st.write(f"**Org Units:** {len(st.session_state.selected_org_units)} selected")
                    st.write(f"**Include Hierarchy:** {'Yes' if include_hierarchy else 'No'}")
                    if selected_dims:
                        st.write(f"**Data Elements:** {len(selected_dims)} selected")
                    if st.session_state.get('filters') and st.session_state.client:
                        active_count = st.session_state.client.get_active_filter_count(st.session_state.filters)
                        st.write(f"**Active Filters:** {active_count}")
                
                # Add a test button to check data availability
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("🔍 Check Data Availability", use_container_width=True):
                        with st.spinner("Checking data availability..."):
                            start_str, end_str = start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")
                            
                            # Get count of events
                            count = st.session_state.client.get_event_count(
                                program_id=program_id,
                                stage_id=stage_id,
                                org_unit_ids=st.session_state.selected_org_units,
                                start_date=start_str,
                                end_date=end_str,
                                filters=st.session_state.get('filters', {})
                            )
                            
                            if count > 0:
                                st.success(f"✅ Found {count} events matching your criteria!")
                            else:
                                st.warning("⚠️ No events found matching your criteria. Try adjusting your filters or date range.")
                
                with col2:
                    if st.button("🚀 Fetch Data from DHIS2", type="primary", use_container_width=True):
                        with st.spinner("Fetching data with filters..."):
                            start_str, end_str = start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")
                            
                            fetch_params = {
                                'program_id': program_id,
                                'stage_id': stage_id,
                                'org_units': sorted(st.session_state.selected_org_units),
                                'start_date': start_str,
                                'end_date': end_str,
                                'dimensions': sorted(selected_dimension_ids) if selected_dimension_ids else None,
                                'filters': st.session_state.get('filters', {}),
                                'include_hierarchy': include_hierarchy
                            }
                            
                            if st.session_state.last_fetch_params != fetch_params:
                                st.session_state.data_cache = {}
                                st.session_state.last_fetch_params = fetch_params
                            
                            result = st.session_state.client.get_analytics_data(
                                program_id=program_id, 
                                stage_id=stage_id, 
                                org_unit_ids=st.session_state.selected_org_units,
                                start_date=start_str, 
                                end_date=end_str, 
                                selected_dimensions=selected_dimension_ids,
                                filters=st.session_state.get('filters', {}),
                                include_hierarchy=include_hierarchy  # Removed page_size parameter
                            )
                            
                            if result is not None:
                                if isinstance(result, pd.DataFrame):
                                    if not result.empty:
                                        st.session_state.raw_fetched_data = result
                                        st.session_state.show_data_preview = True
                                        
                                        # Show hierarchy info if included
                                        if include_hierarchy:
                                            hierarchy_cols = [col for col in result.columns if col in ['Province', 'District', 'Facility', 'Org Unit Level']]
                                            st.success(f"✅ Successfully fetched {len(result)} rows with hierarchy information ({', '.join(hierarchy_cols)})")
                                        else:
                                            st.success(f"✅ Successfully fetched {len(result)} rows!")
                                        st.rerun()
                                    else:
                                        st.warning("⚠️ Dataframe is empty. No data found with current criteria.")
                                else:
                                    st.error(f"❌ Unexpected result type: {type(result)}")
                            else:
                                st.error("❌ No data returned from DHIS2")
                                
                                with st.expander("🔍 Troubleshooting Information", expanded=True):
                                    st.markdown("""
                                    ### Possible Reasons:
                                    1. **No data exists** for the selected criteria
                                    2. **Wrong program stage** - Try selecting a different stage
                                    3. **Wrong date range** - Try expanding your date range
                                    4. **No events in selected org units** - Try selecting different org units
                                    5. **Permission issues** - Your user may not have access to this data
                                    6. **Program type mismatch** - Make sure you're using an event program, not tracker
                                    """)
                                    
                                    if st.session_state.get('debug_mode', False):
                                        st.subheader("Debug Information")
                                        st.json({
                                            'program_id': program_id,
                                            'stage_id': stage_id,
                                            'org_units': len(st.session_state.selected_org_units),
                                            'date_range': f"{start_str} to {end_str}",
                                            'dimensions': len(selected_dimension_ids) if selected_dimension_ids else 0,
                                            'filters': st.session_state.get('filters', {}),
                                            'include_hierarchy': include_hierarchy
                                        })
            else:
                if not st.session_state.get('selected_org_units'):
                    st.warning("Please select at least one organisation unit")
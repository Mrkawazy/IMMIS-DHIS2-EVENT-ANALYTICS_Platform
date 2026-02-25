import requests
import streamlit as st
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import urllib3
import ssl
import certifi
import os

# Disable SSL warnings if needed
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class DHIS2Client:
    def __init__(self, base_url, username, password, timeout=120, verify_ssl=True, use_proxy=False):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.verify_ssl = verify_ssl
        self.use_proxy = use_proxy
        
        # Fix SSL certificate path
        try:
            # Try to use certifi's certificate bundle
            self.ca_bundle_path = certifi.where()
            if not os.path.exists(self.ca_bundle_path):
                # Fallback to system certificates or disable verification
                self.ca_bundle_path = False
                self.verify_ssl = False
        except:
            self.ca_bundle_path = False
            self.verify_ssl = False
        
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3, 
            backoff_factor=1, 
            status_forcelist=[429, 500, 502, 503, 504]
        )
        adapter = HTTPAdapter(
            max_retries=retry_strategy, 
            pool_connections=10, 
            pool_maxsize=10
        )
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.session.auth = (username, password)
        self.session.headers.update({
            'Content-Type': 'application/json', 
            'Accept': 'application/json'
        })
    
    def _get_full_url(self, endpoint):
        """Construct full URL for API request"""
        if endpoint.startswith('/'):
            endpoint = endpoint[1:]
        
        if endpoint.startswith(f'api/{st.session_state.api_version}/'):
            original_url = f"{self.base_url}/{endpoint}"
        else:
            original_url = f"{self.base_url}/api/{st.session_state.api_version}/{endpoint}"
        
        return f"https://cors-anywhere.herokuapp.com/{original_url}" if self.use_proxy else original_url
    
    def _get_analytics_url(self, program_id):
        """Get analytics endpoint URL"""
        return f"analytics/events/query/{program_id}.json"
    
    def test_connection(self):
        """Test connection with flexible SSL options"""
        try:
            test_url = f"{self.base_url}/api/{st.session_state.api_version}/system/info"
            
            if self.use_proxy:
                test_url = f"https://cors-anywhere.herokuapp.com/{test_url}"
            
            # Try with current SSL settings
            try:
                response = self.session.get(
                    test_url, 
                    timeout=30, 
                    verify=self.ca_bundle_path if self.verify_ssl else False
                )
                if response.status_code == 200:
                    return (True, "Connected successfully")
            except Exception as e:
                if st.session_state.get('debug_mode', False):
                    st.warning(f"First connection attempt failed: {str(e)}")
            
            # Try with SSL verification disabled
            try:
                response = self.session.get(
                    test_url, 
                    timeout=30, 
                    verify=False
                )
                if response.status_code == 200:
                    self.verify_ssl = False
                    return (True, "Connected successfully (SSL verification disabled)")
            except Exception as e:
                if st.session_state.get('debug_mode', False):
                    st.warning(f"Second connection attempt failed: {str(e)}")
            
            # Try without proxy if proxy was enabled
            if self.use_proxy:
                try:
                    original_url = f"{self.base_url}/api/{st.session_state.api_version}/system/info"
                    response = self.session.get(
                        original_url, 
                        timeout=30, 
                        verify=False
                    )
                    if response.status_code == 200:
                        self.use_proxy = False
                        self.verify_ssl = False
                        return (True, "Connected successfully (proxy disabled, SSL disabled)")
                except Exception as e:
                    if st.session_state.get('debug_mode', False):
                        st.warning(f"Third connection attempt failed: {str(e)}")
            
            return (False, f"All connection attempts failed")
            
        except Exception as e:
            return False, f"Connection error: {str(e)}"
    
    def make_request(self, endpoint, params=None, skip_error_display=False):
        """Make API request with flexible SSL handling"""
        try:
            url = self._get_full_url(endpoint)
            
            if st.session_state.get('debug_mode', False) and not skip_error_display:
                st.info(f"🔍 Making request to: {url}")
                if params:
                    st.json(params)
            
            # Try with current SSL settings
            try:
                response = self.session.get(
                    url, 
                    params=params, 
                    timeout=self.timeout, 
                    verify=self.ca_bundle_path if self.verify_ssl else False
                )
                if response.status_code == 200:
                    return response.json()
                elif st.session_state.get('debug_mode', False) and not skip_error_display:
                    st.warning(f"Response status: {response.status_code}")
                    if response.text:
                        st.text(response.text[:500])
            except Exception as e:
                if st.session_state.get('debug_mode', False) and not skip_error_display:
                    st.warning(f"First request attempt failed: {str(e)}")
            
            # Try with SSL disabled
            try:
                response = self.session.get(
                    url, 
                    params=params, 
                    timeout=self.timeout, 
                    verify=False
                )
                if response.status_code == 200:
                    self.verify_ssl = False
                    return response.json()
                elif st.session_state.get('debug_mode', False) and not skip_error_display:
                    st.warning(f"Response status (SSL disabled): {response.status_code}")
            except Exception as e:
                if st.session_state.get('debug_mode', False) and not skip_error_display:
                    st.warning(f"Second request attempt failed: {str(e)}")
            
            return None
            
        except Exception as e:
            if st.session_state.get('debug_mode', False) and not skip_error_display:
                st.error(f"Request error: {str(e)}")
            return None
    
    def get_programs(self):
        """Get all programs from DHIS2"""
        params = {
            'fields': 'id,displayName,programType,programStages[id,displayName]', 
            'paging': 'false'
        }
        result = self.make_request('programs', params)
        if result:
            programs = result.get('programs', [])
            for program in programs:
                program_id = program['id']
                st.session_state.program_types[program_id] = program.get('programType', 'UNKNOWN')
                if program.get('programStages'):
                    st.session_state.program_stages[program_id] = program['programStages']
            return programs
        return []
    
    def get_program_details(self, program_id):
        """Get detailed information about a specific program"""
        params = {
            'fields': 'id,displayName,programType,programStages[id,displayName],trackedEntityType[id,displayName]'
        }
        return self.make_request(f"programs/{program_id}", params)
    
    def get_data_elements_for_program(self, program_id):
        """Get data elements for a specific program"""
        data_elements = {}
        params = {
            'fields': 'programStages[programStageDataElements[dataElement[id,displayName,valueType]]]', 
            'filter': f'id:eq:{program_id}'
        }
        result = self.make_request('programs', params)
        if result and result.get('programs'):
            program = result['programs'][0]
            for stage in program.get('programStages', []):
                for psde in stage.get('programStageDataElements', []):
                    if psde.get('dataElement'):
                        de = psde['dataElement']
                        de_id = de['id']
                        de_name = de['displayName']
                        de_type = de.get('valueType', 'TEXT')
                        data_elements[de_name] = {
                            'id': de_id, 
                            'name': de_name, 
                            'valueType': de_type,
                            'type': 'dataElement'
                        }
                        st.session_state.id_to_name[de_id] = de_name
        return data_elements
    
    def get_tracked_entity_attributes(self, program_id):
        """Get tracked entity attributes for a program"""
        attributes = {}
        
        # First, get the program details to find tracked entity type
        program_details = self.get_program_details(program_id)
        
        if program_details and program_details.get('trackedEntityType'):
            te_type_id = program_details['trackedEntityType']['id']
            
            # Then get attributes for that tracked entity type
            te_url = f"trackedEntityTypes/{te_type_id}"
            te_params = {
                'fields': 'trackedEntityTypeAttributes[trackedEntityAttribute[id,displayName,valueType]]'
            }
            
            te_result = self.make_request(te_url, te_params)
            if te_result and te_result.get('trackedEntityTypeAttributes'):
                for tea in te_result['trackedEntityTypeAttributes']:
                    if tea.get('trackedEntityAttribute'):
                        attr = tea['trackedEntityAttribute']
                        attr_id = attr['id']
                        attr_name = attr['displayName']
                        attr_type = attr.get('valueType', 'TEXT')
                        
                        attributes[attr_name] = {
                            'id': attr_id,
                            'name': attr_name,
                            'valueType': attr_type,
                            'type': 'attribute'
                        }
                        st.session_state.id_to_name[attr_id] = attr_name
        
        return attributes

    def get_program_indicators(self, program_id):
        """Get program indicators for a program"""
        indicators = {}
        
        params = {
            'fields': 'id,displayName,valueType',
            'filter': f'program.id:eq:{program_id}',
            'paging': 'false'
        }
        
        result = self.make_request('programIndicators', params)
        
        if result and result.get('programIndicators'):
            for indicator in result['programIndicators']:
                ind_id = indicator['id']
                ind_name = indicator['displayName']
                ind_type = indicator.get('valueType', 'NUMBER')
                
                indicators[ind_name] = {
                    'id': ind_id,
                    'name': ind_name,
                    'valueType': ind_type,
                    'type': 'indicator'
                }
                st.session_state.id_to_name[ind_id] = ind_name
        
        return indicators
    
    def get_org_units_fast(self):
        """Get organisation units with hierarchy information"""
        params = {
            'fields': 'id,displayName,level,parent[id,displayName],ancestors[id,displayName,level]', 
            'paging': 'false'
        }
        result = self.make_request('organisationUnits', params)
        if not result:
            return []
        
        org_units = result.get('organisationUnits', [])
        
        # Build hierarchy information
        for ou in org_units:
            ou_id = ou['id']
            ou_name = ou['displayName']
            ou_level = ou.get('level', '')
            
            hierarchy = {
                'id': ou_id, 
                'name': ou_name,
                'level': ou_level,
                'province': '',
                'district': ''
            }
            
            ancestors = ou.get('ancestors', [])
            for ancestor in ancestors:
                level = ancestor.get('level', 0)
                name = ancestor.get('displayName', '')
                
                # Map ancestor levels to hierarchy
                if level == 1:  # Level 1 is typically National/Country
                    hierarchy['province'] = name  # Using province field for highest level
                elif level == 2:  # Level 2 is typically Province
                    hierarchy['province'] = name
                elif level == 3:  # Level 3 is typically District
                    hierarchy['district'] = name
            
            st.session_state.org_unit_hierarchy[ou_id] = hierarchy
            st.session_state.org_unit_map[ou_id] = ou_name
        
        # Build tree structure
        org_dict = {}
        for ou in org_units:
            org_dict[ou['id']] = {
                'id': ou['id'], 
                'displayName': ou['displayName'], 
                'level': ou.get('level', ''),
                'parent': ou.get('parent', {}).get('id') if ou.get('parent') else None, 
                'children': []
            }
        
        root_orgs = []
        for ou_id, ou_data in org_dict.items():
            parent_id = ou_data['parent']
            if parent_id and parent_id in org_dict:
                org_dict[parent_id]['children'].append(ou_data)
            else:
                root_orgs.append(ou_data)
        
        return root_orgs
    
    def get_org_unit_by_id(self, org_unit_id):
        """Get a specific organisation unit by ID with full hierarchy"""
        params = {
            'fields': 'id,displayName,level,parent[id,displayName],ancestors[id,displayName,level]'
        }
        return self.make_request(f"organisationUnits/{org_unit_id}", params)
    
    def extract_org_unit_hierarchy(self, ou_details):
        """Extract hierarchy information from org unit details"""
        hierarchy = {
            'province': '',
            'district': '',
            'name': ou_details.get('displayName', ''),
            'level': ou_details.get('level', '')
        }
        
        # Extract from ancestors
        ancestors = ou_details.get('ancestors', [])
        for ancestor in ancestors:
            level = ancestor.get('level', 0)
            name = ancestor.get('displayName', '')
            
            if level == 1:  # National
                hierarchy['province'] = name
            elif level == 2:  # Province
                hierarchy['province'] = name
            elif level == 3:  # District
                hierarchy['district'] = name
        
        # If no ancestors found, try to parse from parent
        if not hierarchy['province'] and ou_details.get('parent'):
            parent = ou_details.get('parent', {})
            hierarchy['district'] = parent.get('displayName', '')
        
        return hierarchy

    def parse_hierarchy_from_name(self, ou_name):
        """Fallback method to parse hierarchy from org unit name"""
        # This is a simple fallback - you might need to customize based on your naming convention
        parts = str(ou_name).split(' - ')
        
        hierarchy = {
            'province': '',
            'district': '',
            'name': ou_name,
            'level': ''
        }
        
        if len(parts) >= 3:
            hierarchy['province'] = parts[0]
            hierarchy['district'] = parts[1]
            hierarchy['name'] = parts[2]
        elif len(parts) == 2:
            hierarchy['district'] = parts[0]
            hierarchy['name'] = parts[1]
        
        return hierarchy
    
    def validate_and_clean_filters(self, filters):
        """
        Validate filter configuration and remove any filters without values.
        Only returns filters that actually have meaningful values.
        """
        if not filters:
            return {}
        
        clean_filters = {}
        
        for element_id, filter_config in filters.items():
            if not filter_config:
                continue
                
            operator = filter_config.get('operator')
            value = filter_config.get('value')
            
            # Skip if no operator
            if not operator:
                continue
            
            # Check if value exists and is meaningful based on type
            if value is None:
                continue
                
            # Handle different value types
            if isinstance(value, str):
                # Skip empty strings
                if value.strip() == '':
                    continue
                # Keep the value
                clean_filters[element_id] = filter_config
                
            elif isinstance(value, (int, float)):
                # Always keep numeric values (even 0 might be meaningful)
                clean_filters[element_id] = filter_config
                
            elif isinstance(value, bool):
                # Always keep boolean values
                clean_filters[element_id] = filter_config
                
            elif isinstance(value, list):
                # Skip empty lists
                if len(value) == 0:
                    continue
                # For BETWEEN operator, need both values
                if operator == 'BETWEEN' and len(value) == 2:
                    if value[0] is not None and value[1] is not None:
                        # Check if both values are meaningful
                        if isinstance(value[0], str) and value[0].strip() == '':
                            continue
                        if isinstance(value[1], str) and value[1].strip() == '':
                            continue
                        clean_filters[element_id] = filter_config
                # For IN operator, need at least one value
                elif operator == 'IN' and len(value) > 0:
                    # Filter out empty strings from the list
                    non_empty_values = [v for v in value if v is not None and (not isinstance(v, str) or v.strip() != '')]
                    if non_empty_values:
                        filter_config['value'] = non_empty_values
                        clean_filters[element_id] = filter_config
            else:
                # For any other type, keep if value is not None
                clean_filters[element_id] = filter_config
        
        return clean_filters
    
    def get_analytics_data(self, program_id, stage_id, org_unit_ids, start_date, end_date, 
                          selected_dimensions=None, filters=None, page_size=None, include_hierarchy=True):
        """
        Get analytics data with enhanced filtering support - fetches ALL data in one request
        No pagination - uses a very large page size to get all records at once
        The page_size parameter is ignored (kept for backward compatibility)
        """
        if not org_unit_ids:
            st.warning("No organisation units selected")
            return None
        
        # Validate and clean filters - REMOVE ANY WITHOUT VALUES
        clean_filters = self.validate_and_clean_filters(filters) if filters else {}
        
        # Log the query parameters for debugging
        if st.session_state.get('debug_mode', False):
            if filters and len(filters) > 0:
                st.info(f"🔍 Original filters: {len(filters)}")
                st.info(f"🔍 Active filters (with values): {len(clean_filters)}")
                if clean_filters:
                    st.json(clean_filters)
        
        # Build the OU dimension
        if len(org_unit_ids) == 1:
            ou_dimension = f"ou:{org_unit_ids[0]}"
        else:
            ou_dimension = f"ou:{';'.join(org_unit_ids)}"
        
        dimensions_list = [ou_dimension]
        dimension_ids = []
        
        if selected_dimensions:
            for dim_id in selected_dimensions:
                if dim_id:
                    dimensions_list.append(dim_id)
                    dimension_ids.append(dim_id)
        
        headers_list = ['ouname', 'eventdate'] + dimension_ids
        headers_str = ','.join(headers_list)
        
        # Build the params with VERY LARGE page size to get all data at once
        # Using 1,000,000 as a safe upper limit - most DHIS2 instances can handle this
        params = {
            'dimension': dimensions_list, 
            'displayProperty': 'NAME', 
            'outputType': 'EVENT',
            'stage': stage_id, 
            'eventDate': f"{start_date}_{end_date}", 
            'headers': headers_str,
            'pageSize': 1000000,  # Massive page size to get all records in one request
            'dataIdScheme': 'NAME', 
            'outputIdScheme': 'NAME',
            'totalPages': 'false',  # Don't need pagination
        }
        
        # Add filters ONLY if they have values - using clean_filters
        if clean_filters:
            filter_params = []
            for element_id, filter_config in clean_filters.items():
                operator = filter_config.get('operator', 'EQ')
                value = filter_config.get('value')
                
                # Double-check value exists (should already be filtered, but just in case)
                if value is None:
                    continue
                
                # Format filter based on operator
                try:
                    if operator == 'EQ':
                        filter_params.append(f"{element_id}:EQ:{value}")
                    elif operator == 'GT':
                        filter_params.append(f"{element_id}:GT:{value}")
                    elif operator == 'LT':
                        filter_params.append(f"{element_id}:LT:{value}")
                    elif operator == 'GE':
                        filter_params.append(f"{element_id}:GE:{value}")
                    elif operator == 'LE':
                        filter_params.append(f"{element_id}:LE:{value}")
                    elif operator == 'LIKE':
                        # Convert LIKE to appropriate DHIS2 filter
                        if isinstance(value, str):
                            if value.startswith('%') and value.endswith('%'):
                                # Contains
                                clean_value = value.strip('%')
                                filter_params.append(f"{element_id}:LIKE:{clean_value}")
                            elif value.startswith('%'):
                                # Ends with
                                clean_value = value.strip('%')
                                filter_params.append(f"{element_id}:ENDS_WITH:{clean_value}")
                            elif value.endswith('%'):
                                # Starts with
                                clean_value = value.strip('%')
                                filter_params.append(f"{element_id}:STARTS_WITH:{clean_value}")
                            else:
                                # Exact match with LIKE (fallback to EQ)
                                filter_params.append(f"{element_id}:EQ:{value}")
                    elif operator == 'IN' and isinstance(value, list) and len(value) > 0:
                        filter_params.append(f"{element_id}:IN:{';'.join(str(v) for v in value)}")
                    elif operator == 'BETWEEN' and isinstance(value, list) and len(value) == 2:
                        if value[0] is not None and value[1] is not None:
                            # DHIS2 doesn't have BETWEEN directly, use GE and LE
                            filter_params.append(f"{element_id}:GE:{value[0]}")
                            filter_params.append(f"{element_id}:LE:{value[1]}")
                except Exception as e:
                    if st.session_state.get('debug_mode', False):
                        st.warning(f"Error formatting filter for {element_id}: {str(e)}")
                    continue
            
            if filter_params:
                params['filter'] = filter_params
                
                if st.session_state.get('debug_mode', False):
                    st.info(f"🔍 Applied {len(filter_params)} filter conditions")
        
        # Show fetching message
        with st.spinner("📊 Fetching all data from DHIS2 (this may take a moment for large datasets)..."):
            # Make the request
            result = self.make_request(self._get_analytics_url(program_id), params)
        
        if not result:
            st.error("No data returned from DHIS2 API")
            return None
        
        # Check if we got any rows
        rows = result.get('rows', [])
        headers = result.get('headers', [])
        
        if st.session_state.get('debug_mode', False):
            st.success(f"✅ Found {len(rows)} rows in response")
        
        if not rows:
            # Check if there's a more detailed error message
            if 'message' in result:
                st.warning(f"API Message: {result['message']}")
            return None
        
        # Process the data
        df = self.process_analytics_result(result)
        
        # Add hierarchy information if requested
        if include_hierarchy and not df.empty:
            df = self.add_org_unit_hierarchy(df)
        
        # Show success message with record count
        st.success(f"✅ Successfully fetched {len(df)} records from DHIS2")
        
        return df
    
    def add_org_unit_hierarchy(self, df):
        """Add organisation unit hierarchy columns to dataframe, excluding level 0/National org units from hierarchy"""
        if 'Organisation Unit' not in df.columns:
            st.warning("No 'Organisation Unit' column found in data")
            return df
        
        # Create hierarchy columns
        df['Province'] = ''
        df['District'] = ''
        df['Facility'] = df['Organisation Unit']  # Default to the org unit name
        df['Org Unit Level'] = ''
        
        # Get org unit details for each unique org unit
        unique_org_units = df['Organisation Unit'].unique()
        org_unit_details = {}
        
        if st.session_state.get('debug_mode', False):
            st.info(f"Found {len(unique_org_units)} unique organisation units")
            st.write("Sample org units:", list(unique_org_units)[:5])
        
        for ou_name in unique_org_units:
            # Skip if empty
            if pd.isna(ou_name) or ou_name == '':
                continue
                
            # Try to find org unit ID from name
            ou_id = None
            for oid, name in st.session_state.org_unit_map.items():
                if name == ou_name:
                    ou_id = oid
                    break
            
            if st.session_state.get('debug_mode', False) and ou_id:
                st.write(f"Found ID for {ou_name}: {ou_id}")
            
            if ou_id and ou_id in st.session_state.org_unit_hierarchy:
                hierarchy = st.session_state.org_unit_hierarchy[ou_id]
                # Check if this is level 1 (National) - if so, leave province/district blank
                level = str(hierarchy.get('level', ''))
                if level == '1':  # Level 1 is typically National
                    org_unit_details[ou_name] = {
                        'province': '',
                        'district': '',
                        'name': ou_name,
                        'level': level
                    }
                else:
                    org_unit_details[ou_name] = hierarchy
            else:
                # If not found in cache, try to fetch from API
                if ou_id:
                    try:
                        ou_details = self.get_org_unit_by_id(ou_id)
                        if ou_details:
                            hierarchy = self.extract_org_unit_hierarchy(ou_details)
                            # Check level
                            level = str(hierarchy.get('level', ''))
                            if level == '1':
                                hierarchy['province'] = ''
                                hierarchy['district'] = ''
                            org_unit_details[ou_name] = hierarchy
                            # Cache it for future use
                            st.session_state.org_unit_hierarchy[ou_id] = hierarchy
                    except Exception as e:
                        if st.session_state.get('debug_mode', False):
                            st.warning(f"Error fetching org unit {ou_id}: {str(e)}")
                        org_unit_details[ou_name] = {
                            'province': '',
                            'district': '',
                            'name': ou_name,
                            'level': ''
                        }
                else:
                    # Try to parse hierarchy from name (fallback)
                    org_unit_details[ou_name] = self.parse_hierarchy_from_name(ou_name)
        
        # Add hierarchy to dataframe
        for idx, row in df.iterrows():
            ou_name = row['Organisation Unit']
            if pd.isna(ou_name) or ou_name == '':
                continue
                
            details = org_unit_details.get(ou_name, {})
            
            if isinstance(details, dict):
                # Only set province/district if they're not empty (exclude level 1/National)
                province = details.get('province', '')
                district = details.get('district', '')
                level = str(details.get('level', ''))
                
                # If this is a level 1 org unit (National), leave province/district blank
                if level == '1':
                    province = ''
                    district = ''
                
                df.at[idx, 'Province'] = province
                df.at[idx, 'District'] = district
                df.at[idx, 'Facility'] = details.get('name', ou_name)
                df.at[idx, 'Org Unit Level'] = level
        
        # Reorder columns to put hierarchy first
        cols = df.columns.tolist()
        hierarchy_cols = ['Province', 'District', 'Facility', 'Org Unit Level']
        other_cols = [c for c in cols if c not in hierarchy_cols and c != 'Organisation Unit']
        
        new_cols = ['Organisation Unit'] + hierarchy_cols + other_cols
        # Only include columns that exist
        new_cols = [c for c in new_cols if c in df.columns]
        df = df[new_cols]
        
        return df

    def process_analytics_result(self, result):
        """Process analytics API result into DataFrame"""
        headers = result.get('headers', [])
        rows = result.get('rows', [])
        
        if not headers or not rows:
            return None
        
        # Get header names
        header_names = []
        for header in headers:
            col_name = header.get('name') or header.get('column') or header.get('displayName') or ''
            header_names.append(col_name)
        
        # Map to readable columns
        readable_columns = []
        for col_name in header_names:
            if col_name == 'ouname':
                readable_columns.append('Organisation Unit')
            elif col_name == 'eventdate':
                readable_columns.append('Event Date')
            elif col_name in st.session_state.id_to_name:
                readable_columns.append(st.session_state.id_to_name[col_name])
            else:
                readable_columns.append(col_name)
        
        # Create DataFrame
        df = pd.DataFrame(rows, columns=readable_columns)
        
        # Convert date columns to datetime
        for col in df.columns:
            if 'date' in col.lower():
                try:
                    df[col] = pd.to_datetime(df[col], errors='coerce')
                except:
                    pass
            else:
                # Try to convert to numeric
                try:
                    df[col] = pd.to_numeric(df[col], errors='ignore')
                except:
                    pass
        
        return df
    
    def get_available_filters_for_program(self, program_id):
        """Get all available filterable fields for a program"""
        filters = {}
        
        # Get data elements
        data_elements = self.get_data_elements_for_program(program_id)
        filters.update(data_elements)
        
        # Get attributes for tracker programs
        if st.session_state.program_types.get(program_id) == 'WITH_REGISTRATION':
            attributes = self.get_tracked_entity_attributes(program_id)
            filters.update(attributes)
        
        return filters
    
    def get_data_element_options(self, data_element_id):
        """Get option set values for a data element if it has an option set"""
        params = {
            'fields': 'optionSet[options[code,name]]',
            'filter': f'id:eq:{data_element_id}'
        }
        
        result = self.make_request('dataElements', params)
        if result and result.get('dataElements'):
            data_element = result['dataElements'][0]
            if data_element.get('optionSet'):
                options = []
                for option in data_element['optionSet'].get('options', []):
                    options.append({
                        'code': option.get('code'),
                        'name': option.get('name')
                    })
                return options
        
        return None
    
    def get_active_filter_count(self, filters):
        """Get count of active filters (with values)"""
        if not filters:
            return 0
        
        clean_filters = self.validate_and_clean_filters(filters)
        return len(clean_filters)
    
    def get_event_count(self, program_id, stage_id, org_unit_ids, start_date, end_date, filters=None):
        """Get count of events matching criteria (useful for testing)"""
        if not org_unit_ids:
            return 0
        
        # Only use filters with values
        clean_filters = self.validate_and_clean_filters(filters) if filters else {}
        
        # Build the OU dimension
        if len(org_unit_ids) == 1:
            ou_dimension = f"ou:{org_unit_ids[0]}"
        else:
            ou_dimension = f"ou:{';'.join(org_unit_ids)}"
        
        dimensions_list = [ou_dimension]
        
        # Build params for count query
        params = {
            'dimension': dimensions_list,
            'stage': stage_id,
            'eventDate': f"{start_date}_{end_date}",
            'pageSize': 1,  # Just need count, not actual data
            'totalPages': 'true'
        }
        
        # Add filters only if they have values
        if clean_filters:
            filter_params = []
            for element_id, filter_config in clean_filters.items():
                operator = filter_config.get('operator', 'EQ')
                value = filter_config.get('value')
                
                if value is None:
                    continue
                    
                if operator == 'EQ':
                    filter_params.append(f"{element_id}:EQ:{value}")
                elif operator == 'BETWEEN' and isinstance(value, list) and len(value) == 2:
                    if value[0] is not None and value[1] is not None:
                        filter_params.append(f"{element_id}:GE:{value[0]}")
                        filter_params.append(f"{element_id}:LE:{value[1]}")
                # Add other operators as needed
            
            if filter_params:
                params['filter'] = filter_params
        
        result = self.make_request(self._get_analytics_url(program_id), params)
        
        if result:
            pager = result.get('pager', {})
            return pager.get('total', 0)
        
        return 0
import pandas as pd
import numpy as np

class AgeProcessor:
    def __init__(self, age_years_field=None, age_months_field=None, age_days_field=None):
        self.age_years_field = age_years_field
        self.age_months_field = age_months_field
        self.age_days_field = age_days_field
        self.normalization_log = []
    
    def process_age(self, df):
        """Process age from years, months, days fields with intelligent conversion"""
        df = df.copy()
        
        df['age_years_calculated'] = np.nan
        df['age_unit_original'] = 'Unknown'
        df['age_normalization_note'] = ''
        
        for idx, row in df.iterrows():
            age_years = None
            age_months = None
            age_days = None
            original_unit = 'Unknown'
            normalization_note = ''
            
            if self.age_years_field and self.age_years_field in df.columns:
                try:
                    val = row.get(self.age_years_field)
                    if pd.notna(val) and val != '':
                        age_years = float(val)
                        original_unit = 'Years'
                except:
                    pass
            
            if self.age_months_field and self.age_months_field in df.columns:
                try:
                    val = row.get(self.age_months_field)
                    if pd.notna(val) and val != '':
                        age_months = float(val)
                        if original_unit == 'Unknown':
                            original_unit = 'Months'
                except:
                    pass
            
            if self.age_days_field and self.age_days_field in df.columns:
                try:
                    val = row.get(self.age_days_field)
                    if pd.notna(val) and val != '':
                        age_days = float(val)
                        if original_unit == 'Unknown':
                            original_unit = 'Days'
                except:
                    pass
            
            if age_years is not None:
                calculated_age = age_years
                if age_years > 120:
                    normalization_note = f"Age {age_years} years exceeds 120 - flagged for review"
                    df.at[idx, 'age_normalization_note'] = normalization_note
                    self.normalization_log.append({
                        'index': idx,
                        'original_years': age_years,
                        'original_months': age_months,
                        'original_days': age_days,
                        'calculated_age': age_years,
                        'issue': 'Age exceeds 120 years',
                        'action': 'Flagged for review'
                    })
            
            elif age_months is not None:
                if age_months >= 12:
                    calculated_age = age_months / 12
                    normalization_note = f"Converted {age_months} months to {calculated_age:.2f} years"
                    self.normalization_log.append({
                        'index': idx,
                        'original_months': age_months,
                        'calculated_age': calculated_age,
                        'action': 'Months to years conversion'
                    })
                else:
                    calculated_age = age_months / 12
                    normalization_note = f"Infant age: {age_months} months = {calculated_age:.3f} years"
            
            elif age_days is not None:
                if age_days > 365:
                    calculated_age = age_days / 365
                    normalization_note = f"Converted {age_days} days to {calculated_age:.2f} years"
                    self.normalization_log.append({
                        'index': idx,
                        'original_days': age_days,
                        'calculated_age': calculated_age,
                        'action': 'Days to years conversion (>365 days)'
                    })
                elif age_days > 28:
                    age_months_calc = age_days / 30.44
                    calculated_age = age_months_calc / 12
                    normalization_note = f"Converted {age_days} days to {age_months_calc:.1f} months ({calculated_age:.3f} years)"
                    self.normalization_log.append({
                        'index': idx,
                        'original_days': age_days,
                        'calculated_age': calculated_age,
                        'action': 'Days to months conversion (>28 days)'
                    })
                else:
                    calculated_age = age_days / 365
                    normalization_note = f"Neonatal: {age_days} days = {calculated_age:.4f} years"
            
            else:
                calculated_age = np.nan
                normalization_note = 'No age data available'
            
            df.at[idx, 'age_years_calculated'] = calculated_age if calculated_age is not None else np.nan
            df.at[idx, 'age_unit_original'] = original_unit
            
            if normalization_note and pd.isna(df.at[idx, 'age_normalization_note']):
                df.at[idx, 'age_normalization_note'] = normalization_note
        
        def get_age_group(age):
            if pd.isna(age):
                return 'Unknown'
            if age < 1/12:
                return 'Neonatal (0-28 days)'
            elif age < 1:
                return 'Infant (1-11 months)'
            elif age < 5:
                return 'Toddler (1-4 years)'
            elif age < 15:
                return 'Child (5-14 years)'
            elif age < 25:
                return 'Youth (15-24 years)'
            elif age < 45:
                return 'Adult (25-44 years)'
            elif age < 65:
                return 'Middle Age (45-64 years)'
            else:
                return 'Elderly (65+ years)'
        
        df['age_group_calculated'] = df['age_years_calculated'].apply(get_age_group)
        
        return df
    
    def get_normalization_log_df(self):
        return pd.DataFrame(self.normalization_log)
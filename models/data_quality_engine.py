import pandas as pd
import numpy as np
from difflib import SequenceMatcher
from models.icd_classifier import validate_icd10_format, validate_icd11_format

class DataQualityEngine:
    def __init__(self):
        self.issues = []
        self.corrections_log = []
    
    def run_quality_checks(self, df):
        """Run comprehensive data quality checks"""
        quality_results = {
            'has_issues': False,
            'issue_count': 0,
            'issues_df': pd.DataFrame(),
            'completeness': {},
            'duplicates': {},
            'icd_validation': [],
            'age_issues': [],
            'anomalies': [],
            'hierarchy_issues': [],
            'recommendations': []
        }
        
        # 1. Completeness Check
        quality_results['completeness'] = self.check_completeness(df)
        
        # 2. Duplicate Detection
        quality_results['duplicates'] = self.find_duplicates(df)
        if quality_results['duplicates']['total_duplicate_issues'] > 0:
            quality_results['has_issues'] = True
            quality_results['issue_count'] += quality_results['duplicates']['total_duplicate_issues']
        
        # 3. ICD Code Validation
        quality_results['icd_validation'] = self.validate_icd_codes(df)
        if len(quality_results['icd_validation']) > 0:
            quality_results['has_issues'] = True
            quality_results['issue_count'] += len(quality_results['icd_validation'])
        
        # 4. Age Data Validation
        quality_results['age_issues'] = self.validate_age_data(df)
        if len(quality_results['age_issues']) > 0:
            quality_results['has_issues'] = True
            quality_results['issue_count'] += len(quality_results['age_issues'])
        
        # 5. Anomaly Detection
        quality_results['anomalies'] = self.detect_anomalies(df)
        if len(quality_results['anomalies']) > 0:
            quality_results['has_issues'] = True
            quality_results['issue_count'] += len(quality_results['anomalies'])
        
        # 6. Generate Recommendations
        quality_results['recommendations'] = self.generate_recommendations(quality_results)
        
        # Create consolidated issues dataframe
        quality_results['issues_df'] = self.create_issues_dataframe(quality_results)
        
        return quality_results
    
    def check_completeness(self, df):
        """Check for missing values in critical fields"""
        completeness = {}
        critical_fields = ['diagnosis', 'age', 'gender', 'outcome', 'admission_date']
        
        for field in critical_fields:
            # Find similar column names
            matching_cols = [col for col in df.columns if field in col.lower()]
            for col in matching_cols:
                missing = df[col].isna().sum()
                total = len(df)
                completeness[col] = {
                    'missing': missing,
                    'percentage': (missing / total * 100) if total > 0 else 0,
                    'status': 'Critical' if missing > 0 else 'OK'
                }
        
        return completeness
    
    def find_duplicates(self, df):
        """Find exact and near duplicates"""
        result = {
            'exact_duplicates': 0,
            'near_duplicates': [],
            'total_duplicate_issues': 0
        }
        
        # Check exact duplicates
        duplicate_rows = df.duplicated(keep=False)
        result['exact_duplicates'] = duplicate_rows.sum()
        
        # Check near duplicates (simplified)
        if len(df) > 1:
            text_cols = df.select_dtypes(include=['object']).columns[:3]  # Limit for performance
            if len(text_cols) > 0:
                sample_df = df.head(1000) if len(df) > 1000 else df
                for i in range(len(sample_df)):
                    for j in range(i+1, min(i+10, len(sample_df))):
                        similarity = self.calculate_similarity(
                            sample_df.iloc[i].to_dict(),
                            sample_df.iloc[j].to_dict()
                        )
                        if similarity > 0.95:
                            result['near_duplicates'].append({
                                'record1': sample_df.index[i],
                                'record2': sample_df.index[j],
                                'similarity': similarity
                            })
        
        result['total_duplicate_issues'] = result['exact_duplicates'] + len(result['near_duplicates'])
        return result
    
    def calculate_similarity(self, record1, record2):
        """Calculate similarity between two records"""
        similarities = []
        weights = []
        
        common_keys = set(record1.keys()) & set(record2.keys())
        for key in common_keys:
            if pd.notna(record1[key]) and pd.notna(record2[key]):
                val1, val2 = str(record1[key]), str(record2[key])
                if val1 == val2:
                    similarities.append(1.0)
                else:
                    similarities.append(SequenceMatcher(None, val1, val2).ratio())
                weights.append(1.0)
        
        return np.average(similarities, weights=weights) if similarities else 0.0
    
    def validate_icd_codes(self, df):
        """Validate ICD-10/11 codes"""
        issues = []
        
        icd_columns = [col for col in df.columns if any(x in col.lower() for x in ['icd', 'diagnosis', 'code'])]
        
        for col in icd_columns[:3]:  # Limit to first 3 ICD columns for performance
            sample = df[col].dropna().head(1000)  # Sample for performance
            for idx, code in sample.items():
                if pd.notna(code):
                    code_str = str(code).strip()
                    if not validate_icd10_format(code_str) and not validate_icd11_format(code_str):
                        issues.append({
                            'row': idx,
                            'column': col,
                            'value': code_str[:50],
                            'issue': 'Invalid ICD format',
                            'severity': 'High'
                        })
        
        return issues
    
    def validate_age_data(self, df):
        """Validate age data"""
        issues = []
        
        age_cols = [col for col in df.columns if 'age' in col.lower()]
        
        for col in age_cols:
            if df[col].dtype in ['int64', 'float64']:
                # Check for unrealistic ages
                unrealistic = df[df[col] > 120][col]
                for idx, val in unrealistic.head(100).items():  # Limit reporting
                    issues.append({
                        'row': idx,
                        'column': col,
                        'value': val,
                        'issue': 'Age > 120 years - unrealistic',
                        'severity': 'Medium'
                    })
                
                # Check for negative ages
                negative = df[df[col] < 0][col]
                for idx, val in negative.head(100).items():
                    issues.append({
                        'row': idx,
                        'column': col,
                        'value': val,
                        'issue': 'Negative age value',
                        'severity': 'High'
                    })
        
        return issues
    
    def detect_anomalies(self, df):
        """Detect data anomalies"""
        anomalies = []
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols[:5]:  # Limit to first 5 numeric columns
            if df[col].nunique() > 1:  # Only if there's variation
                try:
                    Q1 = df[col].quantile(0.25)
                    Q3 = df[col].quantile(0.75)
                    IQR = Q3 - Q1
                    lower_bound = Q1 - 3 * IQR
                    upper_bound = Q3 + 3 * IQR
                    
                    outliers = df[(df[col] < lower_bound) | (df[col] > upper_bound)][col]
                    for idx, val in outliers.head(50).items():  # Limit reporting
                        anomalies.append({
                            'row': idx,
                            'column': col,
                            'value': val,
                            'issue': 'Statistical outlier detected',
                            'severity': 'Low'
                        })
                except:
                    pass
        
        return anomalies
    
    def generate_recommendations(self, quality_results):
        """Generate recommendations based on quality issues"""
        recommendations = []
        
        if quality_results['completeness']:
            missing_fields = [f for f, v in quality_results['completeness'].items() if v['missing'] > 0]
            if missing_fields:
                recommendations.append(f"Complete missing data in: {', '.join(list(missing_fields)[:3])}")
        
        if quality_results['duplicates']['exact_duplicates'] > 0:
            recommendations.append(f"Remove {quality_results['duplicates']['exact_duplicates']} exact duplicate records")
        
        if quality_results['icd_validation']:
            recommendations.append(f"Review {len(quality_results['icd_validation'])} invalid ICD codes")
        
        if quality_results['age_issues']:
            recommendations.append(f"Correct {len(quality_results['age_issues'])} age data issues")
        
        return recommendations
    
    def create_issues_dataframe(self, quality_results):
        """Create consolidated issues dataframe"""
        all_issues = []
        
        # Add duplicate issues
        if quality_results['duplicates']['exact_duplicates'] > 0:
            all_issues.append({
                'issue_type': 'Exact Duplicates',
                'count': quality_results['duplicates']['exact_duplicates'],
                'severity': 'High',
                'description': 'Records that are exactly identical',
                'action': 'Remove duplicates'
            })
        
        if quality_results['duplicates']['near_duplicates']:
            all_issues.append({
                'issue_type': 'Near Duplicates',
                'count': len(quality_results['duplicates']['near_duplicates']),
                'severity': 'Medium',
                'description': 'Very similar records that may be duplicates',
                'action': 'Review and merge if needed'
            })
        
        # Add ICD validation issues by type
        icd_by_issue = {}
        for issue in quality_results['icd_validation']:
            key = issue['issue']
            icd_by_issue[key] = icd_by_issue.get(key, 0) + 1
        
        for issue_type, count in icd_by_issue.items():
            all_issues.append({
                'issue_type': 'ICD Validation',
                'count': count,
                'severity': 'High',
                'description': issue_type,
                'action': 'Correct ICD codes'
            })
        
        # Add age issues by type
        age_by_issue = {}
        for issue in quality_results['age_issues']:
            key = issue['issue']
            age_by_issue[key] = age_by_issue.get(key, 0) + 1
        
        for issue_type, count in age_by_issue.items():
            all_issues.append({
                'issue_type': 'Age Data',
                'count': count,
                'severity': 'Medium',
                'description': issue_type,
                'action': 'Review and correct ages'
            })
        
        # Add anomalies
        if quality_results['anomalies']:
            all_issues.append({
                'issue_type': 'Statistical Outliers',
                'count': len(quality_results['anomalies']),
                'severity': 'Low',
                'description': 'Values that are statistical outliers',
                'action': 'Review for data entry errors'
            })
        
        return pd.DataFrame(all_issues) if all_issues else pd.DataFrame()
    
    def auto_correct_data(self, df, quality_results):
        """Automatically correct common data issues"""
        corrected_df = df.copy()
        corrections = []
        
        # 1. Remove exact duplicates
        before = len(corrected_df)
        corrected_df = corrected_df.drop_duplicates()
        after = len(corrected_df)
        if before > after:
            corrections.append(f"Removed {before - after} exact duplicate rows")
        
        # 2. Fix negative values
        numeric_cols = corrected_df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            neg_count = (corrected_df[col] < 0).sum()
            if neg_count > 0:
                corrected_df.loc[corrected_df[col] < 0, col] = 0
                corrections.append(f"Fixed {neg_count} negative values in {col}")
        
        # 3. Cap unrealistic ages at 120
        age_cols = [col for col in corrected_df.columns if 'age' in col.lower()]
        for col in age_cols:
            if corrected_df[col].dtype in ['int64', 'float64']:
                over_120 = (corrected_df[col] > 120).sum()
                if over_120 > 0:
                    corrected_df.loc[corrected_df[col] > 120, col] = 120
                    corrections.append(f"Capped {over_120} unrealistic ages in {col}")
        
        # 4. Fill missing categorical values with 'Unknown'
        categorical_cols = corrected_df.select_dtypes(include=['object']).columns
        for col in categorical_cols:
            missing = corrected_df[col].isna().sum()
            if missing > 0 and missing < len(corrected_df) * 0.3:  # Only if <30% missing
                corrected_df[col] = corrected_df[col].fillna('Unknown')
                corrections.append(f"Filled {missing} missing values in {col} with 'Unknown'")
        
        self.corrections_log = corrections
        return corrected_df, corrections
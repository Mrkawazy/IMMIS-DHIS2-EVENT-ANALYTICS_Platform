import pandas as pd
import re
from config.settings import WHO_ICD10_CHAPTERS, WHO_ICD10_SUBCHAPTERS, WHO_ICD11_CHAPTERS

def validate_icd10_format(code):
    """Validate if code follows ICD-10 format"""
    if pd.isna(code) or code == '':
        return False
    code = str(code).strip().upper()
    pattern = r'^[A-TV-Z][0-9][0-9AB]\.?[0-9A-Z]{0,4}$'
    return bool(re.match(pattern, code))

def validate_icd11_format(code):
    """Validate if code follows ICD-11 format"""
    if pd.isna(code) or code == '':
        return False
    code = str(code).strip().upper()
    pattern = r'^[A-Z0-9][A-Z0-9][0-9A-Z]{0,4}\.?[0-9A-Z]{0,4}$'
    return bool(re.match(pattern, code))

def detect_icd_version_from_data(df, diagnosis_field):
    """Automatically detect whether data uses ICD-10 or ICD-11"""
    if diagnosis_field not in df.columns:
        return None
    
    codes = df[diagnosis_field].dropna().astype(str).str.upper().sample(min(100, len(df))).tolist()
    
    icd10_count = 0
    icd11_count = 0
    
    for code in codes:
        if validate_icd10_format(code):
            icd10_count += 1
        elif validate_icd11_format(code):
            icd11_count += 1
    
    if icd10_count > icd11_count:
        return 'ICD-10'
    elif icd11_count > icd10_count:
        return 'ICD-11'
    else:
        return 'Unknown'

class ICDClassifier:
    def __init__(self, icd_version='ICD-10'):
        self.icd_version = icd_version
        self.classification_cache = {}
    
    def classify_code(self, code):
        """Classify a single ICD code into chapter, subchapter, category"""
        if pd.isna(code) or code == '':
            return {
                'chapter': 'Unknown',
                'chapter_name': 'Unknown',
                'subchapter': 'Unknown',
                'category': 'Unknown',
                'is_valid': False,
                'icd_version': self.icd_version
            }
        
        cache_key = f"{self.icd_version}_{code}"
        if cache_key in self.classification_cache:
            return self.classification_cache[cache_key]
        
        code = str(code).strip().upper()
        
        if self.icd_version == 'ICD-10':
            result = self._classify_icd10(code)
        else:
            result = self._classify_icd11(code)
        
        self.classification_cache[cache_key] = result
        return result
    
    def _classify_icd10(self, code):
        """Classify ICD-10 code"""
        chapter = 'Unknown'
        chapter_name = 'Unknown'
        subchapter = 'Unknown'
        category = code[:3] if len(code) >= 3 else code
        is_valid = validate_icd10_format(code)
        
        if code and len(code) > 0:
            first_char = code[0]
            if first_char == 'A' or first_char == 'B':
                chapter = 'I'
                chapter_name = WHO_ICD10_CHAPTERS['I']['name']
            elif first_char == 'C' or (first_char == 'D' and code < 'D50'):
                chapter = 'II'
                chapter_name = WHO_ICD10_CHAPTERS['II']['name']
            elif first_char == 'D' and code >= 'D50':
                chapter = 'III'
                chapter_name = WHO_ICD10_CHAPTERS['III']['name']
            elif first_char == 'E':
                chapter = 'IV'
                chapter_name = WHO_ICD10_CHAPTERS['IV']['name']
            elif first_char == 'F':
                chapter = 'V'
                chapter_name = WHO_ICD10_CHAPTERS['V']['name']
            elif first_char == 'G':
                chapter = 'VI'
                chapter_name = WHO_ICD10_CHAPTERS['VI']['name']
            elif first_char == 'H':
                if code < 'H60':
                    chapter = 'VII'
                    chapter_name = WHO_ICD10_CHAPTERS['VII']['name']
                else:
                    chapter = 'VIII'
                    chapter_name = WHO_ICD10_CHAPTERS['VIII']['name']
            elif first_char == 'I':
                chapter = 'IX'
                chapter_name = WHO_ICD10_CHAPTERS['IX']['name']
            elif first_char == 'J':
                chapter = 'X'
                chapter_name = WHO_ICD10_CHAPTERS['X']['name']
            elif first_char == 'K':
                chapter = 'XI'
                chapter_name = WHO_ICD10_CHAPTERS['XI']['name']
            elif first_char == 'L':
                chapter = 'XII'
                chapter_name = WHO_ICD10_CHAPTERS['XII']['name']
            elif first_char == 'M':
                chapter = 'XIII'
                chapter_name = WHO_ICD10_CHAPTERS['XIII']['name']
            elif first_char == 'N':
                chapter = 'XIV'
                chapter_name = WHO_ICD10_CHAPTERS['XIV']['name']
            elif first_char == 'O':
                chapter = 'XV'
                chapter_name = WHO_ICD10_CHAPTERS['XV']['name']
            elif first_char == 'P':
                chapter = 'XVI'
                chapter_name = WHO_ICD10_CHAPTERS['XVI']['name']
            elif first_char == 'Q':
                chapter = 'XVII'
                chapter_name = WHO_ICD10_CHAPTERS['XVII']['name']
            elif first_char == 'R':
                chapter = 'XVIII'
                chapter_name = WHO_ICD10_CHAPTERS['XVIII']['name']
            elif first_char == 'S' or first_char == 'T':
                chapter = 'XIX'
                chapter_name = WHO_ICD10_CHAPTERS['XIX']['name']
            elif first_char == 'V' or first_char == 'W' or first_char == 'X' or first_char == 'Y':
                chapter = 'XX'
                chapter_name = WHO_ICD10_CHAPTERS['XX']['name']
            elif first_char == 'Z':
                chapter = 'XXI'
                chapter_name = WHO_ICD10_CHAPTERS['XXI']['name']
            elif first_char == 'U':
                chapter = 'XXII'
                chapter_name = WHO_ICD10_CHAPTERS['XXII']['name']
        
        for range_code, name in WHO_ICD10_SUBCHAPTERS.items():
            if '-' in range_code:
                start, end = range_code.split('-')
                if code >= start and code <= end:
                    subchapter = name
                    break
        
        return {
            'chapter': chapter,
            'chapter_name': chapter_name,
            'subchapter': subchapter,
            'category': category,
            'is_valid': is_valid,
            'icd_version': 'ICD-10'
        }
    
    def _classify_icd11(self, code):
        """Classify ICD-11 code"""
        chapter = 'Unknown'
        chapter_name = 'Unknown'
        subchapter = 'Unknown'
        category = code[:4] if len(code) >= 4 else code
        is_valid = validate_icd11_format(code)
        
        if code and len(code) >= 2:
            first_two = code[:2]
            chapter_map = {
                '1A': '01', '2A': '02', '3A': '03', '4A': '04', '5A': '05',
                '6A': '06', '7A': '07', '8A': '08', '9A': '09', 'AA': '10',
                'BA': '11', 'CA': '12', 'DA': '13', 'EA': '14', 'FA': '15',
                'GA': '16', 'HA': '17', 'JA': '18', 'KA': '19', 'LA': '20',
                'MA': '21', 'NA': '22', 'PA': '23', 'QA': '24', 'RA': '25',
                'SA': '26', 'VA': 'V', 'XA': 'X'
            }
            
            if first_two in chapter_map:
                chapter = chapter_map[first_two]
                if chapter in WHO_ICD11_CHAPTERS:
                    chapter_name = WHO_ICD11_CHAPTERS[chapter]['name']
        
        return {
            'chapter': chapter,
            'chapter_name': chapter_name,
            'subchapter': subchapter,
            'category': category,
            'is_valid': is_valid,
            'icd_version': 'ICD-11'
        }
    
    def classify_dataframe(self, df, diagnosis_field):
        """Add classification columns to dataframe"""
        if diagnosis_field not in df.columns:
            return df
        
        classifications = df[diagnosis_field].apply(self.classify_code)
        df['icd_chapter'] = classifications.apply(lambda x: x['chapter'])
        df['icd_chapter_name'] = classifications.apply(lambda x: x['chapter_name'])
        df['icd_subchapter'] = classifications.apply(lambda x: x['subchapter'])
        df['icd_category'] = classifications.apply(lambda x: x['category'])
        df['icd_is_valid'] = classifications.apply(lambda x: x['is_valid'])
        df['icd_version_used'] = self.icd_version
        
        return df
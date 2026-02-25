import re
import streamlit as st

OPENAI_AVAILABLE = False
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    pass

class LLMQueryInterface:
    def __init__(self, api_key=None, model="gpt-3.5-turbo"):
        self.api_key = api_key
        self.model = model
        self.context = ""
        self.conversation_history = []
    
    def set_context(self, report, summary_stats):
        context = f"""
        Health Analytics Data Summary:
        - Total Cases: {summary_stats.get('total_cases', 0):,}
        - Total Deaths: {summary_stats.get('total_deaths', 0):,}
        - Mortality Rate: {(summary_stats.get('total_deaths', 0) / max(summary_stats.get('total_cases', 1), 1) * 100):.1f}%
        - Total Hospital Stay Days: {summary_stats.get('total_stay_days', 0):,}
        - Average Length of Stay: {summary_stats.get('avg_los', 0):.1f} days
        
        Top Diseases by Age Group:
        """
        
        if 'top_diseases' in report:
            for age_group, df in report['top_diseases'].items():
                if df is not None and not df.empty:
                    context += f"\n{age_group}:\n"
                    for _, row in df.head(5).iterrows():
                        context += f"- {row['Disease/Condition']}: {row['Cases']} cases\n"
        
        if 'top_mortality' in report:
            context += "\nTop Causes of Mortality:\n"
            for age_group, df in report['top_mortality'].items():
                if df is not None and not df.empty:
                    context += f"\n{age_group}:\n"
                    for _, row in df.head(5).iterrows():
                        context += f"- {row['Disease/Condition']}: {row['Deaths']} deaths\n"
        
        if 'longest_stay' in report and report['longest_stay'] is not None:
            context += "\nLongest Hospital Stays:\n"
            for _, row in report['longest_stay'].head(5).iterrows():
                context += f"- {row['Disease/Condition']}: {row['Stay_Days']} total days (avg {row['Average_Stay_Days']} days)\n"
        
        self.context = context
    
    def query(self, user_question):
        if not self.api_key or not OPENAI_AVAILABLE:
            return self._generate_template_response(user_question)
        
        try:
            openai.api_key = self.api_key
            
            messages = [
                {"role": "system", "content": f"""You are a health analytics expert. You have access to the following data context:
{self.context}

Provide clear, concise answers to questions about this health data. Include relevant statistics and insights. If the question asks for something not in the data, politely explain what data is available."""}
            ]
            
            for msg in self.conversation_history[-5:]:
                messages.append(msg)
            
            messages.append({"role": "user", "content": user_question})
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=messages,
                max_tokens=500,
                temperature=0.7
            )
            
            answer = response.choices[0].message.content
            
            self.conversation_history.append({"role": "user", "content": user_question})
            self.conversation_history.append({"role": "assistant", "content": answer})
            
            return answer
            
        except Exception as e:
            return f"Error querying LLM: {str(e)}. Falling back to template response.\n\n{self._generate_template_response(user_question)}"
    
    def _generate_template_response(self, user_question):
        question_lower = user_question.lower()
        
        if "total" in question_lower and "cases" in question_lower:
            total = re.search(r'total_cases.*?(\d+)', self.context)
            if total:
                return f"Based on the data, there are {total.group(1)} total cases."
        
        elif "mortality" in question_lower or "death" in question_lower:
            deaths = re.search(r'Total Deaths:\s*([\d,]+)', self.context)
            rate = re.search(r'Mortality Rate:\s*([\d.]+)%', self.context)
            if deaths and rate:
                return f"The total number of deaths is {deaths.group(1)} with a mortality rate of {rate.group(1)}%."
        
        elif "top" in question_lower and ("disease" in question_lower or "condition" in question_lower):
            if "under 1" in question_lower or "infant" in question_lower:
                return self._extract_top_diseases("Under 1 Year")
            elif "1-4" in question_lower:
                return self._extract_top_diseases("1-4 years")
            elif "5" in question_lower or "over" in question_lower:
                return self._extract_top_diseases("5 years and over")
            else:
                return self._extract_top_diseases("All Age Groups")
        
        elif "longest" in question_lower or "stay" in question_lower:
            stay_match = re.search(r'Longest Hospital Stays:(.*?)(?:\n\n|\Z)', self.context, re.DOTALL)
            if stay_match:
                return f"The longest hospital stays are:\n{stay_match.group(1)}"
        
        return f"""Based on the available data, I can provide information about:
- Total cases and mortality rates
- Top diseases by age group
- Longest hospital stays
- Causes of mortality

Could you please ask a more specific question about any of these topics?"""
    
    def _extract_top_diseases(self, age_group):
        pattern = f"{age_group}:(.*?)(?:\n\n|$)"
        match = re.search(pattern, self.context, re.DOTALL)
        if match:
            diseases = match.group(1).strip()
            return f"Top diseases for {age_group}:\n{diseases}"
        return f"No data found for {age_group}"
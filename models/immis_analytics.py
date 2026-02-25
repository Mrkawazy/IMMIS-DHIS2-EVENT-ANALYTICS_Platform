import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

class IMMISAnalyticsEngine:
    def __init__(self, df, diagnosis_field, age_group_field=None, outcome_field=None, 
                 los_field=None, admission_field=None, discharge_field=None):
        self.df = df.copy()
        self.diagnosis_field = diagnosis_field
        self.age_group_field = age_group_field
        self.outcome_field = outcome_field
        self.los_field = los_field
        self.admission_field = admission_field
        self.discharge_field = discharge_field
        
        if admission_field and discharge_field:
            self._calculate_los()
    
    def _calculate_los(self):
        try:
            self.df['admission_date'] = pd.to_datetime(self.df[self.admission_field], errors='coerce')
            self.df['discharge_date'] = pd.to_datetime(self.df[self.discharge_field], errors='coerce')
            self.df['length_of_stay'] = (self.df['discharge_date'] - self.df['admission_date']).dt.days
            self.df['length_of_stay'] = self.df['length_of_stay'].clip(lower=0)
        except:
            self.df['length_of_stay'] = 0
    
    def get_top_diseases_by_age_group(self, age_group, n=10):
        if self.age_group_field:
            age_df = self.df[self.df[self.age_group_field] == age_group]
        else:
            age_df = self.df
        
        if age_df.empty:
            return pd.DataFrame()
        
        top_diseases = age_df[self.diagnosis_field].value_counts().head(n).reset_index()
        top_diseases.columns = ['Disease/Condition', 'Cases']
        top_diseases['Rank'] = range(1, len(top_diseases) + 1)
        top_diseases = top_diseases[['Rank', 'Disease/Condition', 'Cases']]
        
        return top_diseases
    
    def get_top_mortality_by_age_group(self, age_group, n=10):
        if not self.outcome_field:
            return pd.DataFrame()
        
        deaths = self.df[self.df[self.outcome_field].str.contains('died|dead|deceased|expired', 
                                                                   case=False, na=False)]
        
        if self.age_group_field:
            deaths = deaths[deaths[self.age_group_field] == age_group]
        
        if deaths.empty:
            return pd.DataFrame()
        
        top_mortality = deaths[self.diagnosis_field].value_counts().head(n).reset_index()
        top_mortality.columns = ['Disease/Condition', 'Deaths']
        top_mortality['Rank'] = range(1, len(top_mortality) + 1)
        top_mortality = top_mortality[['Rank', 'Disease/Condition', 'Deaths']]
        
        return top_mortality
    
    def get_top_longest_stay(self, n=10):
        if 'length_of_stay' not in self.df.columns:
            return pd.DataFrame()
        
        los_stats = self.df.groupby(self.diagnosis_field).agg({
            'length_of_stay': ['sum', 'count']
        }).reset_index()
        
        los_stats.columns = ['Disease/Condition', 'Stay_Days', 'Cases']
        los_stats['Average_Stay_Days'] = (los_stats['Stay_Days'] / los_stats['Cases']).round(1)
        los_stats = los_stats.sort_values('Stay_Days', ascending=False).head(n)
        los_stats['Rank'] = range(1, len(los_stats) + 1)
        los_stats = los_stats[['Rank', 'Disease/Condition', 'Stay_Days', 'Cases', 'Average_Stay_Days']]
        
        return los_stats
    
    def generate_immis_report(self):
        report = {}
        
        age_groups = ['Under 1 Year', '1-4 years', '5 years and over', 'All Age Groups']
        
        report['top_diseases'] = {}
        for age_group in age_groups:
            report['top_diseases'][age_group] = self.get_top_diseases_by_age_group(age_group)
        
        if self.outcome_field:
            report['top_mortality'] = {}
            for age_group in age_groups:
                report['top_mortality'][age_group] = self.get_top_mortality_by_age_group(age_group)
        
        report['longest_stay'] = self.get_top_longest_stay()
        
        report['summary'] = {
            'total_cases': len(self.df),
            'total_deaths': len(self.df[self.df[self.outcome_field].str.contains('died|dead|deceased|expired', 
                                                                                 case=False, na=False)]) if self.outcome_field else 0,
            'total_stay_days': self.df['length_of_stay'].sum() if 'length_of_stay' in self.df.columns else 0,
            'avg_los': self.df['length_of_stay'].mean() if 'length_of_stay' in self.df.columns else 0
        }
        
        return report
    
    def create_immis_visualizations(self, report):
        figs = {}
        
        if 'Under 1 Year' in report['top_diseases'] and not report['top_diseases']['Under 1 Year'].empty:
            df = report['top_diseases']['Under 1 Year'].head(10)
            fig = px.bar(
                df,
                x='Cases',
                y='Disease/Condition',
                orientation='h',
                title='Figure 6.1: Top Ten Diseases/Conditions, Under 1 Year',
                text='Cases',
                color='Cases',
                color_continuous_scale='viridis'
            )
            fig.update_layout(yaxis={'categoryorder': 'total ascending'}, height=500, margin=dict(l=200))
            fig.update_traces(textposition='outside')
            figs['fig_6_1'] = fig
        
        if '1-4 years' in report['top_diseases'] and not report['top_diseases']['1-4 years'].empty:
            df = report['top_diseases']['1-4 years'].head(10)
            fig = px.bar(
                df,
                x='Cases',
                y='Disease/Condition',
                orientation='h',
                title='Figure 6.2: Top Ten Diseases/Conditions, 1-4 Years',
                text='Cases',
                color='Cases',
                color_continuous_scale='plasma'
            )
            fig.update_layout(yaxis={'categoryorder': 'total ascending'}, height=500, margin=dict(l=200))
            fig.update_traces(textposition='outside')
            figs['fig_6_2'] = fig
        
        if '5 years and over' in report['top_diseases'] and not report['top_diseases']['5 years and over'].empty:
            df = report['top_diseases']['5 years and over'].head(10)
            fig = px.bar(
                df,
                x='Cases',
                y='Disease/Condition',
                orientation='h',
                title='Figure 6.3: Top Ten Diseases/Conditions, 5 Years and Over',
                text='Cases',
                color='Cases',
                color_continuous_scale='magma'
            )
            fig.update_layout(yaxis={'categoryorder': 'total ascending'}, height=500, margin=dict(l=200))
            fig.update_traces(textposition='outside')
            figs['fig_6_3'] = fig
        
        if 'All Age Groups' in report['top_diseases'] and not report['top_diseases']['All Age Groups'].empty:
            df = report['top_diseases']['All Age Groups'].head(10)
            fig = px.bar(
                df,
                x='Cases',
                y='Disease/Condition',
                orientation='h',
                title='Figure 6.4: Top Ten Diseases/Conditions, All Age Groups',
                text='Cases',
                color='Cases',
                color_continuous_scale='inferno'
            )
            fig.update_layout(yaxis={'categoryorder': 'total ascending'}, height=500, margin=dict(l=200))
            fig.update_traces(textposition='outside')
            figs['fig_6_4'] = fig
        
        if 'top_mortality' in report:
            if 'Under 1 Year' in report['top_mortality'] and not report['top_mortality']['Under 1 Year'].empty:
                df = report['top_mortality']['Under 1 Year'].head(10)
                fig = px.bar(
                    df,
                    x='Deaths',
                    y='Disease/Condition',
                    orientation='h',
                    title='Figure 6.5: Top Ten Causes of Mortality, Under 1 Year',
                    text='Deaths',
                    color='Deaths',
                    color_continuous_scale='reds'
                )
                fig.update_layout(yaxis={'categoryorder': 'total ascending'}, height=500, margin=dict(l=200))
                fig.update_traces(textposition='outside')
                figs['fig_6_5'] = fig
            
            if '1-4 years' in report['top_mortality'] and not report['top_mortality']['1-4 years'].empty:
                df = report['top_mortality']['1-4 years'].head(10)
                fig = px.bar(
                    df,
                    x='Deaths',
                    y='Disease/Condition',
                    orientation='h',
                    title='Figure 6.6: Top Ten Causes of Mortality, 1-4 Years',
                    text='Deaths',
                    color='Deaths',
                    color_continuous_scale='reds'
                )
                fig.update_layout(yaxis={'categoryorder': 'total ascending'}, height=500, margin=dict(l=200))
                fig.update_traces(textposition='outside')
                figs['fig_6_6'] = fig
            
            if '5 years and over' in report['top_mortality'] and not report['top_mortality']['5 years and over'].empty:
                df = report['top_mortality']['5 years and over'].head(10)
                fig = px.bar(
                    df,
                    x='Deaths',
                    y='Disease/Condition',
                    orientation='h',
                    title='Figure 6.7: Top Ten Causes of Mortality, 5 Years and Over',
                    text='Deaths',
                    color='Deaths',
                    color_continuous_scale='reds'
                )
                fig.update_layout(yaxis={'categoryorder': 'total ascending'}, height=500, margin=dict(l=200))
                fig.update_traces(textposition='outside')
                figs['fig_6_7'] = fig
            
            if 'All Age Groups' in report['top_mortality'] and not report['top_mortality']['All Age Groups'].empty:
                df = report['top_mortality']['All Age Groups'].head(10)
                fig = px.bar(
                    df,
                    x='Deaths',
                    y='Disease/Condition',
                    orientation='h',
                    title='Figure 6.8: Top Ten Causes of Mortality, All Age Groups',
                    text='Deaths',
                    color='Deaths',
                    color_continuous_scale='reds'
                )
                fig.update_layout(yaxis={'categoryorder': 'total ascending'}, height=500, margin=dict(l=200))
                fig.update_traces(textposition='outside')
                figs['fig_6_8'] = fig
        
        if report.get('longest_stay') is not None and not report['longest_stay'].empty:
            df = report['longest_stay'].head(10)
            fig = make_subplots(
                rows=1, cols=2,
                subplot_titles=('Total Stay Days', 'Average Stay Days'),
                shared_yaxes=True
            )
            
            fig.add_trace(
                go.Bar(x=df['Stay_Days'], y=df['Disease/Condition'], 
                       orientation='h', name='Total Days', marker_color='lightblue'),
                row=1, col=1
            )
            
            fig.add_trace(
                go.Bar(x=df['Average_Stay_Days'], y=df['Disease/Condition'], 
                       orientation='h', name='Avg Days', marker_color='lightgreen'),
                row=1, col=2
            )
            
            fig.update_layout(
                title='Figure 6.9: Top Ten Causes of Longest Hospital Stay',
                height=600,
                showlegend=False,
                margin=dict(l=200)
            )
            
            figs['fig_6_9'] = fig
        
        return figs
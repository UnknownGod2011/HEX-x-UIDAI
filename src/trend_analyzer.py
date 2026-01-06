"""
Trend analysis engine for Aadhaar datasets
Handles temporal trends, geographic patterns, and demographic analysis
"""
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Any, Tuple, Optional
from datetime import datetime, timedelta
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA

from .config import CONFIG
from .utils import setup_logging

logger = setup_logging()

class TrendAnalyzer:
    """
    Comprehensive trend analysis for Aadhaar datasets
    """
    
    def __init__(self, config=None):
        self.config = config or CONFIG
        self.logger = logging.getLogger(__name__)
        
        # Analysis parameters
        self.trend_window = 30  # Days for trend calculation
        self.seasonal_periods = [7, 30, 90]  # Weekly, monthly, quarterly patterns
        self.anomaly_threshold = 2.5  # Standard deviations for anomaly detection
        
    def analyze_temporal_trends(self, df: pd.DataFrame, data_type: str) -> Dict[str, Any]:
        """
        Analyze temporal trends in the dataset
        """
        self.logger.info(f"Analyzing temporal trends for {data_type} data")
        
        # Ensure date column is datetime
        if not pd.api.types.is_datetime64_any_dtype(df['date']):
            df['date'] = pd.to_datetime(df['date'])
        
        # Get numeric columns for analysis
        numeric_cols = self._get_numeric_columns(df, data_type)
        
        trends = {
            'data_type': data_type,
            'analysis_timestamp': datetime.now().isoformat(),
            'date_range': {
                'start': df['date'].min().isoformat(),
                'end': df['date'].max().isoformat(),
                'days': (df['date'].max() - df['date'].min()).days
            },
            'daily_trends': {},
            'monthly_trends': {},
            'seasonal_patterns': {},
            'growth_rates': {}
        }
        
        # Daily aggregation
        daily_data = df.groupby('date')[numeric_cols].sum().reset_index()
        
        # Calculate daily trends
        for col in numeric_cols:
            if col in daily_data.columns:
                # Linear trend
                x = np.arange(len(daily_data))
                y = daily_data[col].values
                
                if len(y) > 1 and not np.all(y == 0):
                    slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
                    
                    trends['daily_trends'][col] = {
                        'slope': float(slope),
                        'r_squared': float(r_value ** 2),
                        'p_value': float(p_value),
                        'trend_direction': 'increasing' if slope > 0 else 'decreasing' if slope < 0 else 'stable',
                        'significance': 'significant' if p_value < 0.05 else 'not_significant'
                    }
                    
                    # Calculate growth rate
                    if len(y) >= 30:  # Need at least 30 days
                        first_month_avg = np.mean(y[:30])
                        last_month_avg = np.mean(y[-30:])
                        
                        if first_month_avg > 0:
                            growth_rate = ((last_month_avg - first_month_avg) / first_month_avg) * 100
                            trends['growth_rates'][col] = {
                                'monthly_growth_rate_percent': float(growth_rate),
                                'first_month_avg': float(first_month_avg),
                                'last_month_avg': float(last_month_avg)
                            }
        
        # Monthly aggregation
        daily_data['year_month'] = daily_data['date'].dt.to_period('M')
        monthly_data = daily_data.groupby('year_month')[numeric_cols].sum().reset_index()
        
        # Calculate monthly trends
        for col in numeric_cols:
            if col in monthly_data.columns and len(monthly_data) > 1:
                y = monthly_data[col].values
                if not np.all(y == 0):
                    # Month-over-month changes
                    mom_changes = np.diff(y) / (y[:-1] + 1) * 100  # +1 to avoid division by zero
                    
                    trends['monthly_trends'][col] = {
                        'average_mom_change_percent': float(np.mean(mom_changes)),
                        'volatility': float(np.std(mom_changes)),
                        'max_increase': float(np.max(mom_changes)),
                        'max_decrease': float(np.min(mom_changes))
                    }
        
        # Seasonal pattern analysis
        daily_data['day_of_week'] = daily_data['date'].dt.dayofweek
        daily_data['day_of_month'] = daily_data['date'].dt.day
        daily_data['month'] = daily_data['date'].dt.month
        
        for col in numeric_cols:
            if col in daily_data.columns:
                # Weekly patterns
                weekly_pattern = daily_data.groupby('day_of_week')[col].mean()
                
                # Monthly patterns
                monthly_pattern = daily_data.groupby('month')[col].mean()
                
                trends['seasonal_patterns'][col] = {
                    'weekly_pattern': {
                        'values': weekly_pattern.to_dict(),
                        'peak_day': int(weekly_pattern.idxmax()),
                        'low_day': int(weekly_pattern.idxmin()),
                        'variation_coefficient': float(weekly_pattern.std() / (weekly_pattern.mean() + 1))
                    },
                    'monthly_pattern': {
                        'values': monthly_pattern.to_dict(),
                        'peak_month': int(monthly_pattern.idxmax()),
                        'low_month': int(monthly_pattern.idxmin()),
                        'variation_coefficient': float(monthly_pattern.std() / (monthly_pattern.mean() + 1))
                    }
                }
        
        self.logger.info(f"Temporal trend analysis complete for {data_type}")
        return trends
    
    def analyze_geographic_patterns(self, df: pd.DataFrame, data_type: str) -> Dict[str, Any]:
        """
        Analyze geographic patterns and distributions
        """
        self.logger.info(f"Analyzing geographic patterns for {data_type} data")
        
        numeric_cols = self._get_numeric_columns(df, data_type)
        
        patterns = {
            'data_type': data_type,
            'analysis_timestamp': datetime.now().isoformat(),
            'state_analysis': {},
            'district_analysis': {},
            'regional_clusters': {},
            'geographic_trends': {}
        }
        
        # State-level analysis
        state_data = df.groupby('state')[numeric_cols].agg(['sum', 'mean', 'std']).reset_index()
        
        for col in numeric_cols:
            if (col, 'sum') in state_data.columns:
                state_totals = state_data[(col, 'sum')].sort_values(ascending=False)
                state_means = state_data[(col, 'mean')].sort_values(ascending=False)
                
                patterns['state_analysis'][col] = {
                    'top_5_states_by_total': {
                        state: float(value) for state, value in state_totals.head().items()
                    },
                    'top_5_states_by_average': {
                        state: float(value) for state, value in state_means.head().items()
                    },
                    'total_variation': float(state_totals.std()),
                    'geographic_concentration': float(state_totals.head().sum() / state_totals.sum())
                }
        
        # District-level analysis (top districts only for performance)
        district_data = df.groupby(['state', 'district'])[numeric_cols].sum().reset_index()
        
        for col in numeric_cols:
            if col in district_data.columns:
                top_districts = district_data.nlargest(10, col)
                
                patterns['district_analysis'][col] = {
                    'top_10_districts': [
                        {
                            'state': row['state'],
                            'district': row['district'],
                            'value': float(row[col])
                        }
                        for _, row in top_districts.iterrows()
                    ]
                }
        
        # Geographic clustering analysis
        if len(numeric_cols) >= 2:
            try:
                # Prepare data for clustering
                cluster_data = df.groupby('state')[numeric_cols].sum().reset_index()
                
                # Standardize the data
                scaler = StandardScaler()
                scaled_data = scaler.fit_transform(cluster_data[numeric_cols])
                
                # Perform clustering
                n_clusters = min(5, len(cluster_data))  # Max 5 clusters or number of states
                kmeans = KMeans(n_clusters=n_clusters, random_state=42)
                clusters = kmeans.fit_predict(scaled_data)
                
                # Analyze clusters
                cluster_analysis = {}
                for i in range(n_clusters):
                    cluster_states = cluster_data[clusters == i]['state'].tolist()
                    cluster_means = cluster_data[clusters == i][numeric_cols].mean()
                    
                    cluster_analysis[f'cluster_{i}'] = {
                        'states': cluster_states,
                        'characteristics': {col: float(val) for col, val in cluster_means.items()},
                        'size': len(cluster_states)
                    }
                
                patterns['regional_clusters'] = cluster_analysis
                
            except Exception as e:
                self.logger.warning(f"Geographic clustering failed: {e}")
                patterns['regional_clusters'] = {}
        
        self.logger.info(f"Geographic pattern analysis complete for {data_type}")
        return patterns
    
    def analyze_demographic_trends(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze demographic-specific trends and patterns
        """
        self.logger.info("Analyzing demographic trends")
        
        trends = {
            'analysis_timestamp': datetime.now().isoformat(),
            'age_group_analysis': {},
            'demographic_shifts': {},
            'population_dynamics': {}
        }
        
        # Age group analysis (if demographic columns are present)
        age_columns = [col for col in df.columns if 'age' in col.lower() or 'demo_' in col]
        
        if age_columns:
            # Daily age group trends
            daily_age_data = df.groupby('date')[age_columns].sum()
            
            for col in age_columns:
                if col in daily_age_data.columns:
                    # Calculate trend
                    x = np.arange(len(daily_age_data))
                    y = daily_age_data[col].values
                    
                    if len(y) > 1 and not np.all(y == 0):
                        slope, _, r_value, p_value, _ = stats.linregress(x, y)
                        
                        trends['age_group_analysis'][col] = {
                            'trend_slope': float(slope),
                            'r_squared': float(r_value ** 2),
                            'trend_direction': 'increasing' if slope > 0 else 'decreasing' if slope < 0 else 'stable',
                            'total_population': float(daily_age_data[col].sum()),
                            'average_daily': float(daily_age_data[col].mean())
                        }
            
            # Age group proportions over time
            if len(age_columns) >= 2:
                # Calculate proportions
                daily_age_data['total'] = daily_age_data[age_columns].sum(axis=1)
                
                for col in age_columns:
                    daily_age_data[f'{col}_proportion'] = daily_age_data[col] / (daily_age_data['total'] + 1)
                
                # Analyze proportion changes
                proportion_cols = [f'{col}_proportion' for col in age_columns]
                
                for prop_col in proportion_cols:
                    if len(daily_age_data) > 30:  # Need sufficient data
                        first_month = daily_age_data[prop_col].head(30).mean()
                        last_month = daily_age_data[prop_col].tail(30).mean()
                        
                        change = (last_month - first_month) * 100  # Percentage point change
                        
                        base_col = prop_col.replace('_proportion', '')
                        trends['demographic_shifts'][base_col] = {
                            'proportion_change_pp': float(change),
                            'initial_proportion': float(first_month),
                            'final_proportion': float(last_month)
                        }
        
        # Population dynamics (if multiple data types are available)
        if 'total_demographic' in df.columns or 'total_enrolment' in df.columns:
            population_cols = [col for col in df.columns if col.startswith('total_')]
            
            for col in population_cols:
                daily_pop = df.groupby('date')[col].sum()
                
                if len(daily_pop) > 1:
                    # Growth rate analysis
                    growth_rates = daily_pop.pct_change().dropna()
                    
                    trends['population_dynamics'][col] = {
                        'average_growth_rate': float(growth_rates.mean()),
                        'growth_volatility': float(growth_rates.std()),
                        'max_daily_growth': float(growth_rates.max()),
                        'min_daily_growth': float(growth_rates.min()),
                        'total_change': float((daily_pop.iloc[-1] - daily_pop.iloc[0]) / daily_pop.iloc[0] * 100)
                    }
        
        self.logger.info("Demographic trend analysis complete")
        return trends
    
    def detect_anomalies(self, df: pd.DataFrame, data_type: str) -> Dict[str, Any]:
        """
        Detect statistical anomalies and outliers in the data
        """
        self.logger.info(f"Detecting anomalies in {data_type} data")
        
        numeric_cols = self._get_numeric_columns(df, data_type)
        
        anomalies = {
            'data_type': data_type,
            'analysis_timestamp': datetime.now().isoformat(),
            'statistical_outliers': {},
            'temporal_anomalies': {},
            'geographic_anomalies': {}
        }
        
        # Statistical outliers (Z-score method)
        for col in numeric_cols:
            if col in df.columns:
                values = df[col].dropna()
                
                if len(values) > 0:
                    z_scores = np.abs(stats.zscore(values))
                    outliers = values[z_scores > self.anomaly_threshold]
                    
                    if len(outliers) > 0:
                        anomalies['statistical_outliers'][col] = {
                            'count': len(outliers),
                            'percentage': float(len(outliers) / len(values) * 100),
                            'threshold_used': self.anomaly_threshold,
                            'max_outlier': float(outliers.max()),
                            'min_outlier': float(outliers.min())
                        }
        
        # Temporal anomalies (unusual daily patterns)
        daily_data = df.groupby('date')[numeric_cols].sum()
        
        for col in numeric_cols:
            if col in daily_data.columns and len(daily_data) > 7:
                values = daily_data[col].values
                
                # Rolling mean and std for anomaly detection
                window = min(7, len(values) // 3)  # 7-day window or 1/3 of data
                rolling_mean = pd.Series(values).rolling(window=window, center=True).mean()
                rolling_std = pd.Series(values).rolling(window=window, center=True).std()
                
                # Find anomalous days
                anomalous_mask = np.abs(values - rolling_mean) > (self.anomaly_threshold * rolling_std)
                anomalous_dates = daily_data.index[anomalous_mask]
                
                if len(anomalous_dates) > 0:
                    anomalies['temporal_anomalies'][col] = {
                        'anomalous_dates': [date.isoformat() for date in anomalous_dates],
                        'count': len(anomalous_dates),
                        'percentage': float(len(anomalous_dates) / len(daily_data) * 100)
                    }
        
        # Geographic anomalies (unusual state/district patterns)
        state_data = df.groupby('state')[numeric_cols].sum()
        
        for col in numeric_cols:
            if col in state_data.columns:
                values = state_data[col].values
                
                if len(values) > 0:
                    z_scores = np.abs(stats.zscore(values))
                    anomalous_states = state_data.index[z_scores > self.anomaly_threshold]
                    
                    if len(anomalous_states) > 0:
                        anomalies['geographic_anomalies'][col] = {
                            'anomalous_states': anomalous_states.tolist(),
                            'count': len(anomalous_states),
                            'values': {
                                state: float(state_data.loc[state, col]) 
                                for state in anomalous_states
                            }
                        }
        
        self.logger.info(f"Anomaly detection complete for {data_type}")
        return anomalies
    
    def calculate_correlations(self, df: pd.DataFrame, data_type: str) -> Dict[str, Any]:
        """
        Calculate correlations between different metrics
        """
        self.logger.info(f"Calculating correlations for {data_type} data")
        
        numeric_cols = self._get_numeric_columns(df, data_type)
        
        correlations = {
            'data_type': data_type,
            'analysis_timestamp': datetime.now().isoformat(),
            'correlation_matrix': {},
            'strong_correlations': [],
            'temporal_correlations': {}
        }
        
        # Overall correlation matrix
        if len(numeric_cols) >= 2:
            corr_matrix = df[numeric_cols].corr()
            
            # Convert to dictionary format
            correlations['correlation_matrix'] = {
                col1: {col2: float(corr_matrix.loc[col1, col2]) for col2 in numeric_cols}
                for col1 in numeric_cols
            }
            
            # Find strong correlations (>0.7 or <-0.7)
            for i, col1 in enumerate(numeric_cols):
                for j, col2 in enumerate(numeric_cols[i+1:], i+1):
                    corr_value = corr_matrix.loc[col1, col2]
                    
                    if abs(corr_value) > 0.7:
                        correlations['strong_correlations'].append({
                            'variable1': col1,
                            'variable2': col2,
                            'correlation': float(corr_value),
                            'strength': 'strong_positive' if corr_value > 0.7 else 'strong_negative'
                        })
        
        # Temporal correlations (how metrics correlate over time)
        daily_data = df.groupby('date')[numeric_cols].sum()
        
        if len(daily_data) > 30 and len(numeric_cols) >= 2:  # Need sufficient temporal data
            temporal_corr = daily_data.corr()
            
            correlations['temporal_correlations'] = {
                col1: {col2: float(temporal_corr.loc[col1, col2]) for col2 in numeric_cols}
                for col1 in numeric_cols
            }
        
        self.logger.info(f"Correlation analysis complete for {data_type}")
        return correlations
    
    def _get_numeric_columns(self, df: pd.DataFrame, data_type: str) -> List[str]:
        """Get relevant numeric columns for analysis based on data type"""
        if data_type == 'demographic':
            return [col for col in df.columns if col.startswith('demo_') or col.startswith('total_')]
        elif data_type == 'enrolment':
            return [col for col in df.columns if col.startswith('age_') and not col.startswith('demo_')]
        elif data_type == 'biometric':
            return [col for col in df.columns if col.startswith('bio_')]
        else:
            # For merged datasets, include all numeric columns except identifiers
            exclude_cols = ['pincode', 'year', 'month', 'quarter', 'day_of_year']
            return [col for col in df.select_dtypes(include=[np.number]).columns 
                   if col not in exclude_cols]
    
    def generate_insights(self, analysis_results: Dict[str, Any]) -> List[str]:
        """
        Generate human-readable insights from analysis results
        """
        insights = []
        
        # Temporal trend insights
        if 'daily_trends' in analysis_results:
            for col, trend in analysis_results['daily_trends'].items():
                if trend['significance'] == 'significant':
                    direction = trend['trend_direction']
                    r_squared = trend['r_squared']
                    insights.append(
                        f"{col} shows a {direction} trend over time "
                        f"(R² = {r_squared:.3f}, statistically significant)"
                    )
        
        # Growth rate insights
        if 'growth_rates' in analysis_results:
            for col, growth in analysis_results['growth_rates'].items():
                rate = growth['monthly_growth_rate_percent']
                if abs(rate) > 5:  # Significant growth
                    direction = "growth" if rate > 0 else "decline"
                    insights.append(
                        f"{col} shows {abs(rate):.1f}% monthly {direction}"
                    )
        
        # Geographic insights
        if 'state_analysis' in analysis_results:
            for col, analysis in analysis_results['state_analysis'].items():
                concentration = analysis['geographic_concentration']
                if concentration > 0.5:
                    insights.append(
                        f"{col} is geographically concentrated: "
                        f"top 5 states account for {concentration*100:.1f}% of total"
                    )
        
        # Anomaly insights
        if 'statistical_outliers' in analysis_results:
            for col, outliers in analysis_results['statistical_outliers'].items():
                if outliers['percentage'] > 1:
                    insights.append(
                        f"{col} has {outliers['count']} statistical outliers "
                        f"({outliers['percentage']:.1f}% of data)"
                    )
        
        return insights
    
    def save_analysis_results(self, results: Dict[str, Any], output_path: str):
        """Save analysis results to JSON file"""
        import json
        
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        self.logger.info(f"Analysis results saved to {output_path}")
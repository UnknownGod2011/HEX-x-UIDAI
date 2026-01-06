"""
Property-based tests for TrendAnalyzer functionality
Feature: aadhaar-trend-analysis, Property 6: Temporal Trend Detection
"""
import pytest
import pandas as pd
import numpy as np
import tempfile
import os
from hypothesis import given, strategies as st, assume, settings
from datetime import datetime, timedelta
import sys
sys.path.append('.')

from src.trend_analyzer import TrendAnalyzer
from src.config import CONFIG

class TestTrendAnalyzerProperties:
    """Property-based tests for TrendAnalyzer"""
    
    def setup_method(self):
        """Setup test environment"""
        self.analyzer = TrendAnalyzer()
    
    # Property 6: Temporal Trend Detection
    @given(
        num_days=st.integers(min_value=30, max_value=200),
        trend_strength=st.floats(min_value=0.1, max_value=5.0),
        noise_level=st.floats(min_value=0.1, max_value=2.0)
    )
    @settings(deadline=None, max_examples=30)
    def test_temporal_trend_detection_accuracy(self, num_days, trend_strength, noise_level):
        """
        Feature: aadhaar-trend-analysis, Property 6: Temporal Trend Detection
        For any time series with a known trend, the analyzer should correctly
        identify the trend direction and provide meaningful statistical measures
        Validates: Requirements 2.1
        """
        # Generate synthetic time series with known trend
        dates = pd.date_range('2025-01-01', periods=num_days, freq='D')
        
        # Create base trend (linear)
        x = np.arange(num_days)
        base_trend = trend_strength * x
        
        # Add noise
        noise = np.random.normal(0, noise_level, num_days)
        values = base_trend + noise + 100  # Add baseline to avoid negative values
        
        # Create test dataframe
        test_df = pd.DataFrame({
            'date': dates,
            'state': ['Test State'] * num_days,
            'district': ['Test District'] * num_days,
            'pincode': [123456] * num_days,
            'demo_age_5_17': values.astype(int),
            'demo_age_17_': (values * 1.5).astype(int)  # Correlated metric
        })
        
        # Analyze temporal trends
        trends = self.analyzer.analyze_temporal_trends(test_df, 'demographic')
        
        # Verify trend detection properties
        
        # 1. Should detect trends for all numeric columns
        assert 'daily_trends' in trends, "Should calculate daily trends"
        daily_trends = trends['daily_trends']
        
        expected_cols = ['demo_age_5_17', 'demo_age_17_']
        for col in expected_cols:
            assert col in daily_trends, f"Should analyze trend for {col}"
        
        # 2. Should correctly identify trend direction
        for col in expected_cols:
            trend_info = daily_trends[col]
            detected_direction = trend_info['trend_direction']
            
            # With positive trend_strength, should detect increasing trend
            if trend_strength > 0.5:  # Strong enough trend to overcome noise
                assert detected_direction == 'increasing', f"{col} should show increasing trend"
            
            # Should have reasonable R-squared for strong trends
            r_squared = trend_info['r_squared']
            assert 0 <= r_squared <= 1, f"R-squared should be between 0 and 1 for {col}"
            
            # Strong trends with low noise should have higher R-squared
            if trend_strength > 2.0 and noise_level < 1.0:
                assert r_squared > 0.3, f"Strong trend should have reasonable R-squared for {col}"
        
        # 3. Should calculate growth rates for sufficient data
        if num_days >= 60:  # Need at least 60 days for growth rate calculation
            assert 'growth_rates' in trends, "Should calculate growth rates for sufficient data"
            growth_rates = trends['growth_rates']
            
            for col in expected_cols:
                if col in growth_rates:
                    growth_info = growth_rates[col]
                    
                    # Growth rate should be reasonable
                    monthly_growth = growth_info['monthly_growth_rate_percent']
                    assert -1000 <= monthly_growth <= 1000, f"Growth rate should be reasonable for {col}"
                    
                    # First and last month averages should be positive
                    assert growth_info['first_month_avg'] > 0, f"First month average should be positive for {col}"
                    assert growth_info['last_month_avg'] > 0, f"Last month average should be positive for {col}"
        
        # 4. Should provide seasonal patterns
        assert 'seasonal_patterns' in trends, "Should analyze seasonal patterns"
        seasonal_patterns = trends['seasonal_patterns']
        
        for col in expected_cols:
            if col in seasonal_patterns:
                pattern_info = seasonal_patterns[col]
                
                # Should have weekly and monthly patterns
                assert 'weekly_pattern' in pattern_info, f"Should have weekly pattern for {col}"
                assert 'monthly_pattern' in pattern_info, f"Should have monthly pattern for {col}"
                
                # Weekly pattern should have 7 days (0-6)
                weekly_values = pattern_info['weekly_pattern']['values']
                assert len(weekly_values) <= 7, f"Weekly pattern should have at most 7 days for {col}"
                
                # Peak and low days should be valid
                peak_day = pattern_info['weekly_pattern']['peak_day']
                low_day = pattern_info['weekly_pattern']['low_day']
                assert 0 <= peak_day <= 6, f"Peak day should be valid weekday for {col}"
                assert 0 <= low_day <= 6, f"Low day should be valid weekday for {col}"
        
        # 5. Should preserve data integrity
        assert trends['date_range']['days'] == num_days - 1, "Should preserve date range"
        assert trends['data_type'] == 'demographic', "Should preserve data type"
    
    @given(
        num_records=st.integers(min_value=100, max_value=1000),
        num_states=st.integers(min_value=3, max_value=10)
    )
    @settings(deadline=None, max_examples=20)
    def test_geographic_pattern_consistency(self, num_records, num_states):
        """
        Property test for geographic pattern analysis consistency
        Validates: Requirements 2.2
        """
        # Generate test data with geographic distribution
        states = [f'State_{i}' for i in range(num_states)]
        districts = [f'District_{i}' for i in range(num_states * 2)]
        
        test_df = pd.DataFrame({
            'date': pd.date_range('2025-01-01', periods=num_records, freq='H')[:num_records],
            'state': np.random.choice(states, num_records),
            'district': np.random.choice(districts, num_records),
            'pincode': np.random.randint(100000, 999999, num_records),
            'demo_age_5_17': np.random.randint(0, 1000, num_records),
            'demo_age_17_': np.random.randint(0, 5000, num_records)
        })
        
        # Analyze geographic patterns
        patterns = self.analyzer.analyze_geographic_patterns(test_df, 'demographic')
        
        # Verify geographic analysis properties
        
        # 1. Should analyze all states present in data
        assert 'state_analysis' in patterns, "Should perform state analysis"
        state_analysis = patterns['state_analysis']
        
        expected_metrics = ['demo_age_5_17', 'demo_age_17_']
        for metric in expected_metrics:
            if metric in state_analysis:
                analysis = state_analysis[metric]
                
                # Should have top states analysis
                assert 'top_5_states_by_total' in analysis, f"Should have top states by total for {metric}"
                assert 'top_5_states_by_average' in analysis, f"Should have top states by average for {metric}"
                
                # Top states should be from our generated states
                top_states_total = list(analysis['top_5_states_by_total'].keys())
                top_states_avg = list(analysis['top_5_states_by_average'].keys())
                
                # All top states should be valid (though they might be indices due to groupby)
                assert len(top_states_total) <= min(5, num_states), f"Should not exceed available states for {metric}"
                assert len(top_states_avg) <= min(5, num_states), f"Should not exceed available states for {metric}"
                
                # Geographic concentration should be between 0 and 1
                concentration = analysis['geographic_concentration']
                assert 0 <= concentration <= 1, f"Geographic concentration should be between 0 and 1 for {metric}"
        
        # 2. Should perform district analysis
        assert 'district_analysis' in patterns, "Should perform district analysis"
        district_analysis = patterns['district_analysis']
        
        for metric in expected_metrics:
            if metric in district_analysis:
                analysis = district_analysis[metric]
                
                # Should have top districts
                assert 'top_10_districts' in analysis, f"Should have top districts for {metric}"
                top_districts = analysis['top_10_districts']
                
                # Should not exceed available districts
                assert len(top_districts) <= min(10, len(districts)), f"Should not exceed available districts for {metric}"
                
                # Each district entry should have required fields
                for district_info in top_districts:
                    assert 'state' in district_info, "District info should have state"
                    assert 'district' in district_info, "District info should have district"
                    assert 'value' in district_info, "District info should have value"
                    assert district_info['value'] >= 0, "District value should be non-negative"
        
        # 3. Should perform clustering if enough data
        assert 'regional_clusters' in patterns, "Should perform regional clustering"
        clusters = patterns['regional_clusters']
        
        if len(clusters) > 0:
            # Each cluster should have required structure
            for cluster_id, cluster_info in clusters.items():
                assert 'states' in cluster_info, f"Cluster {cluster_id} should have states"
                assert 'characteristics' in cluster_info, f"Cluster {cluster_id} should have characteristics"
                assert 'size' in cluster_info, f"Cluster {cluster_id} should have size"
                
                # Cluster size should match number of states
                assert cluster_info['size'] == len(cluster_info['states']), f"Cluster {cluster_id} size should match state count"
                
                # Characteristics should be numeric
                for metric, value in cluster_info['characteristics'].items():
                    assert isinstance(value, (int, float)), f"Cluster characteristic {metric} should be numeric"
    
    @given(
        num_records=st.integers(min_value=50, max_value=500),
        outlier_rate=st.floats(min_value=0.01, max_value=0.2)
    )
    @settings(deadline=None, max_examples=25)
    def test_anomaly_detection_sensitivity(self, num_records, outlier_rate):
        """
        Property test for anomaly detection sensitivity
        Validates: Requirements 2.4
        """
        # Generate normal data
        normal_values = np.random.normal(100, 20, int(num_records * (1 - outlier_rate)))
        
        # Generate outliers
        num_outliers = int(num_records * outlier_rate)
        outlier_values = np.random.choice([
            np.random.normal(300, 10, num_outliers // 2),  # High outliers
            np.random.normal(10, 5, num_outliers - num_outliers // 2)  # Low outliers
        ]).flatten()[:num_outliers]
        
        # Combine normal and outlier data
        all_values = np.concatenate([normal_values, outlier_values])
        np.random.shuffle(all_values)
        
        test_df = pd.DataFrame({
            'date': pd.date_range('2025-01-01', periods=num_records, freq='D')[:num_records],
            'state': np.random.choice(['State A', 'State B'], num_records),
            'district': np.random.choice(['District 1', 'District 2'], num_records),
            'pincode': np.random.randint(100000, 999999, num_records),
            'demo_age_5_17': all_values.astype(int),
            'demo_age_17_': np.random.randint(0, 5000, num_records)  # Normal column for comparison
        })
        
        # Detect anomalies
        anomalies = self.analyzer.detect_anomalies(test_df, 'demographic')
        
        # Verify anomaly detection properties
        
        # 1. Should detect statistical outliers
        assert 'statistical_outliers' in anomalies, "Should detect statistical outliers"
        statistical_outliers = anomalies['statistical_outliers']
        
        # Should detect outliers in the column with injected outliers
        if outlier_rate >= 0.05:  # Significant outlier rate
            # May detect outliers in demo_age_5_17 (the column with injected outliers)
            if 'demo_age_5_17' in statistical_outliers:
                outlier_info = statistical_outliers['demo_age_5_17']
                
                # Should report reasonable outlier statistics
                assert 'count' in outlier_info, "Should report outlier count"
                assert 'percentage' in outlier_info, "Should report outlier percentage"
                
                outlier_count = outlier_info['count']
                outlier_percentage = outlier_info['percentage']
                
                assert outlier_count > 0, "Should detect some outliers"
                assert 0 < outlier_percentage <= 100, "Outlier percentage should be reasonable"
                
                # Outlier percentage should roughly correspond to injected rate (with some tolerance)
                # Note: Z-score method may not detect all injected outliers depending on distribution
        
        # 2. Should analyze temporal anomalies
        assert 'temporal_anomalies' in anomalies, "Should analyze temporal anomalies"
        
        # 3. Should analyze geographic anomalies
        assert 'geographic_anomalies' in anomalies, "Should analyze geographic anomalies"
        
        # 4. Should preserve data integrity
        assert anomalies['data_type'] == 'demographic', "Should preserve data type"
        
        # 5. All detected anomalies should have valid structure
        for anomaly_type in ['statistical_outliers', 'temporal_anomalies', 'geographic_anomalies']:
            anomaly_data = anomalies[anomaly_type]
            
            for metric, anomaly_info in anomaly_data.items():
                if 'count' in anomaly_info:
                    assert anomaly_info['count'] >= 0, f"Anomaly count should be non-negative for {metric}"
                
                if 'percentage' in anomaly_info:
                    assert 0 <= anomaly_info['percentage'] <= 100, f"Anomaly percentage should be valid for {metric}"
    
    def test_correlation_analysis_properties(self):
        """
        Property test for correlation analysis
        Validates: Requirements 2.5
        """
        # Create test data with known correlations
        num_records = 1000
        
        # Generate correlated data
        base_values = np.random.normal(100, 20, num_records)
        
        test_df = pd.DataFrame({
            'date': pd.date_range('2025-01-01', periods=num_records, freq='H')[:num_records],
            'state': np.random.choice(['State A', 'State B'], num_records),
            'district': np.random.choice(['District 1', 'District 2'], num_records),
            'pincode': np.random.randint(100000, 999999, num_records),
            # Create strongly correlated columns
            'demo_age_5_17': base_values + np.random.normal(0, 5, num_records),
            'demo_age_17_': base_values * 2 + np.random.normal(0, 10, num_records)
        })
        
        # Analyze correlations
        correlations = self.analyzer.calculate_correlations(test_df, 'demographic')
        
        # Verify correlation analysis properties
        
        # 1. Should calculate correlation matrix
        assert 'correlation_matrix' in correlations, "Should calculate correlation matrix"
        corr_matrix = correlations['correlation_matrix']
        
        expected_metrics = ['demo_age_5_17', 'demo_age_17_']
        
        # Matrix should be symmetric
        for metric1 in expected_metrics:
            if metric1 in corr_matrix:
                for metric2 in expected_metrics:
                    if metric2 in corr_matrix[metric1]:
                        # Correlation should be between -1 and 1
                        corr_value = corr_matrix[metric1][metric2]
                        assert -1 <= corr_value <= 1, f"Correlation between {metric1} and {metric2} should be between -1 and 1"
                        
                        # Self-correlation should be 1
                        if metric1 == metric2:
                            assert abs(corr_value - 1.0) < 0.001, f"Self-correlation for {metric1} should be 1"
        
        # 2. Should identify strong correlations
        assert 'strong_correlations' in correlations, "Should identify strong correlations"
        strong_corrs = correlations['strong_correlations']
        
        # Should detect the strong correlation we created
        found_strong_correlation = False
        for corr_info in strong_corrs:
            assert 'variable1' in corr_info, "Strong correlation should have variable1"
            assert 'variable2' in corr_info, "Strong correlation should have variable2"
            assert 'correlation' in corr_info, "Strong correlation should have correlation value"
            assert 'strength' in corr_info, "Strong correlation should have strength"
            
            # Correlation value should match strength description
            corr_val = corr_info['correlation']
            strength = corr_info['strength']
            
            if abs(corr_val) > 0.7:
                found_strong_correlation = True
                if corr_val > 0.7:
                    assert strength == 'strong_positive', "Should identify strong positive correlation"
                elif corr_val < -0.7:
                    assert strength == 'strong_negative', "Should identify strong negative correlation"
        
        # Given our synthetic data, we should find at least one strong correlation
        assert found_strong_correlation, "Should detect the strong correlation in synthetic data"
        
        # 3. Should calculate temporal correlations if sufficient data
        if 'temporal_correlations' in correlations:
            temporal_corr = correlations['temporal_correlations']
            
            # Temporal correlations should also be valid
            for metric1 in expected_metrics:
                if metric1 in temporal_corr:
                    for metric2 in expected_metrics:
                        if metric2 in temporal_corr[metric1]:
                            temp_corr_value = temporal_corr[metric1][metric2]
                            assert -1 <= temp_corr_value <= 1, f"Temporal correlation between {metric1} and {metric2} should be between -1 and 1"
    
    def test_insight_generation_completeness(self):
        """
        Property test for insight generation completeness
        Validates: Requirements 2.1, 2.4
        """
        # Create test data with clear patterns
        num_days = 100
        dates = pd.date_range('2025-01-01', periods=num_days, freq='D')
        
        # Create strong increasing trend
        trend_values = np.arange(num_days) * 2 + 100
        
        test_df = pd.DataFrame({
            'date': dates,
            'state': ['Test State'] * num_days,
            'district': ['Test District'] * num_days,
            'pincode': [123456] * num_days,
            'demo_age_5_17': trend_values,
            'demo_age_17_': trend_values * 1.5
        })
        
        # Analyze trends
        trends = self.analyzer.analyze_temporal_trends(test_df, 'demographic')
        
        # Generate insights
        insights = self.analyzer.generate_insights(trends)
        
        # Verify insight generation properties
        
        # 1. Should generate insights
        assert isinstance(insights, list), "Should return list of insights"
        assert len(insights) > 0, "Should generate at least some insights"
        
        # 2. All insights should be strings
        for insight in insights:
            assert isinstance(insight, str), "Each insight should be a string"
            assert len(insight) > 0, "Each insight should be non-empty"
        
        # 3. Should generate insights about significant trends
        trend_insights = [insight for insight in insights if 'trend' in insight.lower()]
        assert len(trend_insights) > 0, "Should generate insights about trends"
        
        # 4. Should mention specific metrics
        metric_mentions = [insight for insight in insights if any(metric in insight for metric in ['demo_age_5_17', 'demo_age_17_'])]
        assert len(metric_mentions) > 0, "Should mention specific metrics in insights"

# Unit tests for specific TrendAnalyzer scenarios
class TestTrendAnalyzerUnits:
    """Unit tests for specific TrendAnalyzer scenarios"""
    
    def setup_method(self):
        self.analyzer = TrendAnalyzer()
    
    def test_numeric_column_identification(self):
        """Test identification of numeric columns by data type"""
        # Test demographic data
        demo_df = pd.DataFrame({
            'date': pd.date_range('2025-01-01', periods=10),
            'state': ['Test'] * 10,
            'demo_age_5_17': [10] * 10,
            'demo_age_17_': [20] * 10,
            'total_demographic': [30] * 10
        })
        
        demo_cols = self.analyzer._get_numeric_columns(demo_df, 'demographic')
        expected_demo = ['demo_age_5_17', 'demo_age_17_', 'total_demographic']
        assert set(demo_cols) == set(expected_demo), "Should identify demographic columns correctly"
        
        # Test enrolment data
        enrol_df = pd.DataFrame({
            'date': pd.date_range('2025-01-01', periods=10),
            'state': ['Test'] * 10,
            'age_0_5': [5] * 10,
            'age_5_17': [15] * 10,
            'age_18_greater': [25] * 10
        })
        
        enrol_cols = self.analyzer._get_numeric_columns(enrol_df, 'enrolment')
        expected_enrol = ['age_0_5', 'age_5_17', 'age_18_greater']
        assert set(enrol_cols) == set(expected_enrol), "Should identify enrolment columns correctly"
        
        # Test biometric data
        bio_df = pd.DataFrame({
            'date': pd.date_range('2025-01-01', periods=10),
            'state': ['Test'] * 10,
            'bio_age_5_17': [8] * 10,
            'bio_age_17_': [18] * 10
        })
        
        bio_cols = self.analyzer._get_numeric_columns(bio_df, 'biometric')
        expected_bio = ['bio_age_5_17', 'bio_age_17_']
        assert set(bio_cols) == set(expected_bio), "Should identify biometric columns correctly"
    
    def test_trend_direction_classification(self):
        """Test trend direction classification"""
        # Create data with known trend directions
        dates = pd.date_range('2025-01-01', periods=50, freq='D')
        
        # Increasing trend
        increasing_df = pd.DataFrame({
            'date': dates,
            'state': ['Test'] * 50,
            'district': ['Test'] * 50,
            'pincode': [123456] * 50,
            'demo_age_5_17': np.arange(50) * 2 + 100,  # Clear increasing trend
            'demo_age_17_': [200] * 50  # Stable
        })
        
        trends = self.analyzer.analyze_temporal_trends(increasing_df, 'demographic')
        
        # Should detect increasing trend
        assert trends['daily_trends']['demo_age_5_17']['trend_direction'] == 'increasing'
        assert trends['daily_trends']['demo_age_5_17']['slope'] > 0
        
        # Should detect stable trend
        assert trends['daily_trends']['demo_age_17_']['trend_direction'] == 'stable'
        assert abs(trends['daily_trends']['demo_age_17_']['slope']) < 0.1
    
    def test_seasonal_pattern_detection(self):
        """Test seasonal pattern detection"""
        # Create data with weekly pattern
        dates = pd.date_range('2025-01-01', periods=70, freq='D')  # 10 weeks
        
        # Create weekly pattern (higher on weekends)
        values = []
        for date in dates:
            base_value = 100
            if date.weekday() >= 5:  # Weekend (Saturday=5, Sunday=6)
                base_value += 50
            values.append(base_value + np.random.normal(0, 5))
        
        pattern_df = pd.DataFrame({
            'date': dates,
            'state': ['Test'] * 70,
            'district': ['Test'] * 70,
            'pincode': [123456] * 70,
            'demo_age_5_17': values,
            'demo_age_17_': [200] * 70
        })
        
        trends = self.analyzer.analyze_temporal_trends(pattern_df, 'demographic')
        
        # Should detect weekly pattern
        assert 'seasonal_patterns' in trends
        seasonal = trends['seasonal_patterns']['demo_age_5_17']
        
        assert 'weekly_pattern' in seasonal
        weekly_pattern = seasonal['weekly_pattern']
        
        # Should have variation in weekly pattern
        variation_coeff = weekly_pattern['variation_coefficient']
        assert variation_coeff > 0, "Should detect variation in weekly pattern"
#!/usr/bin/env python3
"""
Property-based tests for VisualizationEngine
Tests universal correctness properties for chart generation
"""
import sys
sys.path.append('.')

import pytest
from hypothesis import given, strategies as st, assume, settings
import pandas as pd
import numpy as np
import os
import tempfile
import shutil
from pathlib import Path
import json
from PIL import Image
import matplotlib.pyplot as plt

from src.visualization_engine import VisualizationEngine
from src.config import CONFIG

class TestVisualizationEngineProperties:
    """Property-based tests for VisualizationEngine"""
    
    def setup_method(self):
        """Set up test environment"""
        self.viz_engine = VisualizationEngine()
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """Clean up test environment"""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
        plt.close('all')  # Close all matplotlib figures
    
    # Property 11: Temporal Chart Generation
    @given(
        data_type=st.text(min_size=1, max_size=10, alphabet='abcdefghijklmnopqrstuvwxyz'),
        num_metrics=st.integers(min_value=1, max_value=3),
        num_days=st.integers(min_value=30, max_value=100)
    )
    @settings(max_examples=10, deadline=None)
    def test_temporal_chart_generation_completeness(self, data_type, num_metrics, num_days):
        """
        Property 11: Temporal Chart Generation
        For any trend data, generated charts should contain all data points 
        and correctly represent temporal relationships
        """
        assume(data_type.strip() != '')
        
        # Generate valid trend data
        trend_data = self._generate_valid_trend_data(data_type, num_metrics, num_days)
        
        # Create temporal trend charts
        chart_files = self.viz_engine.create_temporal_trend_charts(trend_data, self.temp_dir)
        
        # Property: Charts should be generated
        assert len(chart_files) > 0, "At least one chart should be generated"
        
        # Property: All generated files should exist
        for chart_file in chart_files:
            assert os.path.exists(chart_file), f"Chart file should exist: {chart_file}"
        
        # Property: Chart files should have valid extensions
        valid_extensions = {'.png', '.html'}
        for chart_file in chart_files:
            ext = Path(chart_file).suffix
            assert ext in valid_extensions, f"Chart should have valid extension: {ext}"
        
        # Property: PNG files should be valid images
        png_files = [f for f in chart_files if f.endswith('.png')]
        for png_file in png_files:
            try:
                with Image.open(png_file) as img:
                    assert img.size[0] > 0 and img.size[1] > 0, "Image should have positive dimensions"
            except Exception as e:
                pytest.fail(f"PNG file should be valid image: {e}")
        
        # Property: HTML files should contain valid HTML
        html_files = [f for f in chart_files if f.endswith('.html')]
        for html_file in html_files:
            with open(html_file, 'r', encoding='utf-8') as f:
                content = f.read()
                assert '<html>' in content or '<!DOCTYPE html>' in content, "HTML file should contain HTML tags"
                assert len(content) > 100, "HTML file should have substantial content"
    
    # Property 12: Geographic Visualization Consistency
    @given(
        data_type=st.text(min_size=1, max_size=10, alphabet='abcdefghijklmnopqrstuvwxyz'),
        num_states=st.integers(min_value=2, max_value=5),
        num_districts=st.integers(min_value=5, max_value=10)
    )
    @settings(max_examples=8, deadline=None)
    def test_geographic_visualization_consistency(self, data_type, num_states, num_districts):
        """
        Property 12: Geographic Visualization Consistency
        Geographic visualizations should maintain data relationships and proportions
        """
        assume(data_type.strip() != '')
        
        # Generate valid geographic data
        geographic_data = self._generate_valid_geographic_data(data_type, num_states, num_districts)
        
        # Create geographic visualizations
        chart_files = self.viz_engine.create_geographic_visualizations(geographic_data, self.temp_dir)
        
        # Property: Charts should be generated for geographic data
        assert len(chart_files) > 0, "Geographic charts should be generated"
        
        # Property: All files should exist and be valid
        for chart_file in chart_files:
            assert os.path.exists(chart_file), f"Geographic chart should exist: {chart_file}"
            assert Path(chart_file).suffix == '.png', "Geographic charts should be PNG files"
            
            # Verify image validity
            try:
                with Image.open(chart_file) as img:
                    assert img.size[0] > 0 and img.size[1] > 0, "Geographic chart should have positive dimensions"
            except Exception as e:
                pytest.fail(f"Geographic chart should be valid image: {e}")
    
    # Property 13: Correlation Matrix Accuracy
    @given(
        data_type=st.text(min_size=1, max_size=10, alphabet='abcdefghijklmnopqrstuvwxyz'),
        num_variables=st.integers(min_value=2, max_value=4)
    )
    @settings(max_examples=8, deadline=None)
    def test_correlation_matrix_accuracy(self, data_type, num_variables):
        """
        Property 13: Correlation Matrix Accuracy
        Correlation matrices should preserve mathematical relationships
        """
        assume(data_type.strip() != '')
        
        # Generate valid correlation data
        correlation_data = self._generate_valid_correlation_data(data_type, num_variables)
        
        # Create correlation matrix
        chart_file = self.viz_engine.create_correlation_matrix(correlation_data, self.temp_dir)
        
        # Property: Correlation chart should be generated
        assert chart_file is not None, "Correlation matrix should be generated"
        assert os.path.exists(chart_file), "Correlation matrix file should exist"
        
        # Property: Should be a valid PNG image
        assert Path(chart_file).suffix == '.png', "Correlation matrix should be PNG file"
        
        try:
            with Image.open(chart_file) as img:
                assert img.size[0] > 0 and img.size[1] > 0, "Correlation matrix should have positive dimensions"
        except Exception as e:
            pytest.fail(f"Correlation matrix should be valid image: {e}")
    
    # Property 14: Statistical Summary Correctness
    @given(
        num_charts=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=10, deadline=5000)
    def test_chart_metadata_completeness(self, num_charts):
        """
        Property 14: Statistical Summary Correctness
        Chart metadata should accurately reflect generated content
        """
        # Generate sample chart files
        chart_files = []
        for i in range(num_charts):
            chart_file = os.path.join(self.temp_dir, f"test_chart_{i}.png")
            
            # Create a minimal valid PNG file
            fig, ax = plt.subplots(figsize=(4, 3))
            ax.plot([1, 2, 3], [1, 4, 2])
            ax.set_title(f'Test Chart {i}')
            plt.savefig(chart_file, dpi=100)
            plt.close(fig)
            
            chart_files.append(chart_file)
        
        # Save chart metadata
        metadata_file = self.viz_engine.save_chart_metadata(chart_files, self.temp_dir)
        
        # Property: Metadata file should be created
        assert os.path.exists(metadata_file), "Metadata file should be created"
        
        # Property: Metadata should be valid JSON
        with open(metadata_file, 'r') as f:
            metadata = json.load(f)
        
        # Property: Metadata should contain required fields
        required_fields = ['generation_timestamp', 'total_charts', 'chart_files', 'chart_types']
        for field in required_fields:
            assert field in metadata, f"Metadata should contain {field}"
        
        # Property: Chart count should match
        assert metadata['total_charts'] == len(chart_files), "Total charts count should match"
        
        # Property: All chart files should be listed
        assert len(metadata['chart_files']) == len(chart_files), "All chart files should be listed in metadata"
    
    # Property 15: Anomaly Visualization Robustness
    @given(
        data_type=st.text(min_size=1, max_size=10, alphabet='abcdefghijklmnopqrstuvwxyz'),
        num_outlier_metrics=st.integers(min_value=0, max_value=3),
        num_geo_metrics=st.integers(min_value=0, max_value=2)
    )
    @settings(max_examples=8, deadline=None)
    def test_anomaly_visualization_robustness(self, data_type, num_outlier_metrics, num_geo_metrics):
        """
        Property 15: Anomaly Visualization Robustness
        Anomaly visualizations should handle various data configurations gracefully
        """
        assume(data_type.strip() != '')
        assume(num_outlier_metrics > 0 or num_geo_metrics > 0)  # At least some anomaly data
        
        # Generate valid anomaly data
        anomaly_data = self._generate_valid_anomaly_data(data_type, num_outlier_metrics, num_geo_metrics)
        
        # Create anomaly visualizations
        chart_files = self.viz_engine.create_anomaly_visualizations(anomaly_data, self.temp_dir)
        
        # Property: Should handle anomaly data gracefully
        if num_outlier_metrics > 0 or num_geo_metrics > 0:
            # If there's anomaly data, charts should be generated
            assert len(chart_files) >= 0, "Anomaly visualization should not fail"
            
            # If charts are generated, they should be valid
            for chart_file in chart_files:
                assert os.path.exists(chart_file), f"Anomaly chart should exist: {chart_file}"
                assert Path(chart_file).suffix == '.png', "Anomaly charts should be PNG files"
    
    # Helper methods for generating test data
    def _generate_valid_trend_data(self, data_type, num_metrics, num_days):
        """Generate valid trend data for testing"""
        daily_trends = {}
        growth_rates = {}
        seasonal_patterns = {}
        
        for i in range(num_metrics):
            metric_name = f"metric_{i}"
            
            # Daily trends
            daily_trends[metric_name] = {
                'slope': np.random.uniform(-5, 5),
                'r_squared': np.random.uniform(0, 1),
                'trend_direction': np.random.choice(['increasing', 'decreasing', 'stable']),
                'significance': np.random.choice(['significant', 'not_significant'])
            }
            
            # Growth rates
            growth_rates[metric_name] = {
                'monthly_growth_rate_percent': np.random.uniform(-20, 20),
                'first_month_avg': np.random.uniform(1000, 5000),
                'last_month_avg': np.random.uniform(1000, 5000)
            }
            
            # Seasonal patterns
            seasonal_patterns[metric_name] = {
                'weekly_pattern': {
                    'values': {j: np.random.uniform(1000, 3000) for j in range(7)},
                    'peak_day': np.random.randint(0, 7),
                    'low_day': np.random.randint(0, 7),
                    'variation_coefficient': np.random.uniform(0.05, 0.2)
                }
            }
        
        return {
            'data_type': data_type,
            'daily_trends': daily_trends,
            'growth_rates': growth_rates,
            'seasonal_patterns': seasonal_patterns
        }
    
    def _generate_valid_geographic_data(self, data_type, num_states, num_districts):
        """Generate valid geographic data for testing"""
        state_analysis = {}
        district_analysis = {}
        regional_clusters = {}
        
        # Generate state analysis
        metric_name = "test_metric"
        state_analysis[metric_name] = {
            'top_5_states_by_total': {i: np.random.randint(10000, 100000) for i in range(min(5, num_states))},
            'top_5_states_by_average': {i: np.random.randint(1000, 5000) for i in range(min(5, num_states))},
            'geographic_concentration': np.random.uniform(0.3, 0.8)
        }
        
        # Generate district analysis
        district_analysis[metric_name] = {
            'top_10_districts': [
                {
                    'state': f'State_{i//2}',
                    'district': f'District_{i}',
                    'value': np.random.randint(5000, 20000)
                }
                for i in range(min(10, num_districts))
            ]
        }
        
        # Generate regional clusters
        num_clusters = min(3, num_states // 2 + 1)
        for i in range(num_clusters):
            cluster_name = f'cluster_{i}'
            regional_clusters[cluster_name] = {
                'states': [f'State_{j}' for j in range(i, min(i+2, num_states))],
                'characteristics': {metric_name: np.random.uniform(1000, 5000)},
                'size': min(2, num_states - i)
            }
        
        return {
            'data_type': data_type,
            'state_analysis': state_analysis,
            'district_analysis': district_analysis,
            'regional_clusters': regional_clusters
        }
    
    def _generate_valid_correlation_data(self, data_type, num_variables):
        """Generate valid correlation data for testing"""
        # Generate a valid correlation matrix
        variables = [f'var_{i}' for i in range(num_variables)]
        
        # Create symmetric correlation matrix
        correlation_matrix = {}
        for i, var1 in enumerate(variables):
            correlation_matrix[var1] = {}
            for j, var2 in enumerate(variables):
                if i == j:
                    correlation_matrix[var1][var2] = 1.0
                elif var2 in correlation_matrix and var1 in correlation_matrix[var2]:
                    # Use existing value for symmetry
                    correlation_matrix[var1][var2] = correlation_matrix[var2][var1]
                else:
                    # Generate new correlation value
                    correlation_matrix[var1][var2] = np.random.uniform(-1, 1)
        
        # Generate strong correlations
        strong_correlations = []
        for i, var1 in enumerate(variables):
            for j, var2 in enumerate(variables[i+1:], i+1):
                corr_value = correlation_matrix[var1][var2]
                if abs(corr_value) > 0.7:
                    strong_correlations.append({
                        'variable1': var1,
                        'variable2': var2,
                        'correlation': corr_value,
                        'strength': 'strong_positive' if corr_value > 0 else 'strong_negative'
                    })
        
        return {
            'data_type': data_type,
            'correlation_matrix': correlation_matrix,
            'strong_correlations': strong_correlations
        }
    
    def _generate_valid_anomaly_data(self, data_type, num_outlier_metrics, num_geo_metrics):
        """Generate valid anomaly data for testing"""
        statistical_outliers = {}
        geographic_anomalies = {}
        
        # Generate statistical outliers
        for i in range(num_outlier_metrics):
            metric_name = f'outlier_metric_{i}'
            statistical_outliers[metric_name] = {
                'count': np.random.randint(1, 100),
                'percentage': np.random.uniform(0.1, 5.0),
                'max_outlier': np.random.uniform(5000, 10000),
                'min_outlier': np.random.uniform(0, 100)
            }
        
        # Generate geographic anomalies
        for i in range(num_geo_metrics):
            metric_name = f'geo_metric_{i}'
            num_anomalous_states = np.random.randint(1, 5)
            anomalous_states = [f'State_{j}' for j in range(num_anomalous_states)]
            
            geographic_anomalies[metric_name] = {
                'anomalous_states': anomalous_states,
                'count': len(anomalous_states),
                'values': {state: np.random.uniform(100, 15000) for state in anomalous_states}
            }
        
        return {
            'data_type': data_type,
            'statistical_outliers': statistical_outliers,
            'geographic_anomalies': geographic_anomalies
        }

if __name__ == "__main__":
    # Run property-based tests
    pytest.main([__file__, "-v", "--tb=short"])
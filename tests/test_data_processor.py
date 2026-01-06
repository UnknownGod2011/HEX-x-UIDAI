"""
Property-based tests for DataProcessor functionality
Feature: aadhaar-trend-analysis, Properties 2 and 5: Dataset Combination and Geographic Standardization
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

from src.data_processor import DataProcessor
from src.config import CONFIG

class TestDataProcessorProperties:
    """Property-based tests for DataProcessor"""
    
    def setup_method(self):
        """Setup test environment"""
        self.processor = DataProcessor()
    
    # Property 2: Dataset Combination Preservation
    @given(
        num_rows=st.integers(min_value=10, max_value=200),
        num_datasets=st.integers(min_value=2, max_value=3)
    )
    @settings(deadline=None, max_examples=30)
    def test_dataset_combination_preservation(self, num_rows, num_datasets):
        """
        Feature: aadhaar-trend-analysis, Property 2: Dataset Combination Preservation
        For any set of valid datasets, merging should preserve all unique records
        and maintain referential integrity across geographic and temporal dimensions
        Validates: Requirements 1.2
        """
        # Generate multiple datasets with overlapping and unique records
        datasets = {}
        data_types = ['demographic', 'enrolment', 'biometric'][:num_datasets]
        
        # Create base geographic and temporal data
        base_dates = pd.date_range('2025-01-01', periods=num_rows//2)
        base_states = np.random.choice(['State A', 'State B', 'State C'], num_rows//2)
        base_districts = np.random.choice(['District 1', 'District 2'], num_rows//2)
        base_pincodes = np.random.randint(100000, 999999, num_rows//2)
        
        total_input_records = 0
        
        for i, data_type in enumerate(data_types):
            # Create some overlapping records and some unique records
            overlap_size = num_rows // 4  # 25% overlap
            unique_size = num_rows - overlap_size
            
            # Overlapping records (same across datasets)
            overlap_data = {
                'date': np.tile(base_dates[:overlap_size], 1),
                'state': np.tile(base_states[:overlap_size], 1),
                'district': np.tile(base_districts[:overlap_size], 1),
                'pincode': np.tile(base_pincodes[:overlap_size], 1)
            }
            
            # Unique records for this dataset
            unique_dates = pd.date_range('2025-01-01', periods=unique_size) + timedelta(days=i*10)
            unique_data = {
                'date': unique_dates,
                'state': np.random.choice(['State A', 'State B', 'State C'], unique_size),
                'district': np.random.choice(['District 1', 'District 2'], unique_size),
                'pincode': np.random.randint(100000, 999999, unique_size)
            }
            
            # Combine overlap and unique data
            combined_data = {}
            for key in overlap_data.keys():
                combined_data[key] = np.concatenate([overlap_data[key], unique_data[key]])
            
            # Add data type specific columns
            if data_type == 'demographic':
                combined_data['demo_age_5_17'] = np.random.randint(0, 1000, num_rows)
                combined_data['demo_age_17_'] = np.random.randint(0, 5000, num_rows)
            elif data_type == 'enrolment':
                combined_data['age_0_5'] = np.random.randint(0, 100, num_rows)
                combined_data['age_5_17'] = np.random.randint(0, 500, num_rows)
                combined_data['age_18_greater'] = np.random.randint(0, 1000, num_rows)
            else:  # biometric
                combined_data['bio_age_5_17'] = np.random.randint(0, 1000, num_rows)
                combined_data['bio_age_17_'] = np.random.randint(0, 5000, num_rows)
            
            datasets[data_type] = pd.DataFrame(combined_data)
            total_input_records += len(datasets[data_type])
        
        # Merge datasets
        merged_df = self.processor.merge_datasets(datasets)
        
        # Verify preservation properties
        
        # 1. All input data types should be represented in merged dataset
        for data_type in data_types:
            if data_type == 'demographic':
                assert any(col.startswith('demo_') for col in merged_df.columns), f"Demographic columns missing"
            elif data_type == 'enrolment':
                assert any(col.startswith('age_') and not col.startswith('demo_') for col in merged_df.columns), f"Enrolment columns missing"
            else:  # biometric
                assert any(col.startswith('bio_') for col in merged_df.columns), f"Biometric columns missing"
        
        # 2. Geographic and temporal integrity should be maintained
        assert 'date' in merged_df.columns, "Date column should be preserved"
        assert 'state' in merged_df.columns, "State column should be preserved"
        assert 'district' in merged_df.columns, "District column should be preserved"
        assert 'pincode' in merged_df.columns, "Pincode column should be preserved"
        
        # 3. No data should be completely lost (outer join behavior)
        # The merged dataset should have at least as many unique combinations as the largest input dataset
        max_input_size = max(len(df) for df in datasets.values())
        assert len(merged_df) >= max_input_size, "Merged dataset should preserve records from largest input"
        
        # 4. Derived columns should be added
        expected_derived = ['year', 'month', 'quarter']
        for col in expected_derived:
            assert col in merged_df.columns, f"Derived column '{col}' should be added"
        
        # 5. Data types should be consistent
        assert pd.api.types.is_datetime64_any_dtype(merged_df['date']), "Date column should remain datetime"
        assert merged_df['pincode'].dtype in ['int32', 'int64'], "Pincode should be integer type"
    
    # Property 5: Geographic Name Standardization
    @given(
        num_rows=st.integers(min_value=10, max_value=100),
        state_variations=st.lists(
            st.sampled_from([
                'UP', 'U.P.', 'Uttar pradesh', 'UTTAR PRADESH',
                'MH', 'Maharashtra ', 'MAHARASHTRA',
                'BR', 'BIHAR', 'bihar',
                'WB', 'W.B.', 'West bengal', 'WEST BENGAL'
            ]),
            min_size=1,
            max_size=4
        )
    )
    @settings(deadline=None, max_examples=50)
    def test_geographic_standardization_consistency(self, num_rows, state_variations):
        """
        Feature: aadhaar-trend-analysis, Property 5: Geographic Name Standardization
        For any dataset with geographic name variations, standardization should
        consistently map variations to canonical names while preserving data integrity
        Validates: Requirements 1.5
        """
        # Create test data with state name variations
        test_data = pd.DataFrame({
            'date': pd.date_range('2025-01-01', periods=num_rows),
            'state': np.random.choice(state_variations, num_rows),
            'district': [f'District {i%5}' for i in range(num_rows)],
            'pincode': np.random.randint(100000, 999999, num_rows),
            'demo_age_5_17': np.random.randint(0, 1000, num_rows),
            'demo_age_17_': np.random.randint(0, 5000, num_rows)
        })
        
        # Record original state variations
        original_states = set(test_data['state'].unique())
        
        # Apply standardization
        standardized_data = self.processor._standardize_geography(test_data)
        
        # Verify standardization properties
        
        # 1. All variations should be mapped to standard names
        standardized_states = set(standardized_data['state'].unique())
        
        # Known mappings from our test variations
        expected_standards = set()
        for variation in state_variations:
            if variation in ['UP', 'U.P.', 'Uttar pradesh', 'UTTAR PRADESH']:
                expected_standards.add('Uttar Pradesh')
            elif variation in ['MH', 'Maharashtra ', 'MAHARASHTRA']:
                expected_standards.add('Maharashtra')
            elif variation in ['BR', 'BIHAR', 'bihar']:
                expected_standards.add('Bihar')
            elif variation in ['WB', 'W.B.', 'West bengal', 'WEST BENGAL']:
                expected_standards.add('West Bengal')
        
        # All standardized states should be in expected standards
        assert standardized_states.issubset(expected_standards), f"Unexpected standardized states: {standardized_states - expected_standards}"
        
        # 2. Row count should be preserved
        assert len(standardized_data) == len(test_data), "Row count should be preserved during standardization"
        
        # 3. Non-geographic columns should be unchanged
        for col in ['date', 'district', 'pincode', 'demo_age_5_17', 'demo_age_17_']:
            try:
                pd.testing.assert_series_equal(
                    test_data[col], 
                    standardized_data[col], 
                    check_names=False
                )
            except AssertionError:
                raise AssertionError(f"Column '{col}' should be unchanged during standardization")
        
        # 4. District names should be properly formatted (Title Case)
        for district in standardized_data['district'].unique():
            assert district.istitle(), f"District '{district}' should be in title case"
        
        # 5. Standardization should be deterministic (same input -> same output)
        standardized_again = self.processor._standardize_geography(test_data)
        try:
            pd.testing.assert_frame_equal(
                standardized_data, 
                standardized_again
            )
        except AssertionError:
            raise AssertionError("Standardization should be deterministic")
    
    @given(
        num_rows=st.integers(min_value=20, max_value=100),
        missing_rate=st.floats(min_value=0.1, max_value=0.5)
    )
    @settings(deadline=None, max_examples=30)
    def test_missing_data_handling_preservation(self, num_rows, missing_rate):
        """
        Property test for missing data handling
        Validates: Requirements 1.3
        """
        # Generate data with controlled missing values
        data = pd.DataFrame({
            'date': pd.date_range('2025-01-01', periods=num_rows),
            'state': np.random.choice(['State A', 'State B'], num_rows),
            'district': np.random.choice(['District 1', 'District 2'], num_rows),
            'pincode': np.random.randint(100000, 999999, num_rows),
            'demo_age_5_17': np.random.randint(0, 1000, num_rows),
            'demo_age_17_': np.random.randint(0, 5000, num_rows)
        })
        
        # Introduce missing values
        num_missing = int(num_rows * missing_rate)
        missing_indices = np.random.choice(num_rows, num_missing, replace=False)
        
        # Add missing values to numeric columns
        data.loc[missing_indices[:num_missing//2], 'demo_age_5_17'] = np.nan
        data.loc[missing_indices[num_missing//2:], 'demo_age_17_'] = np.nan
        
        original_missing = data.isnull().sum().sum()
        
        # Apply missing data handling
        cleaned_data = self.processor._handle_missing_data(data, 'demographic')
        
        # Verify missing data handling properties
        
        # 1. Missing values should be reduced or eliminated
        final_missing = cleaned_data.isnull().sum().sum()
        assert final_missing <= original_missing, "Missing data handling should reduce missing values"
        
        # 2. Row count should be preserved (no rows dropped)
        assert len(cleaned_data) == len(data), "Row count should be preserved"
        
        # 3. Non-missing values should be unchanged
        for col in ['demo_age_5_17', 'demo_age_17_']:
            original_non_missing = data[col].dropna()
            cleaned_non_missing = cleaned_data[col].iloc[original_non_missing.index]
            try:
                pd.testing.assert_series_equal(
                    original_non_missing,
                    cleaned_non_missing,
                    check_names=False
                )
            except AssertionError:
                raise AssertionError(f"Non-missing values in '{col}' should be unchanged")
        
        # 4. Filled values should be reasonable (within expected range)
        for col in ['demo_age_5_17', 'demo_age_17_']:
            filled_values = cleaned_data[col][data[col].isnull()]
            if not filled_values.empty:
                assert filled_values.min() >= 0, f"Filled values in '{col}' should be non-negative"
                assert filled_values.max() <= data[col].max() * 2, f"Filled values in '{col}' should be reasonable"
    
    def test_cross_correlation_calculation_properties(self):
        """
        Property test for cross-correlation calculation
        Validates: Requirements 2.5
        """
        # Create test data with known correlations
        num_rows = 1000
        
        # Create correlated data
        base_values = np.random.normal(100, 20, num_rows)
        
        merged_data = pd.DataFrame({
            'date': pd.date_range('2025-01-01', periods=num_rows),
            'state': np.random.choice(['State A', 'State B'], num_rows),
            'district': np.random.choice(['District 1', 'District 2'], num_rows),
            'pincode': np.random.randint(100000, 999999, num_rows),
            # Demographic columns (highly correlated with base)
            'demo_age_5_17': (base_values * 0.8 + np.random.normal(0, 5, num_rows)).astype(int),
            'demo_age_17_': (base_values * 1.2 + np.random.normal(0, 10, num_rows)).astype(int),
            # Enrolment columns (moderately correlated)
            'age_0_5': (base_values * 0.3 + np.random.normal(0, 15, num_rows)).astype(int),
            'age_5_17': (base_values * 0.5 + np.random.normal(0, 20, num_rows)).astype(int),
            'age_18_greater': (base_values * 0.7 + np.random.normal(0, 25, num_rows)).astype(int),
            # Biometric columns (correlated with demographic)
            'bio_age_5_17': (base_values * 0.75 + np.random.normal(0, 8, num_rows)).astype(int),
            'bio_age_17_': (base_values * 1.1 + np.random.normal(0, 12, num_rows)).astype(int)
        })
        
        # Calculate cross-correlations
        correlations = self.processor.calculate_cross_correlations(merged_data)
        
        # Verify correlation calculation properties
        
        # 1. Should return correlation matrices and summary
        assert 'correlation_matrices' in correlations, "Should return correlation matrices"
        assert 'summary' in correlations, "Should return correlation summary"
        
        # 2. Should calculate correlations between different data types
        expected_correlations = ['demographic_enrolment', 'demographic_biometric', 'enrolment_biometric']
        for corr_type in expected_correlations:
            assert corr_type in correlations['correlation_matrices'], f"Should calculate {corr_type} correlations"
            assert corr_type in correlations['summary'], f"Should provide {corr_type} summary"
        
        # 3. Correlation values should be in valid range [-1, 1]
        for corr_type, corr_matrix in correlations['correlation_matrices'].items():
            if not corr_matrix.empty:
                assert corr_matrix.min().min() >= -1, f"{corr_type} correlations should be >= -1"
                assert corr_matrix.max().max() <= 1, f"{corr_type} correlations should be <= 1"
        
        # 4. Summary statistics should be reasonable
        for corr_type, summary in correlations['summary'].items():
            assert -1 <= summary['mean_correlation'] <= 1, f"{corr_type} mean correlation should be in [-1, 1]"
            assert -1 <= summary['max_correlation'] <= 1, f"{corr_type} max correlation should be in [-1, 1]"
            assert -1 <= summary['min_correlation'] <= 1, f"{corr_type} min correlation should be in [-1, 1]"
            assert summary['strong_correlations'] >= 0, f"{corr_type} strong correlations count should be non-negative"
    
    def test_data_cleaning_idempotency(self):
        """
        Property test for data cleaning idempotency
        Validates: Requirements 1.3, 1.4
        """
        # Create test data with various issues
        num_rows = 100
        
        test_data = pd.DataFrame({
            'date': pd.date_range('2025-01-01', periods=num_rows),
            'state': ['UP', 'Maharashtra ', 'BIHAR'] * (num_rows // 3) + ['UP'] * (num_rows % 3),
            'district': ['district a', 'DISTRICT B'] * (num_rows // 2) + ['district a'] * (num_rows % 2),
            'pincode': np.random.randint(100000, 999999, num_rows),
            'demo_age_5_17': np.random.randint(-5, 1000, num_rows),  # Some negative values
            'demo_age_17_': np.random.randint(-10, 5000, num_rows)   # Some negative values
        })
        
        # Add some duplicates
        test_data = pd.concat([test_data, test_data.iloc[:10]], ignore_index=True)
        
        # First cleaning
        cleaned_once = self.processor.clean_dataset(test_data, 'demographic')
        
        # Second cleaning (should be idempotent)
        cleaned_twice = self.processor.clean_dataset(cleaned_once, 'demographic')
        
        # Verify idempotency
        try:
            pd.testing.assert_frame_equal(
                cleaned_once.reset_index(drop=True),
                cleaned_twice.reset_index(drop=True)
            )
        except AssertionError:
            raise AssertionError("Data cleaning should be idempotent")
        
        # Verify cleaning improvements
        assert len(cleaned_once) <= len(test_data), "Cleaning should remove duplicates"
        assert (cleaned_once['demo_age_5_17'] >= 0).all(), "Negative values should be fixed"
        assert (cleaned_once['demo_age_17_'] >= 0).all(), "Negative values should be fixed"

# Unit tests for specific DataProcessor scenarios
class TestDataProcessorUnits:
    """Unit tests for specific DataProcessor scenarios"""
    
    def setup_method(self):
        self.processor = DataProcessor()
    
    def test_state_standardization_mapping(self):
        """Test specific state standardization mappings"""
        test_cases = [
            ('UP', 'Uttar Pradesh'),
            ('Maharashtra ', 'Maharashtra'),
            ('BIHAR', 'Bihar'),
            ('West bengal', 'West Bengal'),
            ('Tamil nadu', 'Tamil Nadu'),
            ('Unknown State', 'Unknown State')  # Should remain unchanged
        ]
        
        for input_state, expected_output in test_cases:
            test_df = pd.DataFrame({
                'date': [pd.Timestamp('2025-01-01')],
                'state': [input_state],
                'district': ['Test District'],
                'pincode': [123456],
                'demo_age_5_17': [10],
                'demo_age_17_': [20]
            })
            
            result_df = self.processor._standardize_geography(test_df)
            assert result_df['state'].iloc[0] == expected_output, f"'{input_state}' should map to '{expected_output}'"
    
    def test_derived_columns_generation(self):
        """Test derived columns are correctly generated"""
        test_df = pd.DataFrame({
            'date': pd.date_range('2025-01-01', periods=10),
            'state': ['Test State'] * 10,
            'district': ['Test District'] * 10,
            'pincode': [123456] * 10,
            'demo_age_5_17': [10] * 10,
            'demo_age_17_': [20] * 10,
            'age_0_5': [5] * 10,
            'age_5_17': [15] * 10,
            'age_18_greater': [25] * 10,
            'bio_age_5_17': [8] * 10,
            'bio_age_17_': [18] * 10
        })
        
        result_df = self.processor._add_derived_columns(test_df)
        
        # Check temporal columns
        assert 'year' in result_df.columns
        assert 'month' in result_df.columns
        assert 'quarter' in result_df.columns
        assert 'day_of_year' in result_df.columns
        
        # Check total columns
        assert 'total_demographic' in result_df.columns
        assert 'total_enrolment' in result_df.columns
        assert 'total_biometric' in result_df.columns
        
        # Check ratio columns
        assert 'enrolment_rate' in result_df.columns
        assert 'biometric_completion_rate' in result_df.columns
        
        # Verify calculations
        assert (result_df['total_demographic'] == 30).all()  # 10 + 20
        assert (result_df['total_enrolment'] == 45).all()    # 5 + 15 + 25
        assert (result_df['total_biometric'] == 26).all()    # 8 + 18
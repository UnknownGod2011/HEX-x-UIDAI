"""
Property-based tests for DataLoader functionality
Feature: aadhaar-trend-analysis, Property 1: CSV Parsing Correctness
"""
import pytest
import pandas as pd
import numpy as np
import tempfile
import os
from hypothesis import given, strategies as st, assume
from datetime import datetime, timedelta
import sys
sys.path.append('.')

from src.data_loader import DataLoader
from src.config import CONFIG

class TestDataLoaderProperties:
    """Property-based tests for DataLoader"""
    
    def setup_method(self):
        """Setup test environment"""
        self.loader = DataLoader()
    
    # Property 1: CSV Parsing Correctness
    @given(
        num_rows=st.integers(min_value=10, max_value=1000),
        start_date=st.dates(min_value=datetime(2020, 1, 1).date(), 
                           max_value=datetime(2025, 12, 31).date())
    )
    def test_csv_parsing_correctness_demographic(self, num_rows, start_date):
        """
        Feature: aadhaar-trend-analysis, Property 1: CSV Parsing Correctness
        For any valid CSV file with the expected Aadhaar schema, 
        parsing should produce a DataFrame with correct data types and no data loss
        Validates: Requirements 1.1
        """
        # Generate synthetic demographic data
        synthetic_data = self._generate_demographic_data(num_rows, start_date)
        
        # Create temporary CSV file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            synthetic_data.to_csv(f.name, index=False)
            temp_file = f.name
        
        try:
            # Parse the CSV using our DataLoader
            parsed_df = self.loader.load_csv_chunk(temp_file, 'demographic')
            
            # Verify no data loss
            assert len(parsed_df) == len(synthetic_data), "Row count should be preserved"
            
            # Verify column preservation
            expected_columns = set(self.loader.schemas['demographic'])
            actual_columns = set(parsed_df.columns)
            assert expected_columns == actual_columns, "All columns should be preserved"
            
            # Verify data types are optimized
            assert parsed_df['state'].dtype.name == 'category', "State should be categorical"
            assert parsed_df['district'].dtype.name == 'category', "District should be categorical"
            assert parsed_df['pincode'].dtype == 'int32', "Pincode should be int32"
            assert parsed_df['demo_age_5_17'].dtype == 'int16', "Age columns should be int16"
            
            # Verify date parsing
            assert pd.api.types.is_datetime64_any_dtype(parsed_df['date']), "Date should be datetime"
            
            # Verify data integrity (no NaN introduction during parsing)
            original_nulls = synthetic_data.isnull().sum().sum()
            parsed_nulls = parsed_df.isnull().sum().sum()
            assert parsed_nulls == original_nulls, "Parsing should not introduce new NaN values"
            
        finally:
            # Clean up temporary file
            os.unlink(temp_file)
    
    @given(
        num_rows=st.integers(min_value=10, max_value=1000),
        start_date=st.dates(min_value=datetime(2020, 1, 1).date(), 
                           max_value=datetime(2025, 12, 31).date())
    )
    def test_csv_parsing_correctness_enrolment(self, num_rows, start_date):
        """
        Feature: aadhaar-trend-analysis, Property 1: CSV Parsing Correctness
        For any valid enrolment CSV file, parsing should preserve data integrity
        Validates: Requirements 1.1
        """
        # Generate synthetic enrolment data
        synthetic_data = self._generate_enrolment_data(num_rows, start_date)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            synthetic_data.to_csv(f.name, index=False)
            temp_file = f.name
        
        try:
            parsed_df = self.loader.load_csv_chunk(temp_file, 'enrolment')
            
            # Verify schema compliance
            assert len(parsed_df) == len(synthetic_data)
            assert set(parsed_df.columns) == set(self.loader.schemas['enrolment'])
            
            # Verify age group data integrity
            age_columns = ['age_0_5', 'age_5_17', 'age_18_greater']
            for col in age_columns:
                assert parsed_df[col].dtype == 'int16'
                assert (parsed_df[col] >= 0).all(), f"{col} should be non-negative"
            
        finally:
            os.unlink(temp_file)
    
    @given(
        num_rows=st.integers(min_value=10, max_value=1000),
        start_date=st.dates(min_value=datetime(2020, 1, 1).date(), 
                           max_value=datetime(2025, 12, 31).date())
    )
    def test_csv_parsing_correctness_biometric(self, num_rows, start_date):
        """
        Feature: aadhaar-trend-analysis, Property 1: CSV Parsing Correctness
        For any valid biometric CSV file, parsing should preserve data integrity
        Validates: Requirements 1.1
        """
        # Generate synthetic biometric data
        synthetic_data = self._generate_biometric_data(num_rows, start_date)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            synthetic_data.to_csv(f.name, index=False)
            temp_file = f.name
        
        try:
            parsed_df = self.loader.load_csv_chunk(temp_file, 'biometric')
            
            # Verify schema compliance
            assert len(parsed_df) == len(synthetic_data)
            assert set(parsed_df.columns) == set(self.loader.schemas['biometric'])
            
            # Verify biometric data integrity
            bio_columns = ['bio_age_5_17', 'bio_age_17_']
            for col in bio_columns:
                assert parsed_df[col].dtype == 'int16'
                assert (parsed_df[col] >= 0).all(), f"{col} should be non-negative"
            
        finally:
            os.unlink(temp_file)
    
    def test_schema_validation_property(self):
        """
        Property test for schema validation functionality
        Validates: Requirements 1.4
        """
        from src.utils import validate_csv_schema
        
        # Test with correct schema
        correct_df = pd.DataFrame({
            'date': ['01-03-2025'],
            'state': ['Test State'],
            'district': ['Test District'],
            'pincode': [123456],
            'demo_age_5_17': [10],
            'demo_age_17_': [20]
        })
        
        validation = validate_csv_schema(correct_df, self.loader.schemas['demographic'])
        assert validation['valid'] == True
        assert len(validation['missing_columns']) == 0
        
        # Test with missing columns
        incomplete_df = pd.DataFrame({
            'date': ['01-03-2025'],
            'state': ['Test State']
        })
        
        validation = validate_csv_schema(incomplete_df, self.loader.schemas['demographic'])
        assert validation['valid'] == False
        assert len(validation['missing_columns']) > 0
    
    # Helper methods for generating synthetic data
    def _generate_demographic_data(self, num_rows, start_date):
        """Generate synthetic demographic data for testing"""
        dates = pd.date_range(start=start_date, periods=num_rows, freq='D')
        
        states = ['Uttar Pradesh', 'Maharashtra', 'Bihar', 'West Bengal', 'Madhya Pradesh']
        districts = ['District A', 'District B', 'District C', 'District D']
        
        data = {
            'date': [d.strftime('%d-%m-%Y') for d in dates],
            'state': np.random.choice(states, num_rows),
            'district': np.random.choice(districts, num_rows),
            'pincode': np.random.randint(100000, 999999, num_rows),
            'demo_age_5_17': np.random.randint(0, 1000, num_rows),
            'demo_age_17_': np.random.randint(0, 5000, num_rows)
        }
        
        return pd.DataFrame(data)
    
    def _generate_enrolment_data(self, num_rows, start_date):
        """Generate synthetic enrolment data for testing"""
        dates = pd.date_range(start=start_date, periods=num_rows, freq='D')
        
        states = ['Uttar Pradesh', 'Maharashtra', 'Bihar', 'West Bengal', 'Madhya Pradesh']
        districts = ['District A', 'District B', 'District C', 'District D']
        
        data = {
            'date': [d.strftime('%d-%m-%Y') for d in dates],
            'state': np.random.choice(states, num_rows),
            'district': np.random.choice(districts, num_rows),
            'pincode': np.random.randint(100000, 999999, num_rows),
            'age_0_5': np.random.randint(0, 100, num_rows),
            'age_5_17': np.random.randint(0, 500, num_rows),
            'age_18_greater': np.random.randint(0, 1000, num_rows)
        }
        
        return pd.DataFrame(data)
    
    def _generate_biometric_data(self, num_rows, start_date):
        """Generate synthetic biometric data for testing"""
        dates = pd.date_range(start=start_date, periods=num_rows, freq='D')
        
        states = ['Uttar Pradesh', 'Maharashtra', 'Bihar', 'West Bengal', 'Madhya Pradesh']
        districts = ['District A', 'District B', 'District C', 'District D']
        
        data = {
            'date': [d.strftime('%d-%m-%Y') for d in dates],
            'state': np.random.choice(states, num_rows),
            'district': np.random.choice(districts, num_rows),
            'pincode': np.random.randint(100000, 999999, num_rows),
            'bio_age_5_17': np.random.randint(0, 1000, num_rows),
            'bio_age_17_': np.random.randint(0, 5000, num_rows)
        }
        
        return pd.DataFrame(data)

# Unit tests for specific scenarios
class TestDataLoaderUnits:
    """Unit tests for specific DataLoader scenarios"""
    
    def setup_method(self):
        self.loader = DataLoader()
    
    def test_file_discovery(self):
        """Test that file discovery works correctly"""
        for data_type in ['demographic', 'enrolment', 'biometric']:
            files = self.loader.get_data_files(data_type)
            assert isinstance(files, list)
            assert len(files) > 0, f"Should find {data_type} files"
            
            # Verify all files exist
            for file_path in files:
                assert os.path.exists(file_path), f"File should exist: {file_path}"
    
    def test_invalid_data_type(self):
        """Test error handling for invalid data types"""
        with pytest.raises(ValueError):
            self.loader.get_data_files('invalid_type')
    
    def test_memory_optimization(self):
        """Test that data types are optimized for memory usage"""
        # Load a small sample
        demo_files = self.loader.get_data_files('demographic')
        if demo_files:
            df = self.loader.load_csv_chunk(demo_files[0], 'demographic')
            
            # Check memory-optimized types
            assert df['state'].dtype.name == 'category'
            assert df['district'].dtype.name == 'category'
            assert df['pincode'].dtype == 'int32'
            assert df['demo_age_5_17'].dtype == 'int16'
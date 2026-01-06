#!/usr/bin/env python3
"""
Test script for DataProcessor functionality
Tests data cleaning, merging, and cross-correlation analysis
"""
import sys
sys.path.append('.')

from src.data_loader import DataLoader
from src.data_processor import DataProcessor
from src.config import CONFIG
import pandas as pd
import logging

def test_data_processor():
    """Test DataProcessor with actual Aadhaar data"""
    print("=== Testing DataProcessor ===")
    
    # Initialize components
    loader = DataLoader()
    processor = DataProcessor()
    
    # Load sample data (smaller subset for testing)
    print("\n1. Loading sample datasets...")
    datasets = {}
    
    try:
        # Load demographic data
        demo_files = loader.get_data_files('demographic')[:1]  # Just first file for testing
        if demo_files:
            datasets['demographic'] = loader.load_csv_chunk(demo_files[0], 'demographic')
            print(f"   Loaded demographic: {len(datasets['demographic'])} rows")
        
        # Load enrolment data
        enrol_files = loader.get_data_files('enrolment')[:1]  # Just first file for testing
        if enrol_files:
            datasets['enrolment'] = loader.load_csv_chunk(enrol_files[0], 'enrolment')
            print(f"   Loaded enrolment: {len(datasets['enrolment'])} rows")
        
        # Load biometric data
        bio_files = loader.get_data_files('biometric')[:1]  # Just first file for testing
        if bio_files:
            datasets['biometric'] = loader.load_csv_chunk(bio_files[0], 'biometric')
            print(f"   Loaded biometric: {len(datasets['biometric'])} rows")
        
    except Exception as e:
        print(f"   Error loading data: {e}")
        return False
    
    if not datasets:
        print("   No datasets loaded - cannot test processor")
        return False
    
    # Test data cleaning
    print("\n2. Testing data cleaning...")
    cleaned_datasets = {}
    
    for name, df in datasets.items():
        print(f"   Cleaning {name} dataset...")
        try:
            cleaned_df = processor.clean_dataset(df, name)
            cleaned_datasets[name] = cleaned_df
            
            # Show cleaning results
            original_rows = len(df)
            cleaned_rows = len(cleaned_df)
            print(f"     Original: {original_rows} rows -> Cleaned: {cleaned_rows} rows")
            
            # Check for improvements
            original_nulls = df.isnull().sum().sum()
            cleaned_nulls = cleaned_df.isnull().sum().sum()
            print(f"     Missing values: {original_nulls} -> {cleaned_nulls}")
            
        except Exception as e:
            print(f"     Error cleaning {name}: {e}")
            return False
    
    # Test dataset merging
    print("\n3. Testing dataset merging...")
    try:
        merged_df = processor.merge_datasets(cleaned_datasets)
        print(f"   Merged dataset: {len(merged_df)} rows, {len(merged_df.columns)} columns")
        
        # Show merge results
        print("   Columns in merged dataset:")
        for col in sorted(merged_df.columns):
            print(f"     - {col}")
        
        # Check for derived columns
        derived_cols = [col for col in merged_df.columns if col in ['year', 'month', 'quarter', 'total_demographic', 'total_enrolment', 'total_biometric']]
        if derived_cols:
            print(f"   Derived columns added: {derived_cols}")
        
    except Exception as e:
        print(f"   Error merging datasets: {e}")
        return False
    
    # Test cross-correlation analysis
    print("\n4. Testing cross-correlation analysis...")
    try:
        correlations = processor.calculate_cross_correlations(merged_df)
        
        print(f"   Correlation matrices calculated: {len(correlations['correlation_matrices'])}")
        
        # Show correlation summary
        for corr_type, summary in correlations['summary'].items():
            print(f"   {corr_type}:")
            print(f"     Mean correlation: {summary['mean_correlation']:.3f}")
            print(f"     Max correlation: {summary['max_correlation']:.3f}")
            print(f"     Strong correlations (>0.7): {summary['strong_correlations']}")
        
    except Exception as e:
        print(f"   Error calculating correlations: {e}")
        return False
    
    # Test saving processed data
    print("\n5. Testing data saving...")
    try:
        # Create test output directory
        import os
        test_output_dir = "data/processed_test"
        os.makedirs(test_output_dir, exist_ok=True)
        
        # Save cleaned datasets
        processor.save_processed_datasets(cleaned_datasets, test_output_dir)
        
        # Save merged dataset
        merged_datasets = {'merged': merged_df}
        processor.save_processed_datasets(merged_datasets, test_output_dir)
        
        print(f"   Processed datasets saved to {test_output_dir}")
        
        # List saved files
        saved_files = os.listdir(test_output_dir)
        print(f"   Files saved: {saved_files}")
        
    except Exception as e:
        print(f"   Error saving data: {e}")
        return False
    
    print("\n=== DataProcessor Test Complete ===")
    print("✓ All tests passed successfully!")
    return True

def test_geographic_standardization():
    """Test geographic name standardization"""
    print("\n=== Testing Geographic Standardization ===")
    
    processor = DataProcessor()
    
    # Create test data with various state name formats
    test_data = pd.DataFrame({
        'date': pd.date_range('2025-01-01', periods=10),
        'state': ['UP', 'Maharashtra ', 'BIHAR', 'West bengal', 'Tamil nadu', 
                 'Karnataka', 'Gujarat ', 'RJ', 'M.P.', 'A.P.'],
        'district': ['district a', 'DISTRICT B', 'District C', 'district d', 'DISTRICT E',
                    'district f', 'DISTRICT G', 'district h', 'DISTRICT I', 'district j'],
        'pincode': [123456] * 10,
        'demo_age_5_17': [100] * 10,
        'demo_age_17_': [200] * 10
    })
    
    print("Original state names:")
    print(test_data['state'].tolist())
    
    # Apply standardization
    standardized_data = processor._standardize_geography(test_data)
    
    print("\nStandardized state names:")
    print(standardized_data['state'].tolist())
    
    print("\nOriginal district names:")
    print(test_data['district'].tolist())
    
    print("\nStandardized district names:")
    print(standardized_data['district'].tolist())
    
    # Verify standardization worked
    expected_states = ['Uttar Pradesh', 'Maharashtra', 'Bihar', 'West Bengal', 'Tamil Nadu',
                      'Karnataka', 'Gujarat', 'Rajasthan', 'Madhya Pradesh', 'Andhra Pradesh']
    
    if standardized_data['state'].tolist() == expected_states:
        print("✓ Geographic standardization test passed!")
        return True
    else:
        print("✗ Geographic standardization test failed!")
        return False

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    # Run tests
    success = True
    
    try:
        success &= test_geographic_standardization()
        success &= test_data_processor()
    except Exception as e:
        print(f"Test failed with error: {e}")
        success = False
    
    if success:
        print("\n🎉 All DataProcessor tests passed!")
    else:
        print("\n❌ Some DataProcessor tests failed!")
    
    sys.exit(0 if success else 1)
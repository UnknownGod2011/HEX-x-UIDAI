#!/usr/bin/env python3
"""
Create consolidated datasets from all Aadhaar CSV files
Processes all files and creates 3 final consolidated CSV files
"""
import sys
sys.path.append('.')

from src.data_loader import DataLoader
from src.data_processor import DataProcessor
from src.data_validator import DataIntegrityValidator
from src.config import CONFIG
import pandas as pd
import logging
import os
from datetime import datetime

def create_consolidated_datasets():
    """Create consolidated datasets from all available CSV files"""
    print("=== Creating Consolidated Aadhaar Datasets ===")
    
    # Initialize components
    loader = DataLoader()
    processor = DataProcessor()
    validator = DataIntegrityValidator()
    
    # Create final output directory
    final_output_dir = "data/processed"
    os.makedirs(final_output_dir, exist_ok=True)
    
    consolidated_datasets = {}
    
    # Process each data type
    data_types = ['demographic', 'enrolment', 'biometric']
    
    for data_type in data_types:
        print(f"\n📊 Processing {data_type.upper()} data...")
        
        try:
            # Load all data for this type
            if data_type == 'demographic':
                raw_data = loader.load_demographic_data(validate=True)
            elif data_type == 'enrolment':
                raw_data = loader.load_enrolment_data(validate=True)
            else:  # biometric
                raw_data = loader.load_biometric_data(validate=True)
            
            print(f"   ✓ Loaded: {len(raw_data):,} raw records")
            
            # Validate data quality
            validation_result = validator.validate_dataset(raw_data, data_type)
            quality_score = validation_result['quality_score']
            issues_count = len(validation_result['issues'])
            warnings_count = len(validation_result['warnings'])
            
            print(f"   ✓ Validation: {quality_score:.1f}% quality ({issues_count} issues, {warnings_count} warnings)")
            
            # Clean and process data
            cleaned_data = processor.clean_dataset(raw_data, data_type)
            
            original_rows = len(raw_data)
            cleaned_rows = len(cleaned_data)
            reduction = ((original_rows - cleaned_rows) / original_rows) * 100
            
            print(f"   ✓ Cleaned: {original_rows:,} → {cleaned_rows:,} records ({reduction:.1f}% reduction)")
            
            # Store for final output
            consolidated_datasets[data_type] = cleaned_data
            
            # Save individual consolidated file
            output_path = f"{final_output_dir}/{data_type}_consolidated.csv"
            cleaned_data.to_csv(output_path, index=False)
            
            file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
            print(f"   ✓ Saved: {output_path} ({file_size_mb:.1f} MB)")
            
            # Show key statistics
            print(f"   📈 Statistics:")
            print(f"      Date range: {cleaned_data['date'].min().strftime('%Y-%m-%d')} to {cleaned_data['date'].max().strftime('%Y-%m-%d')}")
            print(f"      States: {cleaned_data['state'].nunique()} unique")
            print(f"      Districts: {cleaned_data['district'].nunique()} unique")
            print(f"      Memory usage: {cleaned_data.memory_usage(deep=True).sum() / (1024*1024):.1f} MB")
            
        except Exception as e:
            print(f"   ❌ Error processing {data_type}: {e}")
            return False
    
    # Create summary report
    print(f"\n📋 Creating summary report...")
    
    try:
        summary_report = {
            'consolidation_timestamp': datetime.now().isoformat(),
            'datasets_created': list(consolidated_datasets.keys()),
            'total_records': sum(len(df) for df in consolidated_datasets.values()),
            'dataset_details': {}
        }
        
        for name, df in consolidated_datasets.items():
            summary_report['dataset_details'][name] = {
                'records': len(df),
                'columns': len(df.columns),
                'date_range': {
                    'start': df['date'].min().isoformat(),
                    'end': df['date'].max().isoformat(),
                    'days': (df['date'].max() - df['date'].min()).days
                },
                'geographic_coverage': {
                    'states': df['state'].nunique(),
                    'districts': df['district'].nunique(),
                    'pincodes': df['pincode'].nunique()
                },
                'memory_usage_mb': df.memory_usage(deep=True).sum() / (1024 * 1024),
                'file_size_mb': os.path.getsize(f"{final_output_dir}/{name}_consolidated.csv") / (1024 * 1024)
            }
        
        # Save summary
        import json
        with open(f"{final_output_dir}/consolidation_summary.json", 'w') as f:
            json.dump(summary_report, f, indent=2, default=str)
        
        print(f"   ✓ Summary saved: {final_output_dir}/consolidation_summary.json")
        
    except Exception as e:
        print(f"   ❌ Error creating summary: {e}")
        return False
    
    # Final summary
    print(f"\n🎉 CONSOLIDATION COMPLETE!")
    print(f"📁 Output directory: {final_output_dir}")
    print(f"📊 Files created:")
    
    for data_type in data_types:
        file_path = f"{final_output_dir}/{data_type}_consolidated.csv"
        if os.path.exists(file_path):
            file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
            record_count = len(consolidated_datasets[data_type])
            print(f"   • {data_type}_consolidated.csv: {record_count:,} records ({file_size_mb:.1f} MB)")
    
    total_records = sum(len(df) for df in consolidated_datasets.values())
    total_size_mb = sum(
        os.path.getsize(f"{final_output_dir}/{dt}_consolidated.csv") / (1024 * 1024) 
        for dt in data_types
    )
    
    print(f"\n📈 TOTALS:")
    print(f"   Records: {total_records:,}")
    print(f"   File size: {total_size_mb:.1f} MB")
    print(f"   Data types: {len(data_types)}")
    
    # Show geographic and temporal coverage
    all_states = set()
    all_districts = set()
    min_date = None
    max_date = None
    
    for df in consolidated_datasets.values():
        all_states.update(df['state'].unique())
        all_districts.update(df['district'].unique())
        
        df_min = df['date'].min()
        df_max = df['date'].max()
        
        if min_date is None or df_min < min_date:
            min_date = df_min
        if max_date is None or df_max > max_date:
            max_date = df_max
    
    print(f"\n🌍 COVERAGE:")
    print(f"   Geographic: {len(all_states)} states, {len(all_districts)} districts")
    print(f"   Temporal: {(max_date - min_date).days} days ({min_date.strftime('%Y-%m-%d')} to {max_date.strftime('%Y-%m-%d')})")
    
    print(f"\n✅ Ready for trend analysis and reporting!")
    
    return True

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Create consolidated datasets
    success = create_consolidated_datasets()
    
    if success:
        print("\n🎉 Consolidation completed successfully!")
    else:
        print("\n❌ Consolidation failed!")
    
    sys.exit(0 if success else 1)
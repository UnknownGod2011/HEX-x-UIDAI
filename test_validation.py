"""
Test the data validation system with actual Aadhaar data
"""
from src.data_loader import DataLoader
from src.data_validator import DataIntegrityValidator
from src.utils import setup_logging

def main():
    # Setup logging
    logger = setup_logging()
    
    # Initialize components
    loader = DataLoader()
    validator = DataIntegrityValidator()
    
    print("=== Testing Data Validation System ===")
    
    # Load a sample of each data type
    print("\n1. Loading sample data...")
    try:
        # Load first file of each type for testing
        demo_files = loader.get_data_files('demographic')
        enrol_files = loader.get_data_files('enrolment')
        bio_files = loader.get_data_files('biometric')
        
        sample_data = {}
        
        if demo_files:
            sample_data['demographic'] = loader.load_csv_chunk(demo_files[0], 'demographic')
            print(f"✓ Loaded demographic sample: {len(sample_data['demographic'])} rows")
        
        if enrol_files:
            sample_data['enrolment'] = loader.load_csv_chunk(enrol_files[0], 'enrolment')
            print(f"✓ Loaded enrolment sample: {len(sample_data['enrolment'])} rows")
        
        if bio_files:
            sample_data['biometric'] = loader.load_csv_chunk(bio_files[0], 'biometric')
            print(f"✓ Loaded biometric sample: {len(sample_data['biometric'])} rows")
        
    except Exception as e:
        print(f"✗ Error loading data: {e}")
        return
    
    # Validate each dataset
    print("\n2. Running validation tests...")
    validation_results = []
    
    for data_type, df in sample_data.items():
        print(f"\n--- Validating {data_type} data ---")
        
        try:
            result = validator.validate_dataset(df, data_type)
            validation_results.append(result)
            
            # Print summary
            print(f"Quality Score: {result['quality_score']:.1f}%")
            print(f"Issues: {len(result['issues'])}")
            print(f"Warnings: {len(result['warnings'])}")
            
            # Show first few issues/warnings
            if result['issues']:
                print("Issues:")
                for issue in result['issues'][:3]:
                    print(f"  - {issue}")
            
            if result['warnings']:
                print("Warnings:")
                for warning in result['warnings'][:3]:
                    print(f"  - {warning}")
            
        except Exception as e:
            print(f"✗ Validation error for {data_type}: {e}")
    
    # Cross-dataset consistency check
    if len(sample_data) > 1:
        print("\n3. Cross-dataset consistency check...")
        try:
            consistency_result = validator.validate_cross_dataset_consistency(sample_data)
            print(f"Geographic summary: {consistency_result['geographic_summary']}")
            
            if consistency_result['consistency_issues']:
                print("Consistency Issues:")
                for issue in consistency_result['consistency_issues']:
                    print(f"  - {issue}")
            
            if consistency_result['consistency_warnings']:
                print("Consistency Warnings:")
                for warning in consistency_result['consistency_warnings']:
                    print(f"  - {warning}")
        
        except Exception as e:
            print(f"✗ Consistency check error: {e}")
    
    # Save validation report
    print("\n4. Saving validation report...")
    try:
        validator.log_validation_results(validation_results)
        print("✓ Validation report saved to output/validation_report.json")
    except Exception as e:
        print(f"✗ Error saving report: {e}")
    
    print("\n=== Validation Complete ===")

if __name__ == "__main__":
    main()
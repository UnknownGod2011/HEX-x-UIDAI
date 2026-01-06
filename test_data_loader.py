"""
Quick test of the DataLoader functionality
"""
from src.data_loader import DataLoader
from src.utils import setup_logging

def main():
    # Setup logging
    logger = setup_logging()
    
    # Initialize data loader
    loader = DataLoader()
    
    # Test file discovery
    print("=== File Discovery ===")
    for data_type in ['demographic', 'enrolment', 'biometric']:
        files = loader.get_data_files(data_type)
        print(f"{data_type.capitalize()}: {len(files)} files found")
        for file in files[:2]:  # Show first 2 files
            print(f"  - {file}")
    
    # Test validation on first file of each type
    print("\n=== File Validation ===")
    for data_type in ['demographic', 'enrolment', 'biometric']:
        files = loader.get_data_files(data_type)
        if files:
            validation = loader.validate_file(files[0], data_type)
            print(f"{data_type.capitalize()}: {'✓ Valid' if validation['valid'] else '✗ Invalid'}")
            if not validation['valid']:
                print(f"  Error: {validation.get('error')}")
    
    # Test loading a small sample
    print("\n=== Sample Data Loading ===")
    try:
        # Load just the first demographic file as a test
        demo_files = loader.get_data_files('demographic')
        if demo_files:
            sample_df = loader.load_csv_chunk(demo_files[0], 'demographic')
            print(f"Sample demographic data loaded: {len(sample_df)} rows")
            print(f"Columns: {list(sample_df.columns)}")
            print(f"Date range: {sample_df['date'].min()} to {sample_df['date'].max()}")
            print(f"Memory usage: {sample_df.memory_usage(deep=True).sum() / 1024 / 1024:.1f} MB")
    except Exception as e:
        print(f"Error loading sample: {e}")

if __name__ == "__main__":
    main()
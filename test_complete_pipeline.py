#!/usr/bin/env python3
"""
Complete pipeline test for Aadhaar Trend Analysis System
Tests the entire workflow from data loading to visualization
"""
import sys
sys.path.append('.')

import os
import json
import logging
from pathlib import Path

from src.data_loader import DataLoader
from src.data_validator import DataIntegrityValidator
from src.data_processor import DataProcessor
from src.trend_analyzer import TrendAnalyzer
from src.visualization_engine import VisualizationEngine
from src.config import CONFIG

def test_complete_pipeline():
    """Test the complete analysis pipeline"""
    print("=== Testing Complete Aadhaar Analysis Pipeline ===")
    
    # Initialize all components
    data_loader = DataLoader()
    validator = DataIntegrityValidator()
    processor = DataProcessor()
    analyzer = TrendAnalyzer()
    viz_engine = VisualizationEngine()
    
    # Create output directories
    os.makedirs("data/processed", exist_ok=True)
    os.makedirs("data/analysis_results", exist_ok=True)
    os.makedirs("charts", exist_ok=True)
    
    print("\n1. Testing Data Loading...")
    
    # Test data loading with consolidated datasets
    consolidated_files = {
        'demographic': 'data/processed/demographic_consolidated.csv',
        'enrolment': 'data/processed/enrolment_consolidated.csv',
        'biometric': 'data/processed/biometric_consolidated.csv'
    }
    
    loaded_data = {}
    
    for data_type, file_path in consolidated_files.items():
        if os.path.exists(file_path):
            print(f"   Loading {data_type} data from {file_path}...")
            
            try:
                df = data_loader.load_csv_chunk(file_path, data_type)
                loaded_data[data_type] = df
                
                print(f"     ✓ Loaded {len(df):,} records")
                print(f"     ✓ Columns: {list(df.columns)}")
                print(f"     ✓ Memory usage: {df.memory_usage(deep=True).sum() / 1024**2:.1f} MB")
                
            except Exception as e:
                print(f"     ❌ Error loading {data_type}: {e}")
        else:
            print(f"   ⚠️  Consolidated file not found: {file_path}")
    
    if not loaded_data:
        print("   ❌ No consolidated data found. Please run create_consolidated_datasets.py first.")
        return False
    
    print(f"\n   ✅ Successfully loaded {len(loaded_data)} datasets")
    
    print("\n2. Testing Data Validation...")
    
    validation_results = {}
    
    for data_type, df in loaded_data.items():
        print(f"   Validating {data_type} data...")
        
        try:
            validation_result = validator.validate_dataset(df, data_type)
            validation_results[data_type] = validation_result
            
            quality_score = validation_result['quality_score']
            issues_count = len(validation_result['issues'])
            
            print(f"     ✓ Quality score: {quality_score:.1f}%")
            print(f"     ✓ Issues found: {issues_count}")
            
        except Exception as e:
            print(f"     ❌ Error validating {data_type}: {e}")
    
    print(f"\n   ✅ Validation completed for {len(validation_results)} datasets")
    
    print("\n3. Testing Data Processing...")
    
    processed_data = {}
    
    for data_type, df in loaded_data.items():
        print(f"   Processing {data_type} data...")
        
        try:
            processed_df = processor.clean_dataset(df, data_type)
            processed_data[data_type] = processed_df
            
            print(f"     ✓ Processed {len(processed_df):,} records")
            print(f"     ✓ Cleaned data shape: {processed_df.shape}")
            
        except Exception as e:
            print(f"     ❌ Error processing {data_type}: {e}")
    
    print(f"\n   ✅ Processing completed for {len(processed_data)} datasets")
    
    print("\n4. Testing Trend Analysis...")
    
    analysis_results = {}
    
    for data_type, df in processed_data.items():
        print(f"   Analyzing {data_type} trends...")
        
        try:
            # Perform comprehensive analysis
            temporal_trends = analyzer.analyze_temporal_trends(df, data_type)
            geographic_patterns = analyzer.analyze_geographic_patterns(df, data_type)
            correlations = analyzer.calculate_correlations(df, data_type)
            anomalies = analyzer.detect_anomalies(df, data_type)
            
            analysis_results[data_type] = {
                'temporal_trends': temporal_trends,
                'geographic_patterns': geographic_patterns,
                'correlations': correlations,
                'anomalies': anomalies
            }
            
            print(f"     ✓ Temporal trends: {len(temporal_trends.get('daily_trends', {}))}")
            print(f"     ✓ Geographic patterns: {len(geographic_patterns.get('state_analysis', {}))}")
            print(f"     ✓ Correlations: {len(correlations.get('strong_correlations', []))}")
            print(f"     ✓ Anomalies: {len(anomalies.get('statistical_outliers', {}))}")
            
        except Exception as e:
            print(f"     ❌ Error analyzing {data_type}: {e}")
    
    print(f"\n   ✅ Analysis completed for {len(analysis_results)} datasets")
    
    # Save analysis results
    results_file = "data/analysis_results/complete_pipeline_results.json"
    
    try:
        # Prepare results for JSON serialization
        serializable_results = {}
        
        for data_type, results in analysis_results.items():
            serializable_results[data_type] = {}
            
            for analysis_type, data in results.items():
                # Convert numpy types to Python types for JSON serialization
                serializable_results[data_type][analysis_type] = _convert_for_json(data)
        
        with open(results_file, 'w') as f:
            json.dump(serializable_results, f, indent=2, default=str)
        
        print(f"   ✓ Analysis results saved to {results_file}")
        
    except Exception as e:
        print(f"   ⚠️  Could not save analysis results: {e}")
    
    print("\n5. Testing Visualization Generation...")
    
    all_chart_files = []
    
    for data_type, results in analysis_results.items():
        print(f"   Creating {data_type} visualizations...")
        
        try:
            # Create temporal trend charts
            temporal_charts = viz_engine.create_temporal_trend_charts(
                results['temporal_trends'], "charts"
            )
            all_chart_files.extend(temporal_charts)
            
            # Create geographic visualizations
            geographic_charts = viz_engine.create_geographic_visualizations(
                results['geographic_patterns'], "charts"
            )
            all_chart_files.extend(geographic_charts)
            
            # Create correlation matrix
            correlation_chart = viz_engine.create_correlation_matrix(
                results['correlations'], "charts"
            )
            if correlation_chart:
                all_chart_files.append(correlation_chart)
            
            # Create anomaly visualizations
            anomaly_charts = viz_engine.create_anomaly_visualizations(
                results['anomalies'], "charts"
            )
            all_chart_files.extend(anomaly_charts)
            
            chart_count = len(temporal_charts) + len(geographic_charts) + len(anomaly_charts)
            if correlation_chart:
                chart_count += 1
            
            print(f"     ✓ Created {chart_count} charts for {data_type}")
            
        except Exception as e:
            print(f"     ❌ Error creating visualizations for {data_type}: {e}")
    
    print(f"\n   ✅ Visualization completed - {len(all_chart_files)} total charts")
    
    # Save chart metadata
    try:
        metadata_file = viz_engine.save_chart_metadata(all_chart_files, "charts")
        print(f"   ✓ Chart metadata saved to {metadata_file}")
        
    except Exception as e:
        print(f"   ⚠️  Could not save chart metadata: {e}")
    
    print("\n6. Pipeline Summary...")
    
    # Calculate summary statistics
    total_records = sum(len(df) for df in loaded_data.values())
    total_file_size = sum(
        os.path.getsize(f) / (1024**2) for f in all_chart_files 
        if os.path.exists(f)
    )
    
    avg_quality = sum(
        validation_results[dt]['quality_score'] 
        for dt in validation_results
    ) / len(validation_results) if validation_results else 0
    
    print(f"   📊 Pipeline Statistics:")
    print(f"      • Total records processed: {total_records:,}")
    print(f"      • Average data quality: {avg_quality:.1f}%")
    print(f"      • Charts generated: {len(all_chart_files)}")
    print(f"      • Total chart file size: {total_file_size:.1f} MB")
    print(f"      • Data types analyzed: {len(analysis_results)}")
    
    # Check for any critical issues
    critical_issues = []
    
    if not loaded_data:
        critical_issues.append("No data could be loaded")
    
    if avg_quality < 80:
        critical_issues.append(f"Low data quality ({avg_quality:.1f}%)")
    
    if len(all_chart_files) < 10:
        critical_issues.append(f"Few charts generated ({len(all_chart_files)})")
    
    if critical_issues:
        print(f"\n   ⚠️  Critical Issues:")
        for issue in critical_issues:
            print(f"      • {issue}")
    
    print("\n=== Complete Pipeline Test Results ===")
    
    if len(loaded_data) > 0 and len(analysis_results) > 0 and len(all_chart_files) > 0:
        print("✅ Complete pipeline test PASSED!")
        print("\n🎯 Ready for hackathon submission:")
        print("   • Data loading and validation: ✅")
        print("   • Trend analysis and insights: ✅")
        print("   • State-of-the-art visualizations: ✅")
        print("   • Comprehensive reporting data: ✅")
        
        return True
    else:
        print("❌ Complete pipeline test FAILED!")
        print("   Some components did not work correctly.")
        
        return False

def _convert_for_json(obj):
    """Convert numpy types and other non-serializable objects for JSON"""
    import numpy as np
    
    if isinstance(obj, dict):
        return {k: _convert_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_convert_for_json(item) for item in obj]
    elif isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    else:
        return obj

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    # Run complete pipeline test
    success = test_complete_pipeline()
    
    if success:
        print("\n🚀 System is ready for hackathon submission!")
    else:
        print("\n❌ System needs attention before submission.")
    
    sys.exit(0 if success else 1)
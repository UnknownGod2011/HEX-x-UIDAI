#!/usr/bin/env python3
"""
Test script for TrendAnalyzer functionality
Tests trend analysis with consolidated Aadhaar data
"""
import sys
sys.path.append('.')

from src.trend_analyzer import TrendAnalyzer
from src.config import CONFIG
import pandas as pd
import logging
import os

def test_trend_analyzer():
    """Test TrendAnalyzer with consolidated Aadhaar data"""
    print("=== Testing TrendAnalyzer ===")
    
    # Initialize analyzer
    analyzer = TrendAnalyzer()
    
    # Load consolidated datasets
    data_dir = "data/processed"
    datasets = {}
    
    print("\n1. Loading consolidated datasets...")
    
    try:
        # Load each consolidated dataset
        for data_type in ['demographic', 'enrolment', 'biometric']:
            file_path = f"{data_dir}/{data_type}_consolidated.csv"
            
            if os.path.exists(file_path):
                print(f"   Loading {data_type}...")
                df = pd.read_csv(file_path, parse_dates=['date'])
                datasets[data_type] = df
                print(f"   ✓ {data_type}: {len(df):,} records")
            else:
                print(f"   ⚠️ {data_type} file not found: {file_path}")
        
        if not datasets:
            print("   ❌ No consolidated datasets found!")
            return False
        
    except Exception as e:
        print(f"   ❌ Error loading datasets: {e}")
        return False
    
    # Test temporal trend analysis
    print("\n2. Testing temporal trend analysis...")
    
    temporal_results = {}
    
    for data_type, df in datasets.items():
        print(f"   Analyzing {data_type} temporal trends...")
        
        try:
            # Use a sample for faster testing
            sample_df = df.sample(min(50000, len(df)), random_state=42)
            
            trends = analyzer.analyze_temporal_trends(sample_df, data_type)
            temporal_results[data_type] = trends
            
            # Show key results
            daily_trends = trends.get('daily_trends', {})
            growth_rates = trends.get('growth_rates', {})
            
            print(f"     ✓ Daily trends analyzed: {len(daily_trends)} metrics")
            print(f"     ✓ Growth rates calculated: {len(growth_rates)} metrics")
            
            # Show sample insights
            for metric, trend in list(daily_trends.items())[:2]:  # First 2 metrics
                direction = trend['trend_direction']
                significance = trend['significance']
                print(f"       - {metric}: {direction} trend ({significance})")
            
        except Exception as e:
            print(f"     ❌ Error analyzing {data_type}: {e}")
            return False
    
    # Test geographic pattern analysis
    print("\n3. Testing geographic pattern analysis...")
    
    geographic_results = {}
    
    for data_type, df in datasets.items():
        print(f"   Analyzing {data_type} geographic patterns...")
        
        try:
            # Use a sample for faster testing
            sample_df = df.sample(min(30000, len(df)), random_state=42)
            
            patterns = analyzer.analyze_geographic_patterns(sample_df, data_type)
            geographic_results[data_type] = patterns
            
            # Show key results
            state_analysis = patterns.get('state_analysis', {})
            clusters = patterns.get('regional_clusters', {})
            
            print(f"     ✓ State analysis: {len(state_analysis)} metrics")
            print(f"     ✓ Regional clusters: {len(clusters)} clusters")
            
            # Show top states for first metric
            if state_analysis:
                first_metric = list(state_analysis.keys())[0]
                top_states = state_analysis[first_metric]['top_5_states_by_total']
                print(f"       - Top states for {first_metric}: {list(top_states.keys())[:3]}")
            
        except Exception as e:
            print(f"     ❌ Error analyzing {data_type}: {e}")
            return False
    
    # Test demographic trend analysis (if demographic data available)
    print("\n4. Testing demographic trend analysis...")
    
    if 'demographic' in datasets:
        try:
            demo_df = datasets['demographic'].sample(min(30000, len(datasets['demographic'])), random_state=42)
            
            demo_trends = analyzer.analyze_demographic_trends(demo_df)
            
            age_analysis = demo_trends.get('age_group_analysis', {})
            demographic_shifts = demo_trends.get('demographic_shifts', {})
            
            print(f"   ✓ Age group analysis: {len(age_analysis)} age groups")
            print(f"   ✓ Demographic shifts: {len(demographic_shifts)} shifts detected")
            
            # Show sample results
            for age_group, analysis in list(age_analysis.items())[:2]:
                direction = analysis['trend_direction']
                total_pop = analysis['total_population']
                print(f"     - {age_group}: {direction} trend (total: {total_pop:,.0f})")
            
        except Exception as e:
            print(f"   ❌ Error in demographic analysis: {e}")
            return False
    else:
        print("   ⚠️ No demographic data available for demographic trend analysis")
    
    # Test anomaly detection
    print("\n5. Testing anomaly detection...")
    
    anomaly_results = {}
    
    for data_type, df in datasets.items():
        print(f"   Detecting anomalies in {data_type}...")
        
        try:
            # Use a smaller sample for anomaly detection
            sample_df = df.sample(min(20000, len(df)), random_state=42)
            
            anomalies = analyzer.detect_anomalies(sample_df, data_type)
            anomaly_results[data_type] = anomalies
            
            # Show results
            statistical_outliers = anomalies.get('statistical_outliers', {})
            temporal_anomalies = anomalies.get('temporal_anomalies', {})
            geographic_anomalies = anomalies.get('geographic_anomalies', {})
            
            print(f"     ✓ Statistical outliers: {len(statistical_outliers)} metrics")
            print(f"     ✓ Temporal anomalies: {len(temporal_anomalies)} metrics")
            print(f"     ✓ Geographic anomalies: {len(geographic_anomalies)} metrics")
            
            # Show sample anomalies
            for metric, outliers in list(statistical_outliers.items())[:1]:
                count = outliers['count']
                percentage = outliers['percentage']
                print(f"       - {metric}: {count} outliers ({percentage:.1f}%)")
            
        except Exception as e:
            print(f"     ❌ Error detecting anomalies in {data_type}: {e}")
            return False
    
    # Test correlation analysis
    print("\n6. Testing correlation analysis...")
    
    correlation_results = {}
    
    for data_type, df in datasets.items():
        print(f"   Analyzing correlations in {data_type}...")
        
        try:
            # Use a sample for correlation analysis
            sample_df = df.sample(min(25000, len(df)), random_state=42)
            
            correlations = analyzer.calculate_correlations(sample_df, data_type)
            correlation_results[data_type] = correlations
            
            # Show results
            strong_correlations = correlations.get('strong_correlations', [])
            correlation_matrix = correlations.get('correlation_matrix', {})
            
            print(f"     ✓ Correlation matrix: {len(correlation_matrix)} x {len(correlation_matrix)} metrics")
            print(f"     ✓ Strong correlations: {len(strong_correlations)} pairs")
            
            # Show sample strong correlations
            for corr in strong_correlations[:2]:
                var1 = corr['variable1']
                var2 = corr['variable2']
                strength = corr['strength']
                value = corr['correlation']
                print(f"       - {var1} ↔ {var2}: {strength} ({value:.3f})")
            
        except Exception as e:
            print(f"     ❌ Error analyzing correlations in {data_type}: {e}")
            return False
    
    # Test insight generation
    print("\n7. Testing insight generation...")
    
    try:
        all_insights = []
        
        for data_type in datasets.keys():
            if data_type in temporal_results:
                insights = analyzer.generate_insights(temporal_results[data_type])
                all_insights.extend(insights)
                print(f"   ✓ Generated {len(insights)} insights for {data_type}")
        
        print(f"   Total insights generated: {len(all_insights)}")
        
        # Show sample insights
        print("   Sample insights:")
        for insight in all_insights[:3]:
            print(f"     • {insight}")
        
    except Exception as e:
        print(f"   ❌ Error generating insights: {e}")
        return False
    
    # Save results
    print("\n8. Saving analysis results...")
    
    try:
        output_dir = "data/analysis_results"
        os.makedirs(output_dir, exist_ok=True)
        
        # Save all results
        all_results = {
            'temporal_trends': temporal_results,
            'geographic_patterns': geographic_results,
            'anomalies': anomaly_results,
            'correlations': correlation_results,
            'insights': all_insights
        }
        
        analyzer.save_analysis_results(all_results, f"{output_dir}/trend_analysis_results.json")
        
        print(f"   ✓ Results saved to {output_dir}/trend_analysis_results.json")
        
        # Generate summary
        summary = {
            'datasets_analyzed': list(datasets.keys()),
            'total_records_analyzed': sum(len(df) for df in datasets.values()),
            'analysis_summary': {
                'temporal_trends': len(temporal_results),
                'geographic_patterns': len(geographic_results),
                'anomalies_detected': sum(
                    len(result.get('statistical_outliers', {})) + 
                    len(result.get('temporal_anomalies', {})) + 
                    len(result.get('geographic_anomalies', {}))
                    for result in anomaly_results.values()
                ),
                'strong_correlations': sum(
                    len(result.get('strong_correlations', []))
                    for result in correlation_results.values()
                ),
                'insights_generated': len(all_insights)
            }
        }
        
        analyzer.save_analysis_results(summary, f"{output_dir}/analysis_summary.json")
        
        print(f"   ✓ Summary saved to {output_dir}/analysis_summary.json")
        
    except Exception as e:
        print(f"   ❌ Error saving results: {e}")
        return False
    
    print("\n=== TrendAnalyzer Test Complete ===")
    print("✅ All trend analysis tests passed successfully!")
    
    # Show final summary
    print(f"\n📊 Analysis Summary:")
    print(f"   Datasets analyzed: {len(datasets)}")
    print(f"   Total records: {sum(len(df) for df in datasets.values()):,}")
    print(f"   Insights generated: {len(all_insights)}")
    print(f"   Strong correlations found: {sum(len(result.get('strong_correlations', [])) for result in correlation_results.values())}")
    
    return True

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    # Run trend analyzer test
    success = test_trend_analyzer()
    
    if success:
        print("\n🎉 TrendAnalyzer test passed!")
    else:
        print("\n❌ TrendAnalyzer test failed!")
    
    sys.exit(0 if success else 1)
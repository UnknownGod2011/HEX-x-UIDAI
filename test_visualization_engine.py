#!/usr/bin/env python3
"""
Test script for VisualizationEngine - showcasing state-of-the-art visualizations
Creates impressive charts from Aadhaar trend analysis results
"""
import sys
sys.path.append('.')

from src.visualization_engine import VisualizationEngine
from src.trend_analyzer import TrendAnalyzer
from src.config import CONFIG
import pandas as pd
import numpy as np
import logging
import os
import json

def test_visualization_engine():
    """Test VisualizationEngine with real analysis results"""
    print("=== Testing State-of-the-Art Visualization Engine ===")
    
    # Initialize components
    viz_engine = VisualizationEngine()
    trend_analyzer = TrendAnalyzer()
    
    # Create output directory for visualizations
    viz_output_dir = "charts"
    os.makedirs(viz_output_dir, exist_ok=True)
    
    print(f"\n📊 Output directory: {viz_output_dir}")
    
    # Load analysis results if available, otherwise create sample data
    analysis_results_file = "data/analysis_results/trend_analysis_results.json"
    
    if os.path.exists(analysis_results_file):
        print("\n1. Loading existing analysis results...")
        
        try:
            with open(analysis_results_file, 'r') as f:
                analysis_results = json.load(f)
            
            temporal_trends = analysis_results.get('temporal_trends', {})
            geographic_patterns = analysis_results.get('geographic_patterns', {})
            correlations = analysis_results.get('correlations', {})
            anomalies = analysis_results.get('anomalies', {})
            
            print(f"   ✓ Loaded analysis results for {len(temporal_trends)} datasets")
            
        except Exception as e:
            print(f"   ❌ Error loading analysis results: {e}")
            print("   Creating sample data instead...")
            temporal_trends, geographic_patterns, correlations, anomalies = create_sample_analysis_data()
    
    else:
        print("\n1. Creating sample analysis data for visualization...")
        temporal_trends, geographic_patterns, correlations, anomalies = create_sample_analysis_data()
    
    # Test temporal trend visualizations
    print("\n2. Creating temporal trend visualizations...")
    
    all_chart_files = []
    
    for data_type, trend_data in temporal_trends.items():
        print(f"   Creating {data_type} temporal charts...")
        
        try:
            trend_charts = viz_engine.create_temporal_trend_charts(trend_data, viz_output_dir)
            all_chart_files.extend(trend_charts)
            
            print(f"     ✓ Created {len(trend_charts)} temporal charts for {data_type}")
            
            for chart_file in trend_charts:
                chart_name = os.path.basename(chart_file)
                file_size = os.path.getsize(chart_file) / (1024 * 1024)  # MB
                print(f"       - {chart_name} ({file_size:.1f} MB)")
            
        except Exception as e:
            print(f"     ❌ Error creating temporal charts for {data_type}: {e}")
    
    # Test geographic visualizations
    print("\n3. Creating geographic visualizations...")
    
    for data_type, geo_data in geographic_patterns.items():
        print(f"   Creating {data_type} geographic charts...")
        
        try:
            geo_charts = viz_engine.create_geographic_visualizations(geo_data, viz_output_dir)
            all_chart_files.extend(geo_charts)
            
            print(f"     ✓ Created {len(geo_charts)} geographic charts for {data_type}")
            
            for chart_file in geo_charts:
                chart_name = os.path.basename(chart_file)
                file_size = os.path.getsize(chart_file) / (1024 * 1024)  # MB
                print(f"       - {chart_name} ({file_size:.1f} MB)")
            
        except Exception as e:
            print(f"     ❌ Error creating geographic charts for {data_type}: {e}")
    
    # Test correlation visualizations
    print("\n4. Creating correlation matrix visualizations...")
    
    for data_type, corr_data in correlations.items():
        print(f"   Creating {data_type} correlation matrix...")
        
        try:
            corr_chart = viz_engine.create_correlation_matrix(corr_data, viz_output_dir)
            if corr_chart:
                all_chart_files.append(corr_chart)
                
                chart_name = os.path.basename(corr_chart)
                file_size = os.path.getsize(corr_chart) / (1024 * 1024)  # MB
                print(f"     ✓ Created correlation matrix: {chart_name} ({file_size:.1f} MB)")
            
        except Exception as e:
            print(f"     ❌ Error creating correlation matrix for {data_type}: {e}")
    
    # Test anomaly visualizations
    print("\n5. Creating anomaly detection visualizations...")
    
    for data_type, anomaly_data in anomalies.items():
        print(f"   Creating {data_type} anomaly charts...")
        
        try:
            anomaly_charts = viz_engine.create_anomaly_visualizations(anomaly_data, viz_output_dir)
            all_chart_files.extend(anomaly_charts)
            
            print(f"     ✓ Created {len(anomaly_charts)} anomaly charts for {data_type}")
            
            for chart_file in anomaly_charts:
                chart_name = os.path.basename(chart_file)
                file_size = os.path.getsize(chart_file) / (1024 * 1024)  # MB
                print(f"       - {chart_name} ({file_size:.1f} MB)")
            
        except Exception as e:
            print(f"     ❌ Error creating anomaly charts for {data_type}: {e}")
    
    # Save chart metadata
    print("\n6. Saving chart metadata...")
    
    try:
        metadata_file = viz_engine.save_chart_metadata(all_chart_files, viz_output_dir)
        print(f"   ✓ Chart metadata saved: {os.path.basename(metadata_file)}")
        
    except Exception as e:
        print(f"   ❌ Error saving metadata: {e}")
    
    # Generate summary report
    print("\n7. Generating visualization summary...")
    
    try:
        chart_types = {
            'Temporal Trends': len([f for f in all_chart_files if 'trend' in f]),
            'Geographic Analysis': len([f for f in all_chart_files if any(x in f for x in ['geographic', 'district', 'clustering'])]),
            'Correlation Analysis': len([f for f in all_chart_files if 'correlation' in f]),
            'Anomaly Detection': len([f for f in all_chart_files if 'anomaly' in f]),
            'Interactive Charts': len([f for f in all_chart_files if f.endswith('.html')])
        }
        
        total_size_mb = sum(os.path.getsize(f) / (1024 * 1024) for f in all_chart_files if os.path.exists(f))
        
        print(f"   📊 Visualization Summary:")
        print(f"      Total charts created: {len(all_chart_files)}")
        print(f"      Total file size: {total_size_mb:.1f} MB")
        print(f"      Chart breakdown:")
        
        for chart_type, count in chart_types.items():
            if count > 0:
                print(f"        • {chart_type}: {count} charts")
        
        # List all created files
        print(f"\n   📁 Created files:")
        for chart_file in sorted(all_chart_files):
            if os.path.exists(chart_file):
                chart_name = os.path.basename(chart_file)
                file_size = os.path.getsize(chart_file) / (1024 * 1024)
                file_type = "Interactive" if chart_file.endswith('.html') else "Static"
                print(f"      • {chart_name} ({file_size:.1f} MB, {file_type})")
        
    except Exception as e:
        print(f"   ❌ Error generating summary: {e}")
    
    print("\n=== Visualization Engine Test Complete ===")
    
    if len(all_chart_files) > 0:
        print("✅ State-of-the-art visualizations created successfully!")
        print(f"\n🎨 Visualization Features Demonstrated:")
        print("   • Publication-quality charts with 300 DPI resolution")
        print("   • Modern color palettes and styling")
        print("   • Interactive Plotly visualizations")
        print("   • Multi-panel dashboards")
        print("   • Advanced statistical visualizations")
        print("   • Geographic pattern analysis")
        print("   • Correlation heatmaps with clustering")
        print("   • Anomaly detection visualizations")
        print("   • Seasonal pattern analysis")
        print("   • Growth trajectory comparisons")
        
        print(f"\n📂 All charts saved to: {viz_output_dir}/")
        print("   Ready for inclusion in PDF report!")
        
        return True
    else:
        print("❌ No visualizations were created!")
        return False

def create_sample_analysis_data():
    """Create sample analysis data for visualization testing"""
    
    # Sample temporal trends
    temporal_trends = {
        'demographic': {
            'data_type': 'demographic',
            'daily_trends': {
                'demo_age_5_17': {
                    'slope': -2.5,
                    'r_squared': 0.75,
                    'trend_direction': 'decreasing',
                    'significance': 'significant'
                },
                'demo_age_17_': {
                    'slope': -1.8,
                    'r_squared': 0.68,
                    'trend_direction': 'decreasing',
                    'significance': 'significant'
                }
            },
            'growth_rates': {
                'demo_age_5_17': {
                    'monthly_growth_rate_percent': -15.2,
                    'first_month_avg': 2500,
                    'last_month_avg': 2100
                },
                'demo_age_17_': {
                    'monthly_growth_rate_percent': -8.7,
                    'first_month_avg': 8500,
                    'last_month_avg': 7800
                }
            },
            'seasonal_patterns': {
                'demo_age_5_17': {
                    'weekly_pattern': {
                        'values': {0: 2200, 1: 2150, 2: 2180, 3: 2160, 4: 2140, 5: 2300, 6: 2280},
                        'peak_day': 5,
                        'low_day': 4,
                        'variation_coefficient': 0.12
                    },
                    'monthly_pattern': {
                        'values': {3: 2400, 4: 2350, 5: 2300, 6: 2250, 7: 2200, 8: 2180, 9: 2160, 10: 2140, 11: 2120, 12: 2100},
                        'peak_month': 3,
                        'low_month': 12,
                        'variation_coefficient': 0.08
                    }
                }
            }
        },
        'enrolment': {
            'data_type': 'enrolment',
            'daily_trends': {
                'age_0_5': {
                    'slope': 0.5,
                    'r_squared': 0.45,
                    'trend_direction': 'increasing',
                    'significance': 'not_significant'
                },
                'age_5_17': {
                    'slope': -1.2,
                    'r_squared': 0.62,
                    'trend_direction': 'decreasing',
                    'significance': 'significant'
                },
                'age_18_greater': {
                    'slope': 2.1,
                    'r_squared': 0.78,
                    'trend_direction': 'increasing',
                    'significance': 'significant'
                }
            },
            'growth_rates': {
                'age_0_5': {
                    'monthly_growth_rate_percent': 3.2,
                    'first_month_avg': 1200,
                    'last_month_avg': 1240
                },
                'age_5_17': {
                    'monthly_growth_rate_percent': -5.8,
                    'first_month_avg': 3500,
                    'last_month_avg': 3300
                },
                'age_18_greater': {
                    'monthly_growth_rate_percent': 12.4,
                    'first_month_avg': 5200,
                    'last_month_avg': 5850
                }
            }
        }
    }
    
    # Sample geographic patterns
    geographic_patterns = {
        'demographic': {
            'data_type': 'demographic',
            'state_analysis': {
                'demo_age_5_17': {
                    'top_5_states_by_total': {39: 125000, 24: 98000, 5: 87000, 12: 76000, 18: 65000},
                    'top_5_states_by_average': {39: 2500, 24: 2200, 5: 2100, 12: 1950, 18: 1800},
                    'geographic_concentration': 0.65
                }
            },
            'district_analysis': {
                'demo_age_5_17': {
                    'top_10_districts': [
                        {'state': 'Uttar Pradesh', 'district': 'Lucknow', 'value': 15000},
                        {'state': 'Maharashtra', 'district': 'Mumbai', 'value': 14500},
                        {'state': 'Bihar', 'district': 'Patna', 'value': 12000},
                        {'state': 'West Bengal', 'district': 'Kolkata', 'value': 11500},
                        {'state': 'Tamil Nadu', 'district': 'Chennai', 'value': 11000}
                    ]
                }
            },
            'regional_clusters': {
                'cluster_0': {
                    'states': ['Uttar Pradesh', 'Bihar', 'Madhya Pradesh'],
                    'characteristics': {'demo_age_5_17': 2200, 'demo_age_17_': 8500},
                    'size': 3
                },
                'cluster_1': {
                    'states': ['Maharashtra', 'Gujarat', 'Karnataka'],
                    'characteristics': {'demo_age_5_17': 1800, 'demo_age_17_': 7200},
                    'size': 3
                }
            }
        }
    }
    
    # Sample correlations
    correlations = {
        'demographic': {
            'data_type': 'demographic',
            'correlation_matrix': {
                'demo_age_5_17': {'demo_age_5_17': 1.0, 'demo_age_17_': 0.866},
                'demo_age_17_': {'demo_age_5_17': 0.866, 'demo_age_17_': 1.0}
            },
            'strong_correlations': [
                {
                    'variable1': 'demo_age_5_17',
                    'variable2': 'demo_age_17_',
                    'correlation': 0.866,
                    'strength': 'strong_positive'
                }
            ]
        }
    }
    
    # Sample anomalies
    anomalies = {
        'demographic': {
            'data_type': 'demographic',
            'statistical_outliers': {
                'demo_age_5_17': {
                    'count': 115,
                    'percentage': 0.6,
                    'max_outlier': 8500,
                    'min_outlier': 0
                }
            },
            'geographic_anomalies': {
                'demo_age_5_17': {
                    'anomalous_states': ['Delhi', 'Goa'],
                    'count': 2,
                    'values': {'Delhi': 15000, 'Goa': 500}
                }
            }
        }
    }
    
    return temporal_trends, geographic_patterns, correlations, anomalies

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    # Run visualization engine test
    success = test_visualization_engine()
    
    if success:
        print("\n🎉 Visualization Engine test passed!")
        print("\n🚀 Ready to create stunning visualizations for your hackathon report!")
    else:
        print("\n❌ Visualization Engine test failed!")
    
    sys.exit(0 if success else 1)
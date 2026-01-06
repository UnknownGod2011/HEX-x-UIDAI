"""
Data integrity validation system for Aadhaar datasets
Handles validation rules, data quality checks, and anomaly detection
"""
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Any, Tuple, Optional
from datetime import datetime, timedelta
import warnings

from .config import CONFIG
from .utils import setup_logging

logger = setup_logging()

class DataIntegrityValidator:
    """
    Comprehensive data integrity validation for Aadhaar datasets
    """
    
    def __init__(self, config=None):
        self.config = config or CONFIG
        self.logger = logging.getLogger(__name__)
        
        # Define validation rules for each data type
        self.validation_rules = {
            'demographic': {
                'required_columns': ['date', 'state', 'district', 'pincode', 'demo_age_5_17', 'demo_age_17_'],
                'numeric_columns': ['pincode', 'demo_age_5_17', 'demo_age_17_'],
                'date_columns': ['date'],
                'categorical_columns': ['state', 'district'],
                'value_ranges': {
                    'pincode': (100000, 999999),
                    'demo_age_5_17': (0, 50000),
                    'demo_age_17_': (0, 100000)
                }
            },
            'enrolment': {
                'required_columns': ['date', 'state', 'district', 'pincode', 'age_0_5', 'age_5_17', 'age_18_greater'],
                'numeric_columns': ['pincode', 'age_0_5', 'age_5_17', 'age_18_greater'],
                'date_columns': ['date'],
                'categorical_columns': ['state', 'district'],
                'value_ranges': {
                    'pincode': (100000, 999999),
                    'age_0_5': (0, 10000),
                    'age_5_17': (0, 50000),
                    'age_18_greater': (0, 100000)
                }
            },
            'biometric': {
                'required_columns': ['date', 'state', 'district', 'pincode', 'bio_age_5_17', 'bio_age_17_'],
                'numeric_columns': ['pincode', 'bio_age_5_17', 'bio_age_17_'],
                'date_columns': ['date'],
                'categorical_columns': ['state', 'district'],
                'value_ranges': {
                    'pincode': (100000, 999999),
                    'bio_age_5_17': (0, 50000),
                    'bio_age_17_': (0, 100000)
                }
            }
        }
        
        # Known valid Indian states for validation
        self.valid_states = {
            'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh',
            'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jharkhand', 'Karnataka',
            'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram',
            'Nagaland', 'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu',
            'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal',
            'Delhi', 'Jammu and Kashmir', 'Ladakh', 'Chandigarh', 'Dadra and Nagar Haveli and Daman and Diu',
            'Lakshadweep', 'Puducherry', 'Andaman and Nicobar Islands'
        }
    
    def validate_dataset(self, df: pd.DataFrame, data_type: str) -> Dict[str, Any]:
        """
        Comprehensive validation of a dataset
        """
        self.logger.info(f"Validating {data_type} dataset with {len(df)} rows")
        
        validation_result = {
            'data_type': data_type,
            'total_rows': len(df),
            'validation_timestamp': datetime.now().isoformat(),
            'issues': [],
            'warnings': [],
            'summary': {}
        }
        
        if data_type not in self.validation_rules:
            validation_result['issues'].append(f"Unknown data type: {data_type}")
            return validation_result
        
        rules = self.validation_rules[data_type]
        
        # 1. Schema validation
        schema_issues = self._validate_schema(df, rules)
        validation_result['issues'].extend(schema_issues)
        
        # 2. Data type validation
        dtype_issues = self._validate_data_types(df, rules)
        validation_result['issues'].extend(dtype_issues)
        
        # 3. Value range validation
        range_issues = self._validate_value_ranges(df, rules)
        validation_result['issues'].extend(range_issues)
        
        # 4. Missing data validation
        missing_issues = self._validate_missing_data(df, rules)
        validation_result['warnings'].extend(missing_issues)
        
        # 5. Date validation
        date_issues = self._validate_dates(df, rules)
        validation_result['issues'].extend(date_issues)
        
        # 6. Geographic validation
        geo_issues = self._validate_geography(df)
        validation_result['warnings'].extend(geo_issues)
        
        # 7. Statistical anomaly detection
        anomaly_warnings = self._detect_statistical_anomalies(df, data_type)
        validation_result['warnings'].extend(anomaly_warnings)
        
        # Generate summary
        validation_result['summary'] = self._generate_validation_summary(df, validation_result)
        
        # Overall validation status
        validation_result['is_valid'] = len(validation_result['issues']) == 0
        validation_result['quality_score'] = self._calculate_quality_score(validation_result)
        
        self.logger.info(f"Validation complete: {validation_result['quality_score']:.1f}% quality score")
        
        return validation_result
    
    def _validate_schema(self, df: pd.DataFrame, rules: Dict) -> List[str]:
        """Validate dataset schema"""
        issues = []
        
        # Check required columns
        missing_columns = set(rules['required_columns']) - set(df.columns)
        if missing_columns:
            issues.append(f"Missing required columns: {list(missing_columns)}")
        
        # Check for unexpected columns
        extra_columns = set(df.columns) - set(rules['required_columns'])
        if extra_columns:
            issues.append(f"Unexpected columns found: {list(extra_columns)}")
        
        return issues
    
    def _validate_data_types(self, df: pd.DataFrame, rules: Dict) -> List[str]:
        """Validate data types"""
        issues = []
        
        # Check numeric columns
        for col in rules.get('numeric_columns', []):
            if col in df.columns:
                if not pd.api.types.is_numeric_dtype(df[col]):
                    issues.append(f"Column '{col}' should be numeric but is {df[col].dtype}")
        
        # Check date columns
        for col in rules.get('date_columns', []):
            if col in df.columns:
                if not pd.api.types.is_datetime64_any_dtype(df[col]):
                    issues.append(f"Column '{col}' should be datetime but is {df[col].dtype}")
        
        return issues
    
    def _validate_value_ranges(self, df: pd.DataFrame, rules: Dict) -> List[str]:
        """Validate value ranges"""
        issues = []
        
        for col, (min_val, max_val) in rules.get('value_ranges', {}).items():
            if col in df.columns:
                # Check for values outside valid range
                invalid_mask = (df[col] < min_val) | (df[col] > max_val)
                invalid_count = invalid_mask.sum()
                
                if invalid_count > 0:
                    issues.append(f"Column '{col}': {invalid_count} values outside range [{min_val}, {max_val}]")
                
                # Check for negative values in count columns
                if col != 'pincode' and (df[col] < 0).any():
                    negative_count = (df[col] < 0).sum()
                    issues.append(f"Column '{col}': {negative_count} negative values found")
        
        return issues
    
    def _validate_missing_data(self, df: pd.DataFrame, rules: Dict) -> List[str]:
        """Validate missing data patterns"""
        warnings = []
        
        for col in rules['required_columns']:
            if col in df.columns:
                missing_count = df[col].isnull().sum()
                missing_pct = (missing_count / len(df)) * 100
                
                if missing_pct > 0:
                    warnings.append(f"Column '{col}': {missing_count} missing values ({missing_pct:.1f}%)")
                
                # Critical threshold for required columns
                if missing_pct > 10:
                    warnings.append(f"HIGH MISSING DATA: Column '{col}' has {missing_pct:.1f}% missing values")
        
        return warnings
    
    def _validate_dates(self, df: pd.DataFrame, rules: Dict) -> List[str]:
        """Validate date columns"""
        issues = []
        
        for col in rules.get('date_columns', []):
            if col in df.columns and pd.api.types.is_datetime64_any_dtype(df[col]):
                # Check for future dates (beyond reasonable range)
                future_threshold = datetime.now() + timedelta(days=30)
                future_dates = df[col] > future_threshold
                if future_dates.any():
                    future_count = future_dates.sum()
                    issues.append(f"Column '{col}': {future_count} dates in the future")
                
                # Check for very old dates (before Aadhaar launch)
                aadhaar_launch = datetime(2009, 1, 1)
                old_dates = df[col] < aadhaar_launch
                if old_dates.any():
                    old_count = old_dates.sum()
                    issues.append(f"Column '{col}': {old_count} dates before Aadhaar launch (2009)")
        
        return issues
    
    def _validate_geography(self, df: pd.DataFrame) -> List[str]:
        """Validate geographic data"""
        warnings = []
        
        if 'state' in df.columns:
            # Check for unknown states
            unknown_states = set(df['state'].unique()) - self.valid_states
            if unknown_states:
                warnings.append(f"Unknown states found: {list(unknown_states)}")
        
        if 'pincode' in df.columns:
            # Check pincode patterns
            invalid_pincodes = df['pincode'].apply(lambda x: len(str(x)) != 6 if pd.notnull(x) else False)
            if invalid_pincodes.any():
                invalid_count = invalid_pincodes.sum()
                warnings.append(f"Invalid pincode format: {invalid_count} pincodes not 6 digits")
        
        return warnings
    
    def _detect_statistical_anomalies(self, df: pd.DataFrame, data_type: str) -> List[str]:
        """Detect statistical anomalies in the data"""
        warnings = []
        
        # Get numeric columns for the data type
        rules = self.validation_rules[data_type]
        numeric_cols = [col for col in rules.get('numeric_columns', []) if col in df.columns and col != 'pincode']
        
        for col in numeric_cols:
            if df[col].dtype in ['int16', 'int32', 'int64', 'float32', 'float64']:
                # Calculate statistical measures
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                
                # Detect outliers using IQR method
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                
                outliers = ((df[col] < lower_bound) | (df[col] > upper_bound)) & df[col].notnull()
                outlier_count = outliers.sum()
                
                if outlier_count > 0:
                    outlier_pct = (outlier_count / len(df)) * 100
                    if outlier_pct > 5:  # More than 5% outliers
                        warnings.append(f"Column '{col}': {outlier_count} statistical outliers ({outlier_pct:.1f}%)")
        
        return warnings
    
    def _generate_validation_summary(self, df: pd.DataFrame, validation_result: Dict) -> Dict[str, Any]:
        """Generate validation summary statistics"""
        summary = {
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'memory_usage_mb': df.memory_usage(deep=True).sum() / 1024 / 1024,
            'issues_count': len(validation_result['issues']),
            'warnings_count': len(validation_result['warnings']),
        }
        
        # Add column-specific summaries
        for col in df.columns:
            col_summary = {
                'dtype': str(df[col].dtype),
                'missing_count': df[col].isnull().sum(),
                'unique_count': df[col].nunique()
            }
            
            if pd.api.types.is_numeric_dtype(df[col]):
                col_summary.update({
                    'min': float(df[col].min()) if df[col].notnull().any() else None,
                    'max': float(df[col].max()) if df[col].notnull().any() else None,
                    'mean': float(df[col].mean()) if df[col].notnull().any() else None
                })
            
            summary[f'column_{col}'] = col_summary
        
        return summary
    
    def _calculate_quality_score(self, validation_result: Dict) -> float:
        """Calculate overall data quality score (0-100)"""
        base_score = 100.0
        
        # Deduct points for issues
        issue_penalty = len(validation_result['issues']) * 10
        warning_penalty = len(validation_result['warnings']) * 2
        
        quality_score = max(0, base_score - issue_penalty - warning_penalty)
        return quality_score
    
    def validate_cross_dataset_consistency(self, datasets: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """
        Validate consistency across multiple datasets
        """
        self.logger.info("Validating cross-dataset consistency")
        
        consistency_result = {
            'validation_timestamp': datetime.now().isoformat(),
            'datasets_analyzed': list(datasets.keys()),
            'consistency_issues': [],
            'consistency_warnings': []
        }
        
        # Check date range consistency
        date_ranges = {}
        for name, df in datasets.items():
            if 'date' in df.columns:
                date_ranges[name] = {
                    'min_date': df['date'].min(),
                    'max_date': df['date'].max(),
                    'date_count': df['date'].nunique()
                }
        
        # Check for significant date range differences
        if len(date_ranges) > 1:
            min_dates = [info['min_date'] for info in date_ranges.values()]
            max_dates = [info['max_date'] for info in date_ranges.values()]
            
            date_range_span = max(max_dates) - min(min_dates)
            if date_range_span.days > 365:
                consistency_result['consistency_warnings'].append(
                    f"Large date range span across datasets: {date_range_span.days} days"
                )
        
        # Check geographic consistency
        all_states = set()
        all_districts = set()
        
        for name, df in datasets.items():
            if 'state' in df.columns:
                all_states.update(df['state'].unique())
            if 'district' in df.columns:
                all_districts.update(df['district'].unique())
        
        consistency_result['geographic_summary'] = {
            'total_unique_states': len(all_states),
            'total_unique_districts': len(all_districts)
        }
        
        return consistency_result
    
    def log_validation_results(self, validation_results: List[Dict[str, Any]], output_path: str = None):
        """Log validation results to file"""
        if output_path is None:
            output_path = f"{self.config.data_paths.output_dir}/validation_report.json"
        
        import json
        
        report = {
            'validation_timestamp': datetime.now().isoformat(),
            'total_datasets': len(validation_results),
            'results': validation_results
        }
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        self.logger.info(f"Validation report saved to {output_path}")
        
        # Log summary to console
        for result in validation_results:
            data_type = result['data_type']
            quality_score = result['quality_score']
            issues_count = len(result['issues'])
            warnings_count = len(result['warnings'])
            
            self.logger.info(f"{data_type.capitalize()}: {quality_score:.1f}% quality, "
                           f"{issues_count} issues, {warnings_count} warnings")
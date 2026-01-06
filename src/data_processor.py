"""
Data processing and standardization system for Aadhaar datasets
Handles data cleaning, merging, and geographic standardization
"""
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Any, Tuple, Optional
from datetime import datetime
import re

from .config import CONFIG
from .utils import setup_logging

logger = setup_logging()

class DataProcessor:
    """
    Comprehensive data processing for Aadhaar datasets
    Handles cleaning, standardization, and merging operations
    """
    
    def __init__(self, config=None):
        self.config = config or CONFIG
        self.logger = logging.getLogger(__name__)
        
        # Geographic standardization mappings
        self.state_standardization = {
            # Common variations and standardized names
            'UP': 'Uttar Pradesh',
            'U.P.': 'Uttar Pradesh',
            'Uttar pradesh': 'Uttar Pradesh',
            'UTTAR PRADESH': 'Uttar Pradesh',
            'MH': 'Maharashtra',
            'Maharashtra ': 'Maharashtra',
            'MAHARASHTRA': 'Maharashtra',
            'BR': 'Bihar',
            'BIHAR': 'Bihar',
            'bihar': 'Bihar',
            'WB': 'West Bengal',
            'W.B.': 'West Bengal',
            'West bengal': 'West Bengal',
            'WEST BENGAL': 'West Bengal',
            'TN': 'Tamil Nadu',
            'T.N.': 'Tamil Nadu',
            'Tamil nadu': 'Tamil Nadu',
            'TAMIL NADU': 'Tamil Nadu',
            'KA': 'Karnataka',
            'Karnataka ': 'Karnataka',
            'KARNATAKA': 'Karnataka',
            'GJ': 'Gujarat',
            'Gujarat ': 'Gujarat',
            'GUJARAT': 'Gujarat',
            'RJ': 'Rajasthan',
            'Rajasthan ': 'Rajasthan',
            'RAJASTHAN': 'Rajasthan',
            'MP': 'Madhya Pradesh',
            'M.P.': 'Madhya Pradesh',
            'Madhya pradesh': 'Madhya Pradesh',
            'MADHYA PRADESH': 'Madhya Pradesh',
            'AP': 'Andhra Pradesh',
            'A.P.': 'Andhra Pradesh',
            'Andhra pradesh': 'Andhra Pradesh',
            'ANDHRA PRADESH': 'Andhra Pradesh',
            'TG': 'Telangana',
            'Telangana ': 'Telangana',
            'TELANGANA': 'Telangana',
            'OR': 'Odisha',
            'Orissa': 'Odisha',
            'ODISHA': 'Odisha',
            'odisha': 'Odisha',
            'KL': 'Kerala',
            'Kerala ': 'Kerala',
            'KERALA': 'Kerala',
            'AS': 'Assam',
            'Assam ': 'Assam',
            'ASSAM': 'Assam',
            'PB': 'Punjab',
            'Punjab ': 'Punjab',
            'PUNJAB': 'Punjab',
            'HR': 'Haryana',
            'Haryana ': 'Haryana',
            'HARYANA': 'Haryana',
            'JH': 'Jharkhand',
            'Jharkhand ': 'Jharkhand',
            'JHARKHAND': 'Jharkhand',
            'CG': 'Chhattisgarh',
            'Chhattisgarh ': 'Chhattisgarh',
            'CHHATTISGARH': 'Chhattisgarh',
            'HP': 'Himachal Pradesh',
            'H.P.': 'Himachal Pradesh',
            'Himachal pradesh': 'Himachal Pradesh',
            'HIMACHAL PRADESH': 'Himachal Pradesh',
            'UK': 'Uttarakhand',
            'Uttarakhand ': 'Uttarakhand',
            'UTTARAKHAND': 'Uttarakhand',
            'Uttaranchal': 'Uttarakhand',
            'DL': 'Delhi',
            'Delhi ': 'Delhi',
            'DELHI': 'Delhi',
            'New Delhi': 'Delhi',
            'NEW DELHI': 'Delhi',
            'JK': 'Jammu and Kashmir',
            'J&K': 'Jammu and Kashmir',
            'Jammu & Kashmir': 'Jammu and Kashmir',
            'JAMMU AND KASHMIR': 'Jammu and Kashmir',
            'LA': 'Ladakh',
            'Ladakh ': 'Ladakh',
            'LADAKH': 'Ladakh'
        }
        
        # Missing data handling strategies
        self.missing_strategies = {
            'numeric': 'median',  # Use median for numeric columns
            'categorical': 'mode',  # Use mode for categorical columns
            'date': 'interpolate'  # Interpolate for dates
        }
    
    def clean_dataset(self, df: pd.DataFrame, data_type: str) -> pd.DataFrame:
        """
        Clean and standardize a single dataset
        """
        self.logger.info(f"Cleaning {data_type} dataset with {len(df)} rows")
        
        cleaned_df = df.copy()
        
        # 1. Standardize geographic names
        cleaned_df = self._standardize_geography(cleaned_df)
        
        # 2. Handle missing data
        cleaned_df = self._handle_missing_data(cleaned_df, data_type)
        
        # 3. Standardize data types
        cleaned_df = self._standardize_data_types(cleaned_df, data_type)
        
        # 4. Remove duplicates
        initial_rows = len(cleaned_df)
        cleaned_df = cleaned_df.drop_duplicates()
        duplicates_removed = initial_rows - len(cleaned_df)
        
        if duplicates_removed > 0:
            self.logger.info(f"Removed {duplicates_removed} duplicate rows")
        
        # 5. Validate and fix data ranges
        cleaned_df = self._fix_data_ranges(cleaned_df, data_type)
        
        self.logger.info(f"Cleaning complete: {len(cleaned_df)} rows remaining")
        
        return cleaned_df
    
    def merge_datasets(self, datasets: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Merge demographic, enrolment, and biometric datasets into unified dataset
        """
        self.logger.info("Merging datasets into unified format")
        
        # Ensure all datasets have consistent geographic and temporal keys
        standardized_datasets = {}
        for name, df in datasets.items():
            standardized_datasets[name] = self._prepare_for_merge(df, name)
        
        # Start with demographic data as base (most comprehensive)
        if 'demographic' in standardized_datasets:
            merged_df = standardized_datasets['demographic'].copy()
            self.logger.info(f"Base dataset (demographic): {len(merged_df)} rows")
        else:
            # If no demographic data, use the first available dataset
            first_key = list(standardized_datasets.keys())[0]
            merged_df = standardized_datasets[first_key].copy()
            self.logger.info(f"Base dataset ({first_key}): {len(merged_df)} rows")
        
        # Merge other datasets
        merge_keys = ['date', 'state', 'district', 'pincode']
        
        for name, df in standardized_datasets.items():
            if name == 'demographic':
                continue  # Already used as base
            
            self.logger.info(f"Merging {name} dataset ({len(df)} rows)")
            
            # Perform outer join to preserve all data
            merged_df = pd.merge(
                merged_df, 
                df, 
                on=merge_keys, 
                how='outer', 
                suffixes=('', f'_{name}')
            )
            
            self.logger.info(f"After merging {name}: {len(merged_df)} rows")
        
        # Add derived columns for analysis
        merged_df = self._add_derived_columns(merged_df)
        
        # Final cleanup
        merged_df = merged_df.sort_values(['date', 'state', 'district']).reset_index(drop=True)
        
        self.logger.info(f"Final merged dataset: {len(merged_df)} rows, {len(merged_df.columns)} columns")
        
        return merged_df
    
    def calculate_cross_correlations(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate cross-correlations between different data types
        """
        self.logger.info("Calculating cross-correlations between data types")
        
        correlations = {}
        
        # Define column groups by data type
        demographic_cols = [col for col in df.columns if col.startswith('demo_')]
        enrolment_cols = [col for col in df.columns if col.startswith('age_') and not col.startswith('demo_')]
        biometric_cols = [col for col in df.columns if col.startswith('bio_')]
        
        # Calculate correlations between data types
        if demographic_cols and enrolment_cols:
            demo_enrol_corr = df[demographic_cols + enrolment_cols].corr()
            correlations['demographic_enrolment'] = demo_enrol_corr.loc[demographic_cols, enrolment_cols]
        
        if demographic_cols and biometric_cols:
            demo_bio_corr = df[demographic_cols + biometric_cols].corr()
            correlations['demographic_biometric'] = demo_bio_corr.loc[demographic_cols, biometric_cols]
        
        if enrolment_cols and biometric_cols:
            enrol_bio_corr = df[enrolment_cols + biometric_cols].corr()
            correlations['enrolment_biometric'] = enrol_bio_corr.loc[enrolment_cols, biometric_cols]
        
        # Calculate summary statistics
        correlation_summary = {}
        for corr_type, corr_matrix in correlations.items():
            if not corr_matrix.empty:
                correlation_summary[corr_type] = {
                    'mean_correlation': float(corr_matrix.mean().mean()),
                    'max_correlation': float(corr_matrix.max().max()),
                    'min_correlation': float(corr_matrix.min().min()),
                    'strong_correlations': int((abs(corr_matrix) > 0.7).sum().sum())
                }
        
        self.logger.info(f"Cross-correlation analysis complete: {len(correlations)} correlation matrices")
        
        return {
            'correlation_matrices': correlations,
            'summary': correlation_summary
        }
    
    def _standardize_geography(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize geographic names using mapping dictionary"""
        if 'state' in df.columns:
            # Apply standardization mapping
            df['state'] = df['state'].str.strip()  # Remove leading/trailing spaces
            df['state'] = df['state'].replace(self.state_standardization)
            
            # Log standardization results
            unique_states = df['state'].nunique()
            self.logger.debug(f"Standardized to {unique_states} unique states")
        
        if 'district' in df.columns:
            # Standardize district names (basic cleanup)
            df['district'] = df['district'].str.strip()
            df['district'] = df['district'].str.title()  # Proper case
        
        return df
    
    def _handle_missing_data(self, df: pd.DataFrame, data_type: str) -> pd.DataFrame:
        """Handle missing data using appropriate strategies"""
        missing_before = df.isnull().sum().sum()
        
        if missing_before == 0:
            return df
        
        self.logger.info(f"Handling {missing_before} missing values in {data_type} dataset")
        
        # Handle numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if df[col].isnull().any():
                if self.missing_strategies['numeric'] == 'median':
                    df[col] = df[col].fillna(df[col].median())
                elif self.missing_strategies['numeric'] == 'mean':
                    df[col] = df[col].fillna(df[col].mean())
        
        # Handle categorical columns
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        for col in categorical_cols:
            if df[col].isnull().any():
                if self.missing_strategies['categorical'] == 'mode':
                    mode_value = df[col].mode()
                    if not mode_value.empty:
                        df[col] = df[col].fillna(mode_value[0])
        
        # Handle date columns
        date_cols = df.select_dtypes(include=['datetime64']).columns
        for col in date_cols:
            if df[col].isnull().any():
                if self.missing_strategies['date'] == 'interpolate':
                    df[col] = df[col].interpolate(method='time')
        
        missing_after = df.isnull().sum().sum()
        self.logger.info(f"Missing data handling complete: {missing_before - missing_after} values filled")
        
        return df
    
    def _standardize_data_types(self, df: pd.DataFrame, data_type: str) -> pd.DataFrame:
        """Standardize data types for consistency"""
        # Ensure numeric columns are appropriate integer types
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols:
            if col == 'pincode':
                # Pincodes should be integers
                df[col] = df[col].astype('int32')
            elif 'age' in col.lower() or 'demo_' in col or 'bio_' in col:
                # Age-related columns should be integers
                df[col] = df[col].astype('int32')
        
        # Ensure categorical columns are category type for memory efficiency
        if 'state' in df.columns:
            df['state'] = df['state'].astype('category')
        if 'district' in df.columns:
            df['district'] = df['district'].astype('category')
        
        return df
    
    def _fix_data_ranges(self, df: pd.DataFrame, data_type: str) -> pd.DataFrame:
        """Fix data that's outside reasonable ranges"""
        # Fix negative values in count columns
        count_cols = [col for col in df.columns if any(x in col.lower() for x in ['age', 'demo_', 'bio_'])]
        
        for col in count_cols:
            if col in df.columns:
                # Replace negative values with 0
                negative_mask = df[col] < 0
                if negative_mask.any():
                    negative_count = negative_mask.sum()
                    df.loc[negative_mask, col] = 0
                    self.logger.info(f"Fixed {negative_count} negative values in {col}")
        
        # Fix invalid pincodes
        if 'pincode' in df.columns:
            # Pincodes should be 6 digits (100000-999999)
            invalid_pincode_mask = (df['pincode'] < 100000) | (df['pincode'] > 999999)
            if invalid_pincode_mask.any():
                invalid_count = invalid_pincode_mask.sum()
                # Replace with median pincode for the same state
                for state in df[invalid_pincode_mask]['state'].unique():
                    state_mask = df['state'] == state
                    valid_state_pincodes = df[state_mask & ~invalid_pincode_mask]['pincode']
                    if not valid_state_pincodes.empty:
                        median_pincode = valid_state_pincodes.median()
                        df.loc[invalid_pincode_mask & state_mask, 'pincode'] = median_pincode
                
                self.logger.info(f"Fixed {invalid_count} invalid pincodes")
        
        return df
    
    def _prepare_for_merge(self, df: pd.DataFrame, data_type: str) -> pd.DataFrame:
        """Prepare dataset for merging by ensuring consistent keys"""
        prepared_df = df.copy()
        
        # Ensure date column is datetime
        if 'date' in prepared_df.columns:
            if not pd.api.types.is_datetime64_any_dtype(prepared_df['date']):
                prepared_df['date'] = pd.to_datetime(prepared_df['date'], errors='coerce')
        
        # Ensure geographic columns are strings
        for col in ['state', 'district']:
            if col in prepared_df.columns:
                prepared_df[col] = prepared_df[col].astype(str)
        
        # Ensure pincode is integer
        if 'pincode' in prepared_df.columns:
            prepared_df['pincode'] = prepared_df['pincode'].astype('int32')
        
        return prepared_df
    
    def _add_derived_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add derived columns for enhanced analysis"""
        # Add temporal features
        if 'date' in df.columns:
            df['year'] = df['date'].dt.year
            df['month'] = df['date'].dt.month
            df['quarter'] = df['date'].dt.quarter
            df['day_of_year'] = df['date'].dt.dayofyear
        
        # Add total population estimates where possible
        demographic_cols = [col for col in df.columns if col.startswith('demo_age_')]
        if len(demographic_cols) >= 2:
            df['total_demographic'] = df[demographic_cols].sum(axis=1)
        
        enrolment_cols = [col for col in df.columns if col.startswith('age_') and not col.startswith('demo_')]
        if len(enrolment_cols) >= 2:
            df['total_enrolment'] = df[enrolment_cols].sum(axis=1)
        
        biometric_cols = [col for col in df.columns if col.startswith('bio_age_')]
        if len(biometric_cols) >= 2:
            df['total_biometric'] = df[biometric_cols].sum(axis=1)
        
        # Add ratios for analysis
        if 'total_enrolment' in df.columns and 'total_demographic' in df.columns:
            df['enrolment_rate'] = df['total_enrolment'] / (df['total_demographic'] + 1)  # +1 to avoid division by zero
        
        if 'total_biometric' in df.columns and 'total_enrolment' in df.columns:
            df['biometric_completion_rate'] = df['total_biometric'] / (df['total_enrolment'] + 1)
        
        return df
    
    def save_processed_datasets(self, datasets: Dict[str, pd.DataFrame], output_dir: str = None):
        """Save processed datasets to CSV files"""
        if output_dir is None:
            output_dir = self.config.data_paths.processed_dir
        
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        for name, df in datasets.items():
            output_path = f"{output_dir}/{name}_processed.csv"
            df.to_csv(output_path, index=False)
            self.logger.info(f"Saved {name} dataset to {output_path} ({len(df)} rows)")
        
        # Save summary statistics
        summary_path = f"{output_dir}/processing_summary.json"
        summary = {
            'processing_timestamp': datetime.now().isoformat(),
            'datasets_processed': list(datasets.keys()),
            'total_rows': sum(len(df) for df in datasets.values()),
            'dataset_details': {
                name: {
                    'rows': len(df),
                    'columns': len(df.columns),
                    'memory_mb': df.memory_usage(deep=True).sum() / 1024 / 1024
                }
                for name, df in datasets.items()
            }
        }
        
        import json
        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2, default=str)
        
        self.logger.info(f"Processing summary saved to {summary_path}")
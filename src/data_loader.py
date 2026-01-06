"""
Data loading and validation system for Aadhaar Trend Analysis
Handles efficient loading of large CSV datasets with validation
"""
import pandas as pd
import numpy as np
import os
import glob
import logging
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from datetime import datetime

from .config import CONFIG
from .utils import setup_logging, get_file_info, validate_csv_schema, memory_usage_mb

logger = setup_logging()

class DataLoader:
    """
    Efficient data loader for Aadhaar datasets with validation and chunking support
    """
    
    def __init__(self, config=None):
        self.config = config or CONFIG
        self.logger = logging.getLogger(__name__)
        
        # Expected schemas for each data type
        self.schemas = {
            'demographic': ['date', 'state', 'district', 'pincode', 'demo_age_5_17', 'demo_age_17_'],
            'enrolment': ['date', 'state', 'district', 'pincode', 'age_0_5', 'age_5_17', 'age_18_greater'],
            'biometric': ['date', 'state', 'district', 'pincode', 'bio_age_5_17', 'bio_age_17_']
        }
        
        # Optimized data types for memory efficiency
        self.dtypes = {
            'demographic': {
                'state': 'category',
                'district': 'category',
                'pincode': 'int32',
                'demo_age_5_17': 'int16',
                'demo_age_17_': 'int16'
            },
            'enrolment': {
                'state': 'category',
                'district': 'category', 
                'pincode': 'int32',
                'age_0_5': 'int16',
                'age_5_17': 'int16',
                'age_18_greater': 'int16'
            },
            'biometric': {
                'state': 'category',
                'district': 'category',
                'pincode': 'int32',
                'bio_age_5_17': 'int16',
                'bio_age_17_': 'int16'
            }
        }
    
    def get_data_files(self, data_type: str) -> List[str]:
        """Get list of CSV files for a specific data type"""
        if data_type == 'demographic':
            pattern = f"{self.config.data_paths.demographic_dir}/*.csv"
        elif data_type == 'enrolment':
            pattern = f"{self.config.data_paths.enrolment_dir}/*.csv"
        elif data_type == 'biometric':
            pattern = f"{self.config.data_paths.biometric_dir}/*.csv"
        else:
            raise ValueError(f"Unknown data type: {data_type}")
        
        files = glob.glob(pattern)
        files.sort()  # Ensure consistent ordering
        
        self.logger.info(f"Found {len(files)} {data_type} files")
        return files
    
    def validate_file(self, file_path: str, data_type: str) -> Dict[str, Any]:
        """Validate a single CSV file"""
        self.logger.info(f"Validating {file_path}")
        
        # Get file info
        file_info = get_file_info(file_path)
        if not file_info["exists"]:
            return {"valid": False, "error": "File does not exist"}
        
        try:
            # Read first few rows to validate schema
            sample_df = pd.read_csv(file_path, nrows=100)
            schema_validation = validate_csv_schema(sample_df, self.schemas[data_type])
            
            validation_result = {
                "valid": schema_validation["valid"],
                "file_info": file_info,
                "schema_validation": schema_validation
            }
            
            if not schema_validation["valid"]:
                validation_result["error"] = f"Schema mismatch: missing {schema_validation['missing_columns']}"
            
            return validation_result
            
        except Exception as e:
            return {"valid": False, "error": str(e)}
    
    def load_csv_chunk(self, file_path: str, data_type: str, chunk_size: Optional[int] = None) -> pd.DataFrame:
        """Load a single CSV file with optimizations"""
        chunk_size = chunk_size or self.config.analysis.chunk_size
        
        try:
            # Load with optimized dtypes and date parsing
            df = pd.read_csv(
                file_path,
                dtype=self.dtypes[data_type],
                parse_dates=['date'],
                date_format='%d-%m-%Y',  # Updated for pandas 2.0+
                chunksize=None  # Load entire file for now, can add chunking later
            )
            
            self.logger.info(f"Loaded {len(df)} rows from {os.path.basename(file_path)}")
            return df
            
        except Exception as e:
            self.logger.error(f"Error loading {file_path}: {str(e)}")
            raise
    
    def load_demographic_data(self, validate: bool = True) -> pd.DataFrame:
        """Load all demographic data files"""
        self.logger.info("Loading demographic data...")
        
        files = self.get_data_files('demographic')
        if not files:
            raise FileNotFoundError("No demographic data files found")
        
        dataframes = []
        total_rows = 0
        
        for file_path in files:
            if validate:
                validation = self.validate_file(file_path, 'demographic')
                if not validation["valid"]:
                    self.logger.warning(f"Skipping invalid file {file_path}: {validation.get('error')}")
                    continue
            
            df = self.load_csv_chunk(file_path, 'demographic')
            dataframes.append(df)
            total_rows += len(df)
            
            # Memory check
            current_memory = memory_usage_mb()
            if current_memory > self.config.analysis.memory_limit_gb * 1024:
                self.logger.warning(f"Memory usage ({current_memory:.1f}MB) approaching limit")
        
        # Combine all dataframes
        combined_df = pd.concat(dataframes, ignore_index=True)
        self.logger.info(f"Combined demographic data: {len(combined_df)} total rows")
        
        return combined_df
    
    def load_enrolment_data(self, validate: bool = True) -> pd.DataFrame:
        """Load all enrolment data files"""
        self.logger.info("Loading enrolment data...")
        
        files = self.get_data_files('enrolment')
        if not files:
            raise FileNotFoundError("No enrolment data files found")
        
        dataframes = []
        
        for file_path in files:
            if validate:
                validation = self.validate_file(file_path, 'enrolment')
                if not validation["valid"]:
                    self.logger.warning(f"Skipping invalid file {file_path}: {validation.get('error')}")
                    continue
            
            df = self.load_csv_chunk(file_path, 'enrolment')
            dataframes.append(df)
        
        combined_df = pd.concat(dataframes, ignore_index=True)
        self.logger.info(f"Combined enrolment data: {len(combined_df)} total rows")
        
        return combined_df
    
    def load_biometric_data(self, validate: bool = True) -> pd.DataFrame:
        """Load all biometric data files"""
        self.logger.info("Loading biometric data...")
        
        files = self.get_data_files('biometric')
        if not files:
            raise FileNotFoundError("No biometric data files found")
        
        dataframes = []
        
        for file_path in files:
            if validate:
                validation = self.validate_file(file_path, 'biometric')
                if not validation["valid"]:
                    self.logger.warning(f"Skipping invalid file {file_path}: {validation.get('error')}")
                    continue
            
            df = self.load_csv_chunk(file_path, 'biometric')
            dataframes.append(df)
        
        combined_df = pd.concat(dataframes, ignore_index=True)
        self.logger.info(f"Combined biometric data: {len(combined_df)} total rows")
        
        return combined_df
    
    def load_all_data(self, validate: bool = True) -> Dict[str, pd.DataFrame]:
        """Load all data types and return as dictionary"""
        self.logger.info("Loading all Aadhaar datasets...")
        
        start_time = datetime.now()
        
        data = {
            'demographic': self.load_demographic_data(validate),
            'enrolment': self.load_enrolment_data(validate),
            'biometric': self.load_biometric_data(validate)
        }
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        total_rows = sum(len(df) for df in data.values())
        self.logger.info(f"Loaded {total_rows:,} total rows in {duration:.1f} seconds")
        
        return data
    
    def save_consolidated_data(self, data: Dict[str, pd.DataFrame], format: str = 'csv'):
        """Save consolidated data to processed directory"""
        self.logger.info(f"Saving consolidated data in {format} format...")
        
        for data_type, df in data.items():
            if format == 'csv':
                output_path = f"{self.config.data_paths.processed_dir}/{data_type}_consolidated.csv"
                df.to_csv(output_path, index=False)
            elif format == 'parquet':
                output_path = f"{self.config.data_paths.processed_dir}/{data_type}_consolidated.parquet"
                df.to_parquet(output_path, index=False)
            else:
                raise ValueError(f"Unsupported format: {format}")
            
            self.logger.info(f"Saved {data_type} data: {len(df)} rows to {output_path}")
    
    def get_data_summary(self, data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """Generate summary statistics for loaded data"""
        summary = {}
        
        for data_type, df in data.items():
            summary[data_type] = {
                'total_rows': len(df),
                'date_range': {
                    'start': df['date'].min().strftime('%Y-%m-%d'),
                    'end': df['date'].max().strftime('%Y-%m-%d')
                },
                'unique_states': df['state'].nunique(),
                'unique_districts': df['district'].nunique(),
                'unique_pincodes': df['pincode'].nunique(),
                'memory_usage_mb': df.memory_usage(deep=True).sum() / 1024 / 1024
            }
        
        return summary
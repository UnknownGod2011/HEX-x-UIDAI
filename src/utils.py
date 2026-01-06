"""
Utility functions for Aadhaar Trend Analysis System
"""
import logging
import os
import pandas as pd
from typing import List, Dict, Any, Optional
from datetime import datetime
import json

def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None):
    """Setup logging configuration"""
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(log_file) if log_file else logging.NullHandler()
        ]
    )
    return logging.getLogger(__name__)

def get_file_info(file_path: str) -> Dict[str, Any]:
    """Get information about a file"""
    if not os.path.exists(file_path):
        return {"exists": False}
    
    stat = os.stat(file_path)
    return {
        "exists": True,
        "size_mb": stat.st_size / (1024 * 1024),
        "modified": datetime.fromtimestamp(stat.st_mtime),
        "rows": sum(1 for _ in open(file_path)) - 1 if file_path.endswith('.csv') else None
    }

def validate_csv_schema(df: pd.DataFrame, expected_columns: List[str]) -> Dict[str, Any]:
    """Validate CSV file schema"""
    missing_columns = set(expected_columns) - set(df.columns)
    extra_columns = set(df.columns) - set(expected_columns)
    
    return {
        "valid": len(missing_columns) == 0,
        "missing_columns": list(missing_columns),
        "extra_columns": list(extra_columns),
        "total_columns": len(df.columns),
        "total_rows": len(df)
    }

def standardize_geographic_names(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Standardize geographic names (states, districts)"""
    # Common standardizations
    standardizations = {
        # State name standardizations
        'Uttar Pradesh': ['UP', 'U.P.', 'Uttar Pradesh'],
        'Madhya Pradesh': ['MP', 'M.P.', 'Madhya Pradesh'],
        'Himachal Pradesh': ['HP', 'H.P.', 'Himachal Pradesh'],
        'Andhra Pradesh': ['AP', 'A.P.', 'Andhra Pradesh'],
        'West Bengal': ['WB', 'W.B.', 'West Bengal'],
        'Tamil Nadu': ['TN', 'T.N.', 'Tamil Nadu'],
        
        # Common district name issues
        'Bengaluru Urban': ['Bangalore Urban', 'Bengaluru', 'Bangalore'],
        'Mumbai Suburban': ['Mumbai Sub', 'Mumbai Suburban'],
    }
    
    df_copy = df.copy()
    for standard_name, variations in standardizations.items():
        for variation in variations:
            df_copy[column] = df_copy[column].str.replace(variation, standard_name, regex=False)
    
    return df_copy

def memory_usage_mb() -> float:
    """Get current memory usage in MB"""
    try:
        import psutil
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024
    except ImportError:
        # psutil not available, return 0
        return 0.0

def save_analysis_metadata(metadata: Dict[str, Any], output_path: str):
    """Save analysis metadata to JSON file"""
    metadata['timestamp'] = datetime.now().isoformat()
    try:
        metadata['memory_usage_mb'] = memory_usage_mb()
    except:
        metadata['memory_usage_mb'] = 0.0
    
    with open(output_path, 'w') as f:
        json.dump(metadata, f, indent=2, default=str)

def format_number(num: float, precision: int = 2) -> str:
    """Format numbers for display"""
    if num >= 1_000_000:
        return f"{num/1_000_000:.{precision}f}M"
    elif num >= 1_000:
        return f"{num/1_000:.{precision}f}K"
    else:
        return f"{num:.{precision}f}"
"""
Configuration management for Aadhaar Trend Analysis System
"""
import os
from dataclasses import dataclass
from typing import Dict, List, Optional

@dataclass
class DataPaths:
    """Data file paths configuration"""
    demographic_dir: str = "api_data_aadhar_demographic/api_data_aadhar_demographic"
    enrolment_dir: str = "api_data_aadhar_enrolment/api_data_aadhar_enrolment"
    biometric_dir: str = "api_data_aadhar_biometric/api_data_aadhar_biometric"
    processed_dir: str = "data/processed"
    output_dir: str = "output"

@dataclass
class AnalysisConfig:
    """Analysis parameters configuration"""
    # Data processing
    chunk_size: int = 50000
    memory_limit_gb: float = 4.0
    
    # Analysis parameters
    correlation_threshold: float = 0.5
    anomaly_detection_method: str = "isolation_forest"
    seasonal_periods: List[int] = None
    
    # Visualization
    chart_style: str = "seaborn-v0_8"
    figure_size: tuple = (12, 8)
    dpi: int = 300
    
    # Report generation
    report_template: str = "templates/hackathon_report.html"
    include_code_snippets: bool = True
    
    def __post_init__(self):
        if self.seasonal_periods is None:
            self.seasonal_periods = [7, 30, 90, 365]  # Daily, monthly, quarterly, yearly

@dataclass
class SystemConfig:
    """System-wide configuration"""
    data_paths: DataPaths
    analysis: AnalysisConfig
    
    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = "logs/aadhaar_analysis.log"
    
    # Performance
    n_jobs: int = -1  # Use all available cores
    random_state: int = 42
    
    @classmethod
    def default(cls) -> 'SystemConfig':
        """Create default configuration"""
        return cls(
            data_paths=DataPaths(),
            analysis=AnalysisConfig()
        )
    
    def create_directories(self):
        """Create necessary directories"""
        dirs_to_create = [
            self.data_paths.processed_dir,
            self.data_paths.output_dir,
            "logs",
            "reports",
            "charts"
        ]
        
        for directory in dirs_to_create:
            os.makedirs(directory, exist_ok=True)

# Global configuration instance
CONFIG = SystemConfig.default()
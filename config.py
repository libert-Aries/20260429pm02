import os
from datetime import datetime

class Config:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    
    INPUT_DIR = os.path.join(BASE_DIR, 'input')
    OUTPUT_DIR = os.path.join(BASE_DIR, 'output')
    
    SCHEDULE_TIME = '08:00'
    
    SIMILARITY_THRESHOLD = 0.7
    
    SUPPORTED_EXTENSIONS = ['.txt', '.md', '.docx', '.pdf']
    
    SUMMARY_MAX_LENGTH = 500
    SUMMARY_MIN_LENGTH = 100
    
    DATE_FORMAT = '%Y-%m-%d'
    DATETIME_FORMAT = '%Y-%m-%d %H:%M:%S'
    
    @staticmethod
    def ensure_directories():
        for directory in [Config.INPUT_DIR, Config.OUTPUT_DIR]:
            if not os.path.exists(directory):
                os.makedirs(directory)
                print(f'Created directory: {directory}')

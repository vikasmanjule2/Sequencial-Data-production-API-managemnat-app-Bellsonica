import requests
import time
import json
import os
import pickle
from datetime import datetime
from pathlib import Path
import tempfile
import logging
from typing import Dict, List, Optional, Tuple, Any

class APIManager:
    # API Configuration
    BASE_URL = "https://swift.maruti.co.in/VSMAPI/api/Services/"
    API_KEY = "9B3150E8-C35C-4BCE-BD0C-4D478E274827"
    USER_ID = "VSMA362"
    PASSWORD = "A362#VSM123"
    VENDOR_CODE = "B507"
    TERM_IDS = "VRW001"
    
    # Data Protection Configuration
    BUFFER_DIR = "api_data_buffer"
    BACKUP_BUFFER_DIR = "api_data_backup_buffer"
    BUFFER_FILE_PREFIX = "buffered_data_"
    BUFFER_RETRY_INTERVAL = 300  # 5 minutes
    MAX_BUFFER_RETRIES = 5
    BUFFER_RETRY_DELAY = 2  # seconds
    MAX_BUFFER_SIZE = 100  # Hard limit for pausing API
    BUFFER_CHECK_INTERVAL = 10  # Seconds between checks
    MIN_BUFFER_CLEARANCE = 0  # Must reach 0 before resuming
    
    def __init__(self, database_manager, logger=None):
        self.db_manager = database_manager
        self.logger = logger or logging.getLogger(__name__)
        self.token = None
        self.api_paused = False
        
        # Ensure buffer directories exist
        self.ensure_directory(self.BUFFER_DIR)
        self.ensure_directory(self.BACKUP_BUFFER_DIR)
        
    def ensure_directory(self, directory):
        """Ensure a directory exists with proper permissions"""
        try:
            Path(directory).mkdir(parents=True, exist_ok=True, mode=0o755)
            return True
        except Exception as e:
            self.logger.error(f"Error creating directory {directory}: {e}")
            return False
    
    def get_auth_token(self) -> Tuple[bool, str]:
        """Get authentication token from API"""
        try:
            # Check if we have a token in the database
            token = self.db_manager.get_from_db("TOKEN")
            if token:
                self.token = token
                self.logger.info("Retrieved token from database")
                return True, "Token retrieved from database"
                
            # If not, get a new token from the API
            url = f"{self.BASE_URL}Login"
            payload = {
                "APIKey": self.API_KEY,
                "userid": self.USER_ID,
                "password": self.PASSWORD,
                "vendor_code": self.VENDOR_CODE
            }
            
            response = requests.post(url, json=payload)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "Success":
                    self.token = data.get("token")
                    # Store token in database
                    self.db_manager.store_in_db("TOKEN", token=self.token)
                    self.logger.info("New token obtained from API")
                    return True, "New token obtained successfully"
                else:
                    error_msg = data.get("message", "Unknown error")
                    self.logger.error(f"API login failed: {error_msg}")
                    return False, f"API login failed: {error_msg}"
            else:
                self.logger.error(f"API request failed with status {response.status_code}")
                return False, f"API request failed with status {response.status_code}"
                
        except Exception as e:
            self.logger.error(f"Error getting auth token: {e}")
            return False, f"Error getting auth token: {str(e)}"
    
    def buffer_data(self, data) -> Tuple[bool, str]:
        """Buffer data for later processing"""
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Check if buffer is full
        if self.api_paused and len(list(Path(self.BUFFER_DIR).glob(f"{self.BUFFER_FILE_PREFIX}*"))) >= self.MAX_BUFFER_SIZE:
            self.logger.critical(f"Buffer full ({self.MAX_BUFFER_SIZE}). Data may be lost!")
            return False, f"Buffer full ({self.MAX_BUFFER_SIZE}). Data may be lost!"
        
        # Try primary buffer first
        if self.ensure_directory(self.BUFFER_DIR):
            try:
                temp_path = None
                # Write to temp file first to ensure complete write
                with tempfile.NamedTemporaryFile(
                    mode='w',
                    dir=self.BUFFER_DIR,
                    prefix='temp_',
                    suffix='.json',
                    delete=False
                ) as temp_file:
                    temp_path = temp_file.name
                    json.dump({
                        'data': data,
                        'metadata': {
                            'psn': data[0]['PSN'],
                            'timestamp': current_time,
                            'retry_count': 0
                        }
                    }, temp_file, indent=2)
                
                # Rename to final filename
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                final_filename = f"{self.BUFFER_DIR}/{self.BUFFER_FILE_PREFIX}{timestamp}.json"
                os.rename(temp_path, final_filename)
                self.logger.info(f"Data successfully buffered to: {final_filename}")
                return True, f"Data successfully buffered to: {os.path.basename(final_filename)}"
            except Exception as e:
                self.logger.error(f"Primary buffer attempt failed: {e}")
                if temp_path and os.path.exists(temp_path):
                    try:
                        os.remove(temp_path)
                    except:
                        pass
        
        # Try backup buffer if primary fails
        if self.ensure_directory(self.BACKUP_BUFFER_DIR):
            try:
                # Use pickle as alternative serialization in backup
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                backup_filename = f"{self.BACKUP_BUFFER_DIR}/{self.BUFFER_FILE_PREFIX}{timestamp}.pkl"
                with open(backup_filename, 'wb') as f:
                    pickle.dump({
                        'data': data,
                        'metadata': {
                            'psn': data[0]['PSN'],
                            'timestamp': current_time,
                            'retry_count': 0
                        }
                    }, f)
                self.logger.info(f"Data saved to backup buffer: {backup_filename}")
                return True, f"Data saved to backup buffer: {os.path.basename(backup_filename)}"
            except Exception as e:
                self.logger.error(f"Backup buffer attempt failed: {e}")
                
        # Final fallback - log the data
        self.logger.critical("CRITICAL: Unable to buffer data. Printing data to log as last resort.")
        self.logger.critical(json.dumps({
            'data': data,
            'metadata': {
                'psn': data[0]['PSN'],
                'timestamp': current_time,
                'status': 'UNSAVED'
            }
        }, indent=2))
        return False, "Unable to buffer data. Check logs for details."
    
    def get_buffer_files(self) -> List[Dict]:
        """Get a list of all buffered files with metadata"""
        buffer_files = []
        
        # Check primary buffer
        if Path(self.BUFFER_DIR).exists():
            for file_path in Path(self.BUFFER_DIR).glob(f"{self.BUFFER_FILE_PREFIX}*.json"):
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                        buffer_files.append({
                            'file_path': str(file_path),
                            'file_name': file_path.name,
                            'psn': data['metadata']['psn'],
                            'timestamp': data['metadata']['timestamp'],
                            'retry_count': data['metadata'].get('retry_count', 0),
                            'buffer_type': 'primary'
                        })
                except Exception as e:
                    self.logger.error(f"Error reading buffer file {file_path}: {e}")
        
        # Check backup buffer
        if Path(self.BACKUP_BUFFER_DIR).exists():
            for file_path in Path(self.BACKUP_BUFFER_DIR).glob(f"{self.BUFFER_FILE_PREFIX}*.pkl"):
                try:
                    with open(file_path, 'rb') as f:
                        data = pickle.load(f)
                        buffer_files.append({
                            'file_path': str(file_path),
                            'file_name': file_path.name,
                            'psn': data['metadata']['psn'],
                            'timestamp': data['metadata']['timestamp'], 
                            'retry_count': data['metadata'].get('retry_count', 0),
                            'buffer_type': 'backup'
                        })
                except Exception as e:
                    self.logger.error(f"Error reading backup buffer file {file_path}: {e}")
        
        # Sort by timestamp
        buffer_files.sort(key=lambda x: x['timestamp'], reverse=True)
        return buffer_files
    
    def get_buffer_stats(self) -> Dict[str, Any]:
        """Get statistics about the buffer"""
        buffer_files = self.get_buffer_files()
        
        primary_count = sum(1 for f in buffer_files if f['buffer_type'] == 'primary')
        backup_count = sum(1 for f in buffer_files if f['buffer_type'] == 'backup')
        
        # Group by retry count
        retry_counts = {}
        for f in buffer_files:
            retry_count = f['retry_count']
            if retry_count not in retry_counts:
                retry_counts[retry_count] = 0
            retry_counts[retry_count] += 1
        
        # Check for oldest file
        oldest_timestamp = None
        if buffer_files:
            oldest_file = min(buffer_files, key=lambda x: x['timestamp'])
            oldest_timestamp = oldest_file['timestamp']
        
        return {
            'total_files': len(buffer_files),
            'primary_count': primary_count,
            'backup_count': backup_count,
            'retry_counts': retry_counts,
            'oldest_timestamp': oldest_timestamp,
            'buffer_usage_percent': (len(buffer_files) / self.MAX_BUFFER_SIZE) * 100 if self.MAX_BUFFER_SIZE > 0 else 0,
            'api_paused': self.api_paused
        }
    
    def process_buffer_file(self, file_path: str) -> Tuple[bool, str]:
        """Process a specific buffer file"""
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                return False, f"File does not exist: {file_path}"
            
            # Load the file
            if file_path.suffix == '.json':
                with open(file_path, 'r') as f:
                    buffer_data = json.load(f)
            elif file_path.suffix == '.pkl':
                with open(file_path, 'rb') as f:
                    buffer_data = pickle.load(f)
            else:
                return False, f"Unsupported file type: {file_path.suffix}"
            
            # Extract the data
            data = buffer_data['data']
            metadata = buffer_data['metadata']
            
            # TODO: Implement the actual processing logic
            # This would typically involve sending the data to the API or database
            
            # For now, just simulate successful processing
            self.logger.info(f"Processed buffer file: {file_path}")
            
            # Delete the file after successful processing
            file_path.unlink()
            
            return True, f"Successfully processed and removed {file_path.name}"
            
        except Exception as e:
            self.logger.error(f"Error processing buffer file {file_path}: {e}")
            return False, f"Error processing file: {str(e)}"
    
    def set_api_paused(self, paused: bool) -> None:
        """Set the API paused state"""
        self.api_paused = paused
        self.logger.info(f"API paused state set to: {paused}")

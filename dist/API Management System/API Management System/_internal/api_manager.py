import requests
import time
import json
import os
import pickle
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import logging
from typing import Dict, List, Optional, Tuple, Any
import threading
import traceback

class APIManager:
    """Class to manage API interactions"""
    BASE_URL = "https://swift.maruti.co.in/VSMAPI/api/Services/"
    API_KEY = "9B3150E8-C35C-4BCE-BD0C-4D478E274827"
    USER_ID = "VSMA362"
    PASSWORD = "A362#VSM123"
    VENDOR_CODE = "B507"
    TERM_IDS = "VRW001"
    
    # Constants
    API_CALL_INTERVAL = 2  # Default 2 seconds between API calls
    BUFFER_CHECK_INTERVAL = 1  # Default 1 second for buffer checks
    BUFFER_PROCESS_DELAY = 5  # Default 5 seconds before processing buffer files
    AUTO_PROCESS_ENABLED = True  # Auto processing enabled by default
    BUFFER_FILE_PREFIX = "buffer_"
    BUFFER_DIR = "buffer"
    MAX_BUFFER_SIZE = 1000
    BUFFER_FILE_TTL = 3600  # 1 hour in seconds
    RETRY_DELAY = 60  # 1 minute delay between retries
    MAX_RETRIES = 3
    MAX_BUFFER_RETRIES = 5  # Maximum number of retries for buffer files
    
    # Data Protection Configuration
    BACKUP_BUFFER_DIR = "api_data_backup_buffer"
   # BACKUP_BUFFER_DIR = "api_data_buffer"
    BUFFER_RETRY_INTERVAL = 1  # 1 second
    MIN_BUFFER_CLEARANCE = 0  # Must reach 0 before resuming
    
    def __init__(self, db_manager=None, logger=None):
        self.db_manager = db_manager or DatabaseManager(logger)
        self.logger = logger or logging.getLogger(__name__)
        self.buffer = []
        self.response_history = []
        self.start_time = datetime.now()
        self.last_check_time = None
        self.is_authenticated = False
        self.token = None
        self.api_paused = False
        self.auto_process_timer = None
        self.auto_process_enabled = self.AUTO_PROCESS_ENABLED
        self.buffer_process_timer = None
        self.buffer_process_delay = self.BUFFER_PROCESS_DELAY
        self.api_call_interval = self.API_CALL_INTERVAL  # Default 1 second for API calls
        
        # Add API calling interval (in seconds)
        self.api_timer = None
        self.is_api_calling = False
        # Serialize all outgoing GetSequenceData calls to avoid overlap
        self._call_lock = threading.Lock()
        
        # Add API health monitoring
        self.last_api_call_time = None
        self.api_health_check_timer = None
        self.api_health_check_interval = 120  # Check every 2 minutes
        self.max_api_silence_duration = 120  # Max 2 minutes without API calls
        
        # SP Configuration
        self.auto_sp_call = True
        self.sp_threshold = 0
        self.sp_name = "Sort_Terminal_Data_SP"
        
        # Ensure buffer directories exist
        self.ensure_directory(self.BUFFER_DIR)
        self.ensure_directory(self.BACKUP_BUFFER_DIR)
        
        # Start API calling
        self.start_api_calling()
        
        # Start automatic buffer processing
        self.set_auto_process_enabled(self.AUTO_PROCESS_ENABLED)
        
        # Start API health monitoring
        self.start_api_health_monitoring()

    def restart_api_service(self):
        """Force restart of the entire API service"""
        self.logger.warning("Force restarting API service...")
        
        # Stop all timers
        self.stop_api_calling()
        self.stop_api_health_monitoring()
        
        # Clear token and reset authentication
        self.token = None
        self.is_authenticated = False
        if self.db_manager:
            self.db_manager.delete_data("TOKEN")
        
        # Reset last API call time
        self.last_api_call_time = None
        
        # Start everything again
        self.start_api_calling()
        self.start_api_health_monitoring()
        
        self.logger.info("API service restarted successfully")
    
    def ensure_directory(self, directory):
        """Ensure a directory exists with proper permissions"""
        try:
            Path(directory).mkdir(parents=True, exist_ok=True, mode=0o755)
            return True
        except Exception as e:
            self.logger.error(f"Error creating directory {directory}: {e}")
            return False
    
    def start_api_calling(self):
        """Start continuous API calling with interval"""
        if not self.is_api_calling:
            # Ensure we have valid credentials before starting
            if not self.token:
                if not self.get_auth_token():
                    self.logger.error("Failed to initialize authentication")
                    return
                
            self.is_api_calling = True
            self.last_api_call_time = datetime.now()
            self.logger.info("Starting API calling with interval: %d seconds", self.api_call_interval)
            self._schedule_next_api_call()
            
    def stop_api_calling(self):
        """Stop continuous API calling"""
        self.is_api_calling = False
        if self.api_timer:
            self.api_timer.cancel()
        self.logger.info("API calling stopped")
            
    def start_api_health_monitoring(self):
        """Start monitoring API health and auto-restart if needed"""
        if self.api_health_check_timer:
            self.api_health_check_timer.cancel()
        
        self.api_health_check_timer = threading.Timer(
            self.api_health_check_interval, 
            self._check_api_health_and_restart
        )
        self.api_health_check_timer.start()
        self.logger.info("API health monitoring started (check interval: %d seconds)", self.api_health_check_interval)
    
    def stop_api_health_monitoring(self):
        """Stop API health monitoring"""
        if self.api_health_check_timer:
            self.api_health_check_timer.cancel()
            self.api_health_check_timer = None
        self.logger.info("API health monitoring stopped")
    
    def _check_api_health_and_restart(self):
        """Check API health and restart if needed"""
        try:
            current_time = datetime.now()
            
            # Check if API is calling
            if not self.is_api_calling:
                self.logger.warning("API is not calling - attempting to restart")
                self.start_api_calling()
            
            # Check if API calls are happening
            elif self.last_api_call_time:
                time_since_last_call = (current_time - self.last_api_call_time).total_seconds()
                if time_since_last_call > self.max_api_silence_duration:
                    self.logger.warning(
                        "No API calls for %d seconds (threshold: %d) - restarting API",
                        time_since_last_call, self.max_api_silence_duration
                    )
                    # Force restart
                    self.stop_api_calling()
                    self.start_api_calling()
            else:
                # No last API call time recorded
                self.logger.warning("No API call time recorded - forcing restart")
                self.stop_api_calling()
                self.start_api_calling()
            
        except Exception as e:
            self.logger.error(f"Error in API health check: {e}")
        
        # Schedule next health check
        if self.is_api_calling:  # Only continue monitoring if API should be running
            self.api_health_check_timer = threading.Timer(
                self.api_health_check_interval, 
                self._check_api_health_and_restart
            )
            self.api_health_check_timer.start()
    
    def _schedule_next_api_call(self):
        """Schedule next API call"""
        if self.is_api_calling:
            self.api_timer = threading.Timer(self.api_call_interval, self._api_call_cycle)
            self.api_timer.start()
            
    def _api_call_cycle(self):
        """One cycle of API calling"""
        try:
            # Update last API call time
            self.last_api_call_time = datetime.now()
            
            # Log that API cycle is starting
            self.logger.info("API call cycle started at %s", self.last_api_call_time.strftime('%Y-%m-%d %H:%M:%S'))
            
            # Check buffer status before making API call
            buffer_stats = self.get_buffer_stats()
            if buffer_stats['total_files'] >= self.MAX_BUFFER_SIZE:
                self.logger.info(f"Buffer has {buffer_stats['total_files']} files (max {self.MAX_BUFFER_SIZE}) - pausing API calls")
                self.stop_api_calling()
                return

            # Check if API is paused
            if self.api_paused:
                self.logger.info("API is paused")
                return

            # Ensure we have valid token
            if not self.token or not self._validate_token(self.token):
                if not self.get_auth_token():
                    self.logger.error("Failed to get authentication token")
                    self._schedule_next_api_call()
                    return

            # Get encrypted API key from database
            encrypted_apikey = self.db_manager.get_from_db("API_KEY")
            if not encrypted_apikey:
                self.logger.error("Failed to get encrypted API key")
                self._schedule_next_api_call()
                return

            # Prepare headers and payload
            headers = {
                "authToken": self.token,
                "ApiKey": encrypted_apikey
            }
            payload = {
                "VendorCode": self.VENDOR_CODE,
                "TermId": self.TERM_IDS
            }

            # Make API call (serialized)
            url = f"{self.BASE_URL}GetSequenceData"
            start_time = datetime.now()
            try:
                with self._call_lock:
                    response = requests.post(url, json=payload, headers=headers, timeout=10)
                duration = (datetime.now() - start_time).total_seconds() * 1000

                # Log API response
                try:
                    json_response = response.json()
                    # Log the complete response
                    self.logger.info(f"API Response: {json.dumps(json_response, indent=2)}")
                    
                    # Store response in history
                    response_data = {
                        "endpoint": "GetSequenceData",
                        "status": "Success" if response.status_code == 200 else "Error",
                        "status_code": response.status_code,
                        "duration": int(duration),
                        "response": json_response  # Store the complete response
                    }
                    self.response_history.append(response_data)

                    if response.status_code == 200:
                        try:
                            data = json_response  # Use the complete response
                            if data.get("Status") == "1":
                                terminal_data = data.get("Data", [])
                                self.logger.info(f"Successfully fetched {len(terminal_data)} records")
                                
                                # Try to insert data into SQL
                                try:
                                    self.store_new_data_in_db(terminal_data)
                                    self.logger.info("Data successfully inserted into SQL")
                                except Exception as sql_error:
                                    self.logger.error(f"SQL insertion failed: {str(sql_error)}")
                                    # Store failed data in buffer
                                    buffer_data = {
                                        "Status": data.get("Status"),
                                        "Message": data.get("Message"),
                                        "Data": terminal_data
                                    }
                                    # Ensure JSON is properly formatted before storing
                                    buffer_json = json.dumps(buffer_data, indent=2, ensure_ascii=False)
                                    try:
                                        success, message = self.buffer_data(json.loads(buffer_json))
                                        if success:
                                            self.logger.info(f"Failed data stored in buffer: {message}")
                                            self.stop_api_calling()  # Pause API calls when buffer has data
                                        else:
                                            self.logger.error(f"Failed to store data in buffer: {message}")
                                    except Exception as buffer_error:
                                        self.logger.error(f"Buffer storage failed: {str(buffer_error)}")
                                
                            else:
                                error_msg = data.get('Message', 'Unknown error')
                                self.logger.error(f"API data fetch failed: {error_msg}")
                                # Check if authentication failed
                                if "authentication" in error_msg.lower() or "unauthorized" in error_msg.lower():
                                    self.logger.info("Authentication failed - regenerating token")
                                    self.token = None
                                    if self.db_manager:
                                        self.db_manager.delete_data("TOKEN")
                                    self.is_authenticated = False
                                    if not self.get_auth_token():
                                        self.logger.error("Failed to regenerate token")
                        except json.JSONDecodeError as decode_error:
                            self.logger.error(f"Failed to decode API response: {str(decode_error)}")
                            self.logger.error(f"Raw response: {response.text}")
                            # Store the raw response in buffer
                            buffer_data = {
                                "Status": "Error",
                                "Message": f"JSON Decode Error: {str(decode_error)}",
                                "Data": []
                            }
                            buffer_json = json.dumps(buffer_data, indent=2, ensure_ascii=False)
                            try:
                                success, message = self.buffer_data(json.loads(buffer_json))
                                if success:
                                    self.logger.info(f"Failed response stored in buffer: {message}")
                                    self.stop_api_calling()
                                else:
                                    self.logger.error(f"Failed to store failed response in buffer: {message}")
                            except Exception as buffer_error:
                                self.logger.error(f"Buffer storage failed: {str(buffer_error)}")
                        except Exception as e:
                            self.logger.error(f"Error processing API response: {str(e)}")
                            self.logger.error(f"Raw response: {response.text}")
                            # Store the raw response in buffer
                            buffer_data = {
                                "Status": "Error",
                                "Message": f"Processing Error: {str(e)}",
                                "Data": []
                            }
                            buffer_json = json.dumps(buffer_data, indent=2, ensure_ascii=False)
                            try:
                                success, message = self.buffer_data(json.loads(buffer_json))
                                if success:
                                    self.logger.info(f"Failed response stored in buffer: {message}")
                                    self.stop_api_calling()
                                else:
                                    self.logger.error(f"Failed to store failed response in buffer: {message}")
                            except Exception as buffer_error:
                                self.logger.error(f"Buffer storage failed: {str(buffer_error)}")
                    else:
                        self.logger.error(f"API call failed with status code: {response.status_code}")
                        if response.status_code == 401:
                            self.logger.info("Authentication failed - regenerating token")
                            self.token = None
                            if self.db_manager:
                                self.db_manager.delete_data("TOKEN")
                            self.is_authenticated = False
                            if not self.get_auth_token():
                                self.logger.error("Failed to regenerate token")
                except json.JSONDecodeError:
                    self.logger.error("Invalid JSON response")
            except requests.RequestException as e:
                self.logger.error(f"API request failed: {str(e)}")
                # Store failed request in buffer
                buffer_data = {
                    "Status": "0",
                    "Message": f"API Request Failed: {str(e)}",
                    "Data": []
                }
                # Ensure JSON is properly formatted before storing
                buffer_json = json.dumps(buffer_data, indent=2)
                success, message = self.buffer_data(json.loads(buffer_json))
                if success:
                    self.logger.info(f"Failed request stored in buffer: {message}")
                    self.stop_api_calling()  # Pause API calls when buffer has data
                else:
                    self.logger.error(f"Failed to store failed request in buffer: {message}")

        except Exception as e:
            self.logger.error(f"Error in API call cycle: {str(e)}")

        # Schedule next call with configured delay
        self._schedule_next_api_call()

    def set_api_call_interval(self, interval: int) -> None:
        """Set the API call interval (in seconds)"""
        self.api_call_interval = max(1, min(60, interval))  # Limit between 1 and 60 seconds
        self.logger.info(f"API call interval set to: {self.api_call_interval} seconds")
        if self.api_timer:
            self.api_timer.cancel()
            self._schedule_next_api_call()

    def _validate_token(self, token):
        """Lightweight token check without consuming data endpoints.
        Returns True if a token string is present. Actual validity is enforced
        by handling 401 responses in request flows.
        """
        try:
            return bool(token)
        except Exception as e:
            self.logger.error(f"Error validating token presence: {e}")
            return False

    def get_auth_token(self):
        """Get authentication token from API"""
        try:
            # First check if we have a valid token
            stored_token = self.db_manager.get_from_db("TOKEN")
            if stored_token:
                self.logger.info("Found token in database - trying to use it")
                self.token = stored_token
                
            if self.token and self._validate_token(self.token):
                self.logger.info("Using existing valid token")
                self.is_authenticated = True
                return True

            # Get encrypted values from database or encrypt new ones
            encrypted_userid = self.db_manager.get_from_db("USER_ID")
            if not encrypted_userid:
                encrypted_userid = self.encrypt_value(self.USER_ID, "USER_ID")
                if not encrypted_userid:
                    self.logger.error("Failed to encrypt USER_ID")
                    return False
                
            encrypted_password = self.db_manager.get_from_db("PASSWORD")
            if not encrypted_password:
                encrypted_password = self.encrypt_value(self.PASSWORD, "PASSWORD")
                if not encrypted_password:
                    self.logger.error("Failed to encrypt PASSWORD")
                    return False
                
            encrypted_apikey = self.db_manager.get_from_db("API_KEY")
            if not encrypted_apikey:
                encrypted_apikey = self.encrypt_value(self.API_KEY, "API_KEY")
                if not encrypted_apikey:
                    self.logger.error("Failed to encrypt API_KEY")
                    return False
            
            # Prepare headers and payload for token generation
            headers = {"ApiKey": encrypted_apikey}
            url = f"{self.BASE_URL}/GenerateToken"
            payload = {
                "UserId": encrypted_userid,
                "Password": encrypted_password
            }
            
            self.logger.info(f"Token generation URL: {url}")
            self.logger.info(f"Token generation payload: {json.dumps(payload, indent=2)}")
            
            try:
                response = requests.post(url, json=payload,  headers=headers, timeout=10)
                self.logger.info(f"Token generation response status: {response.status_code}")
                self.logger.info(f"Token generation response headers: {dict(response.headers)}")
                self.logger.info(f"Token generation response text: {response.text}")
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        self.logger.info(f"Token generation response data: {json.dumps(data, indent=2)}")
                        
                        if data.get("Status") == "1":
                            new_token = data.get("Token")
                            if new_token:
                                self.token = new_token
                                if self.token:
                                    # Store token in database
                                    if self.db_manager:
                                        self.db_manager.store_in_db(key_name ="TOKEN",encrypted_value="0", token=self.token)
                                    self.is_authenticated = True
                                    self.logger.info("Successfully generated and stored new token")
                                    return True
                                else:
                                    self.logger.error("Token not found in response")
                                return False
                            else:
                                self.logger.error("Token received but is empty")
                                return False
                        else:
                            self.logger.error(f"Token generation failed: {data.get('Message', 'Unknown error')}")
                            return False
                    except json.JSONDecodeError as e:
                        self.logger.error(f"Error parsing token response: {e}")
                        self.logger.error(f"Raw response: {response.text}")
                        return False
                else:
                    self.logger.error(f"Token generation failed with status {response.status_code}")
                    self.logger.error(f"Response body: {response.text}")
                    return False
            except requests.RequestException as e:
                self.logger.error(f"Error making token request: {e}")
                # Retry once after a short delay
                import time
                time.sleep(2)
                try:
                    self.logger.info("Retrying token generation...")
                    response = requests.post(url, json=payload, headers=headers, timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        if data.get("Status") == "1":
                            new_token = data.get("Token")
                            if new_token:
                                self.token = new_token
                                if self.db_manager:
                                    self.db_manager.store_in_db(key_name="TOKEN", encrypted_value="0", token=self.token)
                                self.is_authenticated = True
                                self.logger.info("Successfully generated and stored new token (retry)")
                                return True
                    self.logger.error("Retry also failed")
                except Exception as retry_error:
                    self.logger.error(f"Retry error: {retry_error}")
                return False
        except Exception as e:
            self.logger.error(f"Unexpected error in get_auth_token: {e}")
            self.logger.error(f"Detailed error: {traceback.format_exc()}")
            return False

    def encrypt_value(self, value, key_name):
        """Encrypt a value using the GetEncrypt endpoint"""
        try:
            # Check if already encrypted in database
            encrypted_value = self.db_manager.get_from_db(key_name)
            if encrypted_value:
                self.logger.info(f"Using cached encrypted value for {key_name}")
                return encrypted_value
            
            # Prepare payload
            payload = {"TextToEncrypt": value}
            
            # Log the payload for debugging
            self.logger.info(f"Encryption payload for {key_name}: {json.dumps(payload)}")
            
            # Make API call
            url = f"{self.BASE_URL}/GetEncrypt"
            response = requests.post(url, json=payload, timeout=10)
            
            # Log the response for debugging
            self.logger.info(f"Encryption response for {key_name}: {response.text}")
            
            if response.status_code == 200:
                data = response.json()
                if data.get("Status") == "1":
                    encrypted_value = data.get("Message")
                    if encrypted_value:
                        # Store in database if available
                        if self.db_manager:
                            self.db_manager.store_in_db(key_name, encrypted_value=encrypted_value)
                        return encrypted_value
                    else:
                        self.logger.error("Encrypted value not found in response")
                        return None
                else:
                    self.logger.error(f"Encryption failed: {data.get('Message', 'Unknown error')}")
                    return None
            else:
                self.logger.error(f"Encryption request failed with status code: {response.status_code}")
                return None
            
        except Exception as e:
            self.logger.error(f"Error encrypting value: {str(e)}")
            self.logger.error(f"Detailed error: {traceback.format_exc()}")
            return None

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
                    # Store the data exactly as received from API
                    json.dump(data, temp_file, indent=2)
                
                # Rename to final filename
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                final_filename = f"{self.BUFFER_DIR}/{self.BUFFER_FILE_PREFIX}{timestamp}.json"
                os.rename(temp_path, final_filename)
                self.logger.info(f"Data successfully buffered to: {final_filename}")
                return True, f"Data successfully buffered to: {os.path.basename(final_filename)}"
            except Exception as e:
                self.logger.error(f"Primary buffer attempt failed: {str(e)}")
                if temp_path and os.path.exists(temp_path):
                    try:
                        os.remove(temp_path)
                    except:
                        pass
        
        # Try backup buffer if primary fails
        if self.ensure_directory(self.BACKUP_BUFFER_DIR):
            try:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                backup_filename = f"{self.BACKUP_BUFFER_DIR}/{self.BUFFER_FILE_PREFIX}{timestamp}.json"
                # Write to file in text mode
                with open(backup_filename, 'w') as f:
                    # Store the data exactly as received from API
                    json.dump(data, f, indent=2)
                self.logger.info(f"Data saved to backup buffer: {backup_filename}")
                return True, f"Data saved to backup buffer: {os.path.basename(backup_filename)}"
            except Exception as e2:
                self.logger.error(f"Backup buffer also failed: {e2}")
        
        # Final fallback - log the data
        self.logger.critical("CRITICAL: Unable to buffer data. Printing data to log as last resort.")
        self.logger.critical(json.dumps(data, indent=2))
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
                        # Handle missing metadata
                        metadata = data.get('metadata', {})
                        buffer_files.append({
                            'file_path': str(file_path),
                            'file_name': file_path.name,
                            'psn': metadata.get('psn', 'Unknown'),
                            'timestamp': metadata.get('timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
                            'retry_count': metadata.get('retry_count', 0),
                            'buffer_type': 'primary'
                        })
                except Exception as e:
                    self.logger.error(f"Error reading buffer file {file_path}: {e}")
                    # Try to move corrupted file to backup
                    try:
                        backup_path = Path(self.BACKUP_BUFFER_DIR) / file_path.name
                        file_path.rename(backup_path)
                        self.logger.info(f"Moved corrupted file to backup: {backup_path}")
                    except Exception as backup_error:
                        self.logger.error(f"Failed to move corrupted file: {backup_error}")
        
        # Check backup buffer
        if Path(self.BACKUP_BUFFER_DIR).exists():
            for file_path in Path(self.BACKUP_BUFFER_DIR).glob(f"{self.BUFFER_FILE_PREFIX}*.json"):
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                        # Handle missing metadata
                        metadata = data.get('metadata', {})
                        buffer_files.append({
                            'file_path': str(file_path),
                            'file_name': file_path.name,
                            'psn': metadata.get('psn', 'Unknown'),
                            'timestamp': metadata.get('timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
                            'retry_count': metadata.get('retry_count', 0),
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
                    if not isinstance(buffer_data, dict):  # Ensure it's a dictionary
                        return False, f"Invalid JSON format: should be a dictionary"
            else:
                return False, f"Unsupported file type: {file_path.suffix}"
            
            # Check if required keys exist in parsed JSON
            data = buffer_data.get('Data', [])
            if not data:
                return False, "No data found in JSON"

            # Process and insert data into database
            try:
                conn = self.db_manager.get_connection()
                cursor = conn.cursor()
                processed_count = 0
                ng_count = 0
                duplicate_count = 0

                for item in data:
                    # Check if record exists
                    # Check OK_NG value to determine which table to insert into
                    ok_ng = item.get('OK_NG', '').strip()
                    
                    if not ok_ng:
                        # Skip records without OK_NG value
                        self.logger.warning(f"Skipping record {item.get('ID')} due to missing OK_NG value")
                        continue
                    
                    if ok_ng == 'OK':
                        # cursor.execute("SELECT PSN FROM terminal_data WHERE PSN = ?", (item.get('PSN'),))
                        # existing = cursor.fetchone()

                        cursor.execute("SELECT PSN, ADD_PSN FROM terminal_data WHERE PSN = ? AND ADD_PSN = ?", 
                        (item.get('PSN'), item.get('ADD_PSN')))
                        existing = cursor.fetchone()

                        if not existing:
                            # Insert into terminal_data table
                            cursor.execute("""
                                INSERT INTO terminal_data (
                                    ID, TERM_ID, PSN, ADD_PSN, VIN_NO, MODEL, 
                                    MODEL_DESC, COLOR_CODE, MSGN_CMNTS1, VAL1, 
                                    MSGN_CMNTS2, VAL2, MSGN_CMNTS3, VAL3, 
                                    MSGN_CMNTS4, VAL4, OK_NG, created_at, updated_at
                                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, GETDATE(), GETDATE())
                            """, 
                            (
                                item.get('ID'),
                                item.get('TERM_ID'),
                                item.get('PSN'),
                                item.get('ADD_PSN'),
                                item.get('VIN_NO'),
                                item.get('MODEL'),
                                item.get('MODEL_DESC'),
                                item.get('COLOR_CODE'),
                                item.get('MSGN_CMNTS1'),
                                item.get('VAL1'),
                                item.get('MSGN_CMNTS2'),
                                item.get('VAL2'),
                                item.get('MSGN_CMNTS3'),
                                item.get('VAL3'),
                                item.get('MSGN_CMNTS4'),
                                item.get('VAL4'),
                                ok_ng
                            ))
                            
                            self.logger.info(f"Successfully processed record {item.get('ID')} with OK status")
                            processed_count += 1
                        else:
                            self.logger.info(f"Record {item.get('ID')} already exists in terminal_data")
                            duplicate_count += 1
                            continue
                            
                    else:
                        # Insert into rejected_data table without checking for duplicates
                        error_reason = ok_ng if ok_ng.startswith('NG:') else f"Invalid OK_NG value: {ok_ng}"
                        cursor.execute("""
                            INSERT INTO rejected_data (
                                ID, TERM_ID, PSN, ADD_PSN, VIN_NO, MODEL, 
                                MODEL_DESC, COLOR_CODE, MSGN_CMNTS1, VAL1, 
                                MSGN_CMNTS2, VAL2, MSGN_CMNTS3, VAL3, 
                                MSGN_CMNTS4, VAL4, OK_NG, error_reason, created_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, GETDATE())
                        """,
                        (
                            item.get('ID'),
                            item.get('TERM_ID'),
                            item.get('PSN'),
                            item.get('ADD_PSN'),
                            item.get('VIN_NO'),
                            item.get('MODEL'),
                            item.get('MODEL_DESC'),
                            item.get('COLOR_CODE'),
                            item.get('MSGN_CMNTS1'),
                            item.get('VAL1'),
                            item.get('MSGN_CMNTS2'),
                            item.get('VAL2'),
                            item.get('MSGN_CMNTS3'),
                            item.get('VAL3'),
                            item.get('MSGN_CMNTS4'),
                            item.get('VAL4'),
                            ok_ng,
                            error_reason
                        ))
                        
                        self.logger.info(f"Record {item.get('ID')} moved to rejected_data with reason: {error_reason}")
                        ng_count += 1
                
                cursor.close()
                conn.close()

                # Consider processing successful if we processed any records (OK or NG)
                if processed_count > 0 or ng_count > 0:
                    self.logger.info(f"Successfully processed {processed_count} records successfully, {ng_count} NG records processed, {duplicate_count} duplicates")
                    try:
                        # Delete the file after successful processing
                        file_path.unlink()
                        self.logger.info(f"Successfully deleted buffer file: {file_path}")
                    except Exception as delete_error:
                        self.logger.error(f"Failed to delete buffer file {file_path}: {delete_error}")
                        return False, f"Failed to delete buffer file: {str(delete_error)}"
                    return True, f"Processed {processed_count} records successfully, {ng_count} NG records processed, {duplicate_count} duplicates"
                else:
                    self.logger.warning(f"All records in 2 {file_path.name} are duplicates")
                    return False, f"All records in 1 {file_path.name} are duplicates"

            except Exception as e:
                self.logger.error(f"Database error while processing file {file_path}: {e}")
                return False, f"Database error: {str(e)}"
            
        except Exception as e:
            self.logger.error(f"Error processing buffer file {file_path}: {e}")
            return False, f"Error processing file: {str(e)}"

    def set_api_paused(self, paused: bool) -> None:
        """Set the API paused state"""
        self.api_paused = paused
        self.logger.info(f"API paused state set to: {paused}")

    def get_status(self) -> str:
        """Get the current status of the API"""
        try:
            # Check if we have a valid token
            if not self.token:
                return "Not Authenticated"
            
            # Check if API is paused
            if self.api_paused:
                return "Paused"
            
            # Check buffer status
            buffer_stats = self.get_buffer_stats()
            if buffer_stats['total_files'] >= self.MAX_BUFFER_SIZE:
                return "Buffer Full"
            
            # If all checks pass, API is active
            return "Active"
            
        except Exception as e:
            self.logger.error(f"Error getting API status: {e}")
            return "Error"

    def get_last_response(self) -> Optional[Dict]:
        """Get the last API response"""
        return self.last_response

    def get_response_history(self) -> List[Dict]:
        """Get the history of API responses"""
        return self.response_history

    def fetch_terminal_data(self):
        """Fetch terminal data from the API"""
        try:
            # Get auth token if not authenticated
            if not self.is_authenticated:
                if not self.get_auth_token():
                    self.logger.error("Failed to get authentication token")
                    return None
                
            # Get encrypted API key from database
            encrypted_apikey = self.db_manager.get_from_db("API_KEY")
            if not encrypted_apikey:
                self.logger.error("Failed to get encrypted API key")
                return None
            
            # Prepare headers and payload
            headers = {
                "authToken": self.token,
                "ApiKey": encrypted_apikey
            }
            payload = {
                "VendorCode": self.VENDOR_CODE,
                "TermId": self.TERM_IDS
            }
            
            # Make API call
            url = f"{self.BASE_URL}GetSequenceData"
            start_time = datetime.now()
            with self._call_lock:
                response = requests.post(url, json=payload, headers=headers, timeout=10)
            duration = (datetime.now() - start_time).total_seconds() * 1000  # Convert to milliseconds
            
            # Log API response
            try:
                json_response = response.json()
                self.logger.info(f"API Response: {json.dumps(json_response, indent=2)}")
                
                # Store response in history
                response_data = {
                    "endpoint": "GetSequenceData",
                    "status": "Success" if response.status_code == 200 else "Error",
                    "status_code": response.status_code,
                    "duration": int(duration),
                    "response": json_response
                }
                self.response_history.append(response_data)
            except json.JSONDecodeError:
                self.logger.error("Invalid JSON response")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    if data.get("Status") == "1":
                        terminal_data = data.get("Data", [])
                        self.logger.info(f"Successfully fetched {len(terminal_data)} records")
                        
                        # Try to insert data into SQL
                        try:
                            self.store_new_data_in_db(terminal_data)
                            self.logger.info("Data successfully inserted into SQL")
                        except Exception as sql_error:
                            self.logger.error(f"SQL insertion failed: {str(sql_error)}")
                            # Store failed data in buffer
                            buffer_data = {
                                "Status": "1",
                                "Message": "Data Fetched Successfully",
                                "Data": terminal_data
                            }
                            # Ensure JSON is properly formatted before storing
                            buffer_json = json.dumps(buffer_data, indent=2)
                            try:
                                success, message = self.buffer_data(json.loads(buffer_json))
                                if success:
                                    self.logger.info(f"Failed data stored in buffer: {message}")
                                    self.stop_api_calling()  # Pause API calls when buffer has data
                                else:
                                    self.logger.error(f"Failed to store data in buffer: {message}")
                            except Exception as buffer_error:
                                self.logger.error(f"Buffer storage failed: {str(buffer_error)}")
                            
                        return terminal_data
                    else:
                        error_msg = data.get('Message', 'Unknown error')
                        self.logger.error(f"API data fetch failed: {error_msg}")
                        # Check if authentication failed
                        if "authentication" in error_msg.lower() or "unauthorized" in error_msg.lower():
                            self.logger.info("Authentication failed - regenerating token")
                            self.token = None
                            if self.db_manager:
                                self.db_manager.delete_data("TOKEN")
                            self.is_authenticated = False
                except json.JSONDecodeError:
                    self.logger.error("Invalid JSON response")
                    return None
            else:
                self.logger.error(f"API call failed with status code: {response.status_code}")
                # Delete token if unauthorized
                if response.status_code == 401:
                    self.logger.info("Unauthorized - deleting old token")
                    self.token = None
                    if self.db_manager:
                        self.db_manager.delete_data("TOKEN")
                    self.is_authenticated = False
                return None
                
        except Exception as e:
            self.logger.error(f"Error fetching terminal data: {str(e)}")
            return None

    def store_new_data_in_db(self, data):
        """Store new data in the database"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            for record in data:
                try:
                    # Check OK_NG status
                    ok_ng = record.get('OK_NG', '')
                    
                    if not ok_ng:
                        # Skip records without OK_NG value
                        self.logger.warning(f"Skipping record {record.get('ID')} due to missing OK_NG value")
                        continue
                    
                    if ok_ng.startswith('NG:'):
                        # Store in rejected_data table with proper NULL handling
                        cursor.execute("""
                            INSERT INTO rejected_data (
                                TERM_ID, PSN, ADD_PSN, VIN_NO, MODEL, MODEL_DESC, 
                                COLOR_CODE, MSGN_CMNTS1, VAL1, MSGN_CMNTS2, VAL2, 
                                MSGN_CMNTS3, VAL3, MSGN_CMNTS4, VAL4, OK_NG, error_reason,
                                created_at, updated_at
                            ) VALUES (
                                NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), 
                                NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), 
                                NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), 
                                NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), 
                                NULLIF(?, ''), GETDATE(), GETDATE()
                            )
                        """, 
                        (
                            str(record.get('TERM_ID', '')), 
                            str(record.get('PSN', '')), 
                            str(record.get('ADD_PSN', '')),
                            str(record.get('VIN_NO', '')), 
                            str(record.get('MODEL', '')), 
                            str(record.get('MODEL_DESC', '')),
                            str(record.get('COLOR_CODE', '')), 
                            str(record.get('MSGN_CMNTS1', '')), 
                            str(record.get('VAL1', '')),
                            str(record.get('MSGN_CMNTS2', '')), 
                            str(record.get('VAL2', '')), 
                            str(record.get('MSGN_CMNTS3', '')),
                            str(record.get('VAL3', '')),
                            str(record.get('MSGN_CMNTS4', '')), 
                            str(record.get('VAL4', '')),
                            ok_ng, 
                            ok_ng  # Store OK_NG as both status and error_reason
                        ))
                        self.logger.info(f"Rejected data stored in rejected_data table: {ok_ng}")
                        
                    elif ok_ng == 'OK':
                        # Store in terminal_data table with proper NULL handling
                        cursor.execute("""
                            INSERT INTO terminal_data (
                                TERM_ID, PSN, ADD_PSN, VIN_NO, MODEL, MODEL_DESC, 
                                COLOR_CODE, MSGN_CMNTS1, VAL1, MSGN_CMNTS2, VAL2, 
                                MSGN_CMNTS3, VAL3, MSGN_CMNTS4, VAL4, OK_NG,
                                created_at, updated_at
                            ) VALUES (
                                NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), 
                                NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), 
                                NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), 
                                NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), NULLIF(?, ''), 
                                GETDATE(), GETDATE()
                            )
                        """, 
                        (
                            str(record.get('TERM_ID', '')), 
                            str(record.get('PSN', '')), 
                            str(record.get('ADD_PSN', '')),
                            str(record.get('VIN_NO', '')), 
                            str(record.get('MODEL', '')), 
                            str(record.get('MODEL_DESC', '')),
                            str(record.get('COLOR_CODE', '')), 
                            str(record.get('MSGN_CMNTS1', '')), 
                            str(record.get('VAL1', '')),
                            str(record.get('MSGN_CMNTS2', '')), 
                            str(record.get('VAL2', '')), 
                            str(record.get('MSGN_CMNTS3', '')),
                            str(record.get('VAL3', '')),
                            str(record.get('MSGN_CMNTS4', '')), 
                            str(record.get('VAL4', '')),
                            ok_ng
                        ))
                        self.logger.info("Data stored in terminal_data table")
                        
                    else:
                        self.logger.warning(f"Unknown OK_NG status: {ok_ng}")
                        
                except Exception as e:
                    self.logger.error(f"Error storing record: {str(e)}")
                    # Store failed data in buffer
                    buffer_data = {
                        "Status": "1",
                        "Message": "Data Fetched Successfully",
                        "Data": [record]
                    }
                    # Ensure JSON is properly formatted before storing
                    buffer_json = json.dumps(buffer_data, indent=2)
                    self.buffer_data(json.loads(buffer_json))
                    self.logger.info("Failed data stored in buffer")
                    # Don't commit if there's an error
                    conn.rollback()
                    return False
             
            conn.commit()
            cursor.close()
            conn.close()
            
            # Check if we need to run the stored procedure
            self.check_and_run_sp()
            
            return True
             
        except Exception as e:
            self.logger.error(f"Error storing data in database: {str(e)}")
            return False
            
    def check_and_run_sp(self):
        """Check if we need to run the stored procedure"""
        try:
            if not self.auto_sp_call:
                return
                
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # Check terminal_data count
            cursor.execute("SELECT COUNT(*) FROM terminal_data")
            count = cursor.fetchone()[0]
            
            if count >= self.sp_threshold:
                self.logger.info(f"Running {self.sp_name} (count: {count}, threshold: {self.sp_threshold})")
                cursor.execute(f"EXEC {self.sp_name}")
                conn.commit()
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            self.logger.error(f"Error checking/running stored procedure: {str(e)}")

    def get_uptime(self):
        """Get the uptime in a formatted string"""
        uptime = datetime.now() - self.start_time
        return str(uptime).split('.')[0]

    def get_last_check_time(self):
        """Get the last check time in a formatted string"""
        if self.last_check_time:
            return self.last_check_time.strftime('%H:%M:%S')
        return "Never"

    def get_buffer_stats(self):
        """Get buffer statistics"""
        try:
            if not os.path.exists(self.BUFFER_DIR):
                return {
                    "total_files": 0,
                    "api_paused": False,
                    "buffer_usage_percent": 0
                }
                
            files = [f for f in os.listdir(self.BUFFER_DIR) if f.startswith(self.BUFFER_FILE_PREFIX)]
            total_files = len(files)
            buffer_usage_percent = (total_files / self.MAX_BUFFER_SIZE) * 100 if self.MAX_BUFFER_SIZE > 0 else 0
            
            return {
                "total_files": total_files,
                "api_paused": self.api_paused,
                "buffer_usage_percent": buffer_usage_percent
            }
        except Exception as e:
            self.logger.error(f"Error getting buffer stats: {str(e)}")
            return {
                "total_files": 0,
                "api_paused": False,
                "buffer_usage_percent": 0
            }

    def __del__(self):
        """Cleanup when object is destroyed"""
        self.stop_api_calling()

    def set_buffer_check_interval(self, interval: int):
        """Set the buffer check interval in seconds"""
        self.BUFFER_CHECK_INTERVAL = interval
        self.logger.info(f"Buffer check interval set to {interval} seconds")

    def set_auto_process_enabled(self, enabled: bool):
        """Enable or disable automatic buffer processing"""
        self.auto_process_enabled = enabled
        if enabled:
            self._start_auto_processing()
        else:
            self._stop_auto_processing()
        self.logger.info(f"Automatic buffer processing {'enabled' if enabled else 'disabled'}")

    def _start_auto_processing(self):
        """Start automatic buffer processing timer"""
        if not self.auto_process_timer:
            self.auto_process_timer = threading.Timer(self.BUFFER_CHECK_INTERVAL, self._check_and_process_buffers)
            self.auto_process_timer.start()

    def _stop_auto_processing(self):
        """Stop automatic buffer processing timer"""
        if self.auto_process_timer:
            self.auto_process_timer.cancel()
            self.auto_process_timer = None

    def _check_and_process_buffers(self):
        """Check for buffer files and process them automatically"""
        try:
            # Get buffer files
            buffer_files = self.get_buffer_files()
            if buffer_files:
                self.logger.info(f"Found {len(buffer_files)} buffer files - waiting {self.buffer_process_delay} seconds before processing")
                
                # Start timer for processing after delay
                self._start_buffer_process_timer()
            else:
                self._stop_buffer_process_timer()
                
            # Schedule next check
            if self.auto_process_enabled:
                self.auto_process_timer = threading.Timer(self.BUFFER_CHECK_INTERVAL, self._check_and_process_buffers)
                self.auto_process_timer.start()
                
        except Exception as e:
            self.logger.error(f"Error in automatic buffer processing: {str(e)}")
            # Schedule next check even if there was an error
            if self.auto_process_enabled:
                self.auto_process_timer = threading.Timer(self.BUFFER_CHECK_INTERVAL, self._check_and_process_buffers)
                self.auto_process_timer.start()

    def set_buffer_process_delay(self, delay: int):
        """Set the delay before processing buffer files in seconds"""
        self.buffer_process_delay = delay
        self.logger.info(f"Buffer processing delay set to {delay} seconds")
        
        # If there's an active timer, cancel it and start a new one with updated delay
        if self.buffer_process_timer:
            self.buffer_process_timer.cancel()
            self.buffer_process_timer = None
            
            # Check if there are buffer files to process
            if self.get_buffer_files():
                self._start_buffer_process_timer()
    
    def _start_buffer_process_timer(self):
        """Start timer for processing buffer files after delay"""
        self.buffer_process_timer = threading.Timer(self.buffer_process_delay, self._process_pending_buffers)
        self.buffer_process_timer.start()
        self.logger.info(f"Buffer processing timer started with {self.buffer_process_delay} second delay")
    
    def _stop_buffer_process_timer(self):
        """Stop the buffer processing timer"""
        if self.buffer_process_timer:
            self.buffer_process_timer.cancel()
            self.buffer_process_timer = None
    

   # def _process_pending_buffers(self):
    #     """Process buffer files that have been waiting for the delay period"""
    #     try:
    #         # Get buffer files again to ensure we process current state
    #         buffer_files = self.get_buffer_files()
    #         if buffer_files:
    #             self.logger.info(f"Processing {len(buffer_files)} buffer files after delay")
                
    #             # Process each file
    #             for file in buffer_files:
    #                 success, message = self.process_buffer_file(file['file_path'])
    #                 if not success:
    #                     self.logger.error(f"Failed to process buffer file {file['file_path']}: {message}")
                
    #             # If there are still files, start a new timer
    #             if self.get_buffer_files():
    #                 self._start_buffer_process_timer()
    #         else:
    #             self._stop_buffer_process_timer()
                
        # except Exception as e:
        #     self.logger.error(f"Error processing buffer files: {str(e)}")
        #     # If there are still files, start a new timer
        #     if self.get_buffer_files():
        #         self._start_buffer_process_timer()



    def _process_pending_buffers(self):
        """Process buffer files that have been waiting for the delay period"""
        try:
            # Get buffer files again to ensure we process current state
            buffer_files = self.get_buffer_files()
            if not buffer_files:
                self._stop_buffer_process_timer()
                return    

            self.logger.info(f"Processing {len(buffer_files)} buffer files after delay")
            
            # Process each file
            for file in buffer_files:
                file_path = Path(file['file_path'])
                try:
                    success, message = self.process_buffer_file(file_path)
                    if not success:
                        # If process_buffer_file failed to delete the file, delete it now
                        if file_path.exists():
                            try:
                                file_path.unlink()
                                self.logger.info(f"Force deleted buffer file after processing failure: {file_path}")
                            except Exception as delete_error:
                                self.logger.error(f"Failed to force delete buffer file {file_path}: {delete_error}")
                        self.logger.error(f"Failed to process buffer file {file_path}: {message}")
                except Exception as e:
                    self.logger.error(f"Unexpected error processing {file_path}: {str(e)}")
                    # Ensure the file is deleted to prevent infinite retries
                    if file_path.exists():
                        try:
                            file_path.unlink()
                            self.logger.info(f"Deleted buffer file after unexpected error: {file_path}")
                        except Exception as delete_error:
                            self.logger.error(f"Failed to delete buffer file after error: {delete_error}")
            
            # Check if there are more files to process
            remaining_files = self.get_buffer_files()
            if remaining_files:
                self.logger.info(f"Found {len(remaining_files)} remaining buffer files - scheduling next batch")
                self._start_buffer_process_timer()
            else:
                self._stop_buffer_process_timer()
                
        except Exception as e:
            self.logger.error(f"Critical error in buffer processing: {str(e)}")
            # If there was an error, still try to clean up
            if self.get_buffer_files():
                self._start_buffer_process_timer()
            else:
                self._stop_buffer_process_timer()        

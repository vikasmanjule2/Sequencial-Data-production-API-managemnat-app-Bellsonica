import requests
import pyodbc
import time
from datetime import datetime, timedelta
import json
import os
import pickle
from pathlib import Path
import tempfile
import traceback
from typing import Dict, List, Optional
import threading
import queue

# API Configuration
BASE_URL = "https://swift.maruti.co.in/VSMAPI/api/Services/"
API_KEY = "9B3150E8-C35C-4BCE-BD0C-4D478E274827"
USER_ID = "VSMA362"
PASSWORD = "A362#VSM123"
VENDOR_CODE = "B507"
TERM_IDS = "VRW001"

# Database Configuration
DB_CONFIG = {
    "server": "VIKPC",
    "database": "Bellsonica",
    "username": "sa",
    "password": "sql_123",
    "driver": "{ODBC Driver 17 for SQL Server}"
}

# Data Protection Configuration
BUFFER_DIR = "api_data_buffer"
BACKUP_BUFFER_DIR = "api_data_backup_buffer"
BUFFER_FILE_PREFIX = "buffered_data_"
BUFFER_RETRY_INTERVAL = 300  # 5 minutes
MAX_BUFFER_RETRIES = 5
BUFFER_RETRY_DELAY = 2  # seconds
MAX_DB_RETRIES = 3
DB_RETRY_DELAY = 1  # second
REJECTED_TABLE_MAX_ROWS = 200  # Maximum rows to keep in rejected table
MAX_BUFFER_SIZE = 100  # Hard limit for pausing API
BUFFER_CHECK_INTERVAL = 10  # Seconds between checks 
API_PAUSED = False  # Initialize at module level
MIN_BUFFER_CLEARANCE = 0  # Must reach 0 before resuming

# Global variable for storing token
TOKEN = None
status_callback = None
logs_queue = queue.Queue()

def register_status_callback(callback_func):
    """Register a callback function to receive status updates"""
    global status_callback
    status_callback = callback_func

def log_message(message, level="INFO"):
    """Log a message with timestamp and add to the logs queue"""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_entry = f"{timestamp} - {level}: {message}"
    print(log_entry)
    logs_queue.put({"timestamp": timestamp, "level": level, "message": message})
    
    if status_callback:
        status_callback({"type": "log", "data": {"timestamp": timestamp, "level": level, "message": message}})

def print_debug_line():
    """Prints a horizontal line for better debug visibility"""
    log_message("=" * 80, "DEBUG")

def ensure_directory(directory):
    """Ensure a directory exists with proper permissions"""
    try:
        Path(directory).mkdir(parents=True, exist_ok=True, mode=0o755)
        return True
    except Exception as e:
        log_message(f"Error creating directory {directory}: {e}", "ERROR")
        return False

def buffer_data_with_retry(data, retries=MAX_BUFFER_RETRIES):
    """Attempt to buffer data with multiple fallback options"""
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    # Add buffer state check
    buffer_count = len(list(Path(BUFFER_DIR).glob(f"{BUFFER_FILE_PREFIX}*"))) if Path(BUFFER_DIR).exists() else 0
    
    if API_PAUSED and buffer_count >= MAX_BUFFER_SIZE:
        log_message(f"CRITICAL: Buffer full ({MAX_BUFFER_SIZE}). Data may be lost!", "CRITICAL")
        if status_callback:
            status_callback({"type": "buffer_alert", "data": {
                "status": "full", 
                "count": buffer_count, 
                "max": MAX_BUFFER_SIZE
            }})
    
    # Try primary buffer first
    if ensure_directory(BUFFER_DIR):
        try:
            temp_path = None
            # Write to temp file first to ensure complete write
            with tempfile.NamedTemporaryFile(
                mode='w',
                dir=BUFFER_DIR,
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
            final_filename = f"{BUFFER_DIR}/{BUFFER_FILE_PREFIX}{timestamp}.json"
            os.rename(temp_path, final_filename)
            
            log_message(f"Data successfully buffered to: {final_filename}")
            
            # Update buffer status via callback
            if status_callback:
                buffer_count = len(list(Path(BUFFER_DIR).glob(f"{BUFFER_FILE_PREFIX}*")))
                status_callback({"type": "buffer_update", "data": {
                    "count": buffer_count, 
                    "max": MAX_BUFFER_SIZE,
                    "newest_file": os.path.basename(final_filename)
                }})
                
            return True
        except Exception as e:
            log_message(f"Primary buffer attempt failed: {e}", "ERROR")
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except:
                    pass
    
    # Try backup buffer if primary fails
    if retries > 0 and ensure_directory(BACKUP_BUFFER_DIR):
        try:
            # Use pickle as alternative serialization in backup
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            backup_filename = f"{BACKUP_BUFFER_DIR}/{BUFFER_FILE_PREFIX}{timestamp}.pkl"
            with open(backup_filename, 'wb') as f:
                pickle.dump({
                    'data': data,
                    'metadata': {
                        'psn': data[0]['PSN'],
                        'timestamp': current_time,
                        'retry_count': 0
                    }
                }, f)
            log_message(f"Data saved to backup buffer: {backup_filename}")
            return True
        except Exception as e:
            log_message(f"Backup buffer attempt failed: {e}", "ERROR")
            if retries > 0:
                time.sleep(BUFFER_RETRY_DELAY)
                return buffer_data_with_retry(data, retries-1)
    
    # Final fallback - log critical error
    log_message(f"CRITICAL: Unable to buffer data for PSN: {data[0]['PSN']}", "CRITICAL")
    return False

def check_and_update_tables():
    """Check if tables exist and have the correct columns, update if needed."""
    try:
        conn = pyodbc.connect(
            f"DRIVER={DB_CONFIG['driver']};"
            f"SERVER={DB_CONFIG['server']};"
            f"DATABASE={DB_CONFIG['database']};"
            f"UID={DB_CONFIG['username']};"
            f"PWD={DB_CONFIG['password']}"
        )
        cursor = conn.cursor()

        # Check and update encryption_data table
        cursor.execute("""
            IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'encryption_data')
            BEGIN
                -- Check if columns exist
                IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
                              WHERE TABLE_NAME = 'encryption_data' AND COLUMN_NAME = 'created_at')
                BEGIN
                    ALTER TABLE encryption_data ADD created_at DATETIME DEFAULT GETDATE()
                END
                
                IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
                              WHERE TABLE_NAME = 'encryption_data' AND COLUMN_NAME = 'updated_at')
                BEGIN
                    ALTER TABLE encryption_data ADD updated_at DATETIME DEFAULT GETDATE()
                END
            END
            ELSE
            BEGIN
                CREATE TABLE encryption_data (
                    id INT IDENTITY PRIMARY KEY,
                    key_name VARCHAR(50) NOT NULL,
                    encrypted_value VARCHAR(512),
                    token VARCHAR(1024),
                    created_at DATETIME DEFAULT GETDATE(),
                    updated_at DATETIME DEFAULT GETDATE()
                )
            END
        """)

        # Check and update terminal_data table
        cursor.execute("""
            IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'terminal_data')
            BEGIN
                -- Check if columns exist
                IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
                              WHERE TABLE_NAME = 'terminal_data' AND COLUMN_NAME = 'created_at')
                BEGIN
                    ALTER TABLE terminal_data ADD created_at DATETIME DEFAULT GETDATE()
                END
                
                IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
                              WHERE TABLE_NAME = 'terminal_data' AND COLUMN_NAME = 'updated_at')
                BEGIN
                    ALTER TABLE terminal_data ADD updated_at DATETIME DEFAULT GETDATE()
                END
            END
            ELSE
            BEGIN
                CREATE TABLE terminal_data (
                    ID INT PRIMARY KEY,
                    TERM_ID VARCHAR(50),
                    PSN VARCHAR(50),
                    ADD_PSN VARCHAR(50),
                    VIN_NO VARCHAR(50),
                    MODEL VARCHAR(50),
                    MODEL_DESC VARCHAR(100),
                    COLOR_CODE VARCHAR(10),
                    MSGN_CMNTS1 VARCHAR(50),
                    VAL1 VARCHAR(50),
                    MSGN_CMNTS2 VARCHAR(50),
                    VAL2 VARCHAR(50),
                    MSGN_CMNTS3 VARCHAR(50),
                    VAL3 VARCHAR(50),
                    MSGN_CMNTS4 VARCHAR(50),
                    VAL4 VARCHAR(50),
                    OK_NG VARCHAR(10),
                    created_at DATETIME DEFAULT GETDATE(),
                    updated_at DATETIME DEFAULT GETDATE()
                )
            END
        """)

        # Check and create rejected_data table if not exists
        cursor.execute("""
            IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'rejected_data')
            BEGIN
                CREATE TABLE rejected_data (
                    ID INT IDENTITY PRIMARY KEY,
                    TERM_ID VARCHAR(50),
                    PSN VARCHAR(50),
                    ADD_PSN VARCHAR(50),
                    VIN_NO VARCHAR(50),
                    MODEL VARCHAR(50),
                    MODEL_DESC VARCHAR(100),
                    COLOR_CODE VARCHAR(10),
                    MSGN_CMNTS1 VARCHAR(50),
                    VAL1 VARCHAR(50),
                    MSGN_CMNTS2 VARCHAR(50),
                    VAL2 VARCHAR(50),
                    MSGN_CMNTS3 VARCHAR(50),
                    VAL3 VARCHAR(50),
                    MSGN_CMNTS4 VARCHAR(50),
                    VAL4 VARCHAR(50),
                    OK_NG VARCHAR(10),
                    error_reason VARCHAR(100),
                    created_at DATETIME DEFAULT GETDATE()
                )
                
                -- Create index for better performance
                CREATE INDEX idx_rejected_data_created_at ON rejected_data(created_at)
            END
        """)

        conn.commit()
        cursor.close()
        conn.close()
        log_message("Tables verified/updated successfully")
        
        # Update status via callback
        if status_callback:
            status_callback({"type": "db_status", "data": {"status": "connected"}})
            
        return True
    except Exception as e:
        log_message(f"Error updating tables: {e}", "ERROR")
        if status_callback:
            status_callback({"type": "db_status", "data": {"status": "error", "message": str(e)}})
        return False

def get_from_db(key_name):
    """Retrieves an encrypted value or token from the database with backward compatibility."""
    try:
        conn = pyodbc.connect(
            f"DRIVER={DB_CONFIG['driver']};"
            f"SERVER={DB_CONFIG['server']};"
            f"DATABASE={DB_CONFIG['database']};"
            f"UID={DB_CONFIG['username']};"
            f"PWD={DB_CONFIG['password']}"
        )
        cursor = conn.cursor()
        
        # First try with the new columns
        try:
            cursor.execute("""
                SELECT encrypted_value, token 
                FROM encryption_data 
                WHERE key_name = ? 
                ORDER BY COALESCE(created_at, timestamp) DESC
            """, (key_name,))
        except pyodbc.Error:
            # If that fails, try with the old column name
            cursor.execute("""
                SELECT encrypted_value, token 
                FROM encryption_data 
                WHERE key_name = ? 
                ORDER BY timestamp DESC
            """, (key_name,))
            
        row = cursor.fetchone()
        cursor.close()
        conn.close()

        if row:
            return row[0] if key_name != "TOKEN" else row[1]
        else:
            return None
    except Exception as e:
        log_message(f"Error retrieving from database: {e}", "ERROR")
        raise

def store_in_db(key_name, encrypted_value=None, token=None):
    """Stores data in the database with backward compatibility."""
    try:
        conn = pyodbc.connect(
            f"DRIVER={DB_CONFIG['driver']};"
            f"SERVER={DB_CONFIG['server']};"
            f"DATABASE={DB_CONFIG['database']};"
            f"UID={DB_CONFIG['username']};"
            f"PWD={DB_CONFIG['password']}"
        )
        cursor = conn.cursor()

        # First try with the new columns
        try:
            if token:
                cursor.execute("""
                    INSERT INTO encryption_data (key_name, encrypted_value, token, created_at, updated_at)
                    VALUES (?, ?, ?, GETDATE(), GETDATE())
                """, (key_name, "", token))
            else:
                cursor.execute("""
                    INSERT INTO encryption_data (key_name, encrypted_value, created_at, updated_at)
                    VALUES (?, ?, GETDATE(), GETDATE())
                """, (key_name, encrypted_value))
        except pyodbc.Error:
            # If that fails, try with the old column name/format
            if token:
                cursor.execute("""
                    INSERT INTO encryption_data (key_name, encrypted_value, token, timestamp)
                    VALUES (?, ?, ?, GETDATE())
                """, (key_name, "", token))
            else:
                cursor.execute("""
                    INSERT INTO encryption_data (key_name, encrypted_value, timestamp)
                    VALUES (?, ?, GETDATE())
                """, (key_name, encrypted_value))

        conn.commit()
        cursor.close()
        conn.close()
        log_message(f"Successfully stored {key_name} in database")
        return True
    except Exception as e:
        log_message(f"Error storing in database: {e}", "ERROR")
        return False

def get_login_token():
    """Gets a login token for API access."""
    global TOKEN
    
    # Try to load from database first
    TOKEN = get_from_db("TOKEN")
    if TOKEN:
        log_message("Retrieved token from database")
        return TOKEN
    
    try:
        url = f"{BASE_URL}LoginByEmployeeCode"
        data = {
            "EmployeeCode": USER_ID,
            "Password": PASSWORD,
            "VendorAPISecurity": API_KEY
        }
        headers = {"Content-Type": "application/json"}
        
        log_message(f"Requesting new login token from {url}")
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 200:
            response_data = response.json()
            TOKEN = response_data.get("Token")
            log_message("Retrieved new token from API")
            # Store the token
            store_in_db("TOKEN", token=TOKEN)
            return TOKEN
        else:
            log_message(f"Failed to get token: HTTP {response.status_code}", "ERROR")
            return None
    except Exception as e:
        log_message(f"Exception during login: {e}", "ERROR")
        return None

def get_terminal_data():
    """Gets terminal data from the API."""
    token = get_login_token()
    if not token:
        log_message("No valid token. Cannot get terminal data.", "ERROR")
        return None
    
    try:
        url = f"{BASE_URL}GetTerminalData"
        data = {
            "VendorCode": VENDOR_CODE,
            "TermID": TERM_IDS
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
            "VendorAPISecurity": API_KEY
        }
        
        log_message(f"Fetching terminal data from {url}")
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 200:
            response_data = response.json()
            # Check for API-level errors in the response
            if response_data.get("ResponseCode") == 100:
                log_message(f"Successfully retrieved terminal data")
                return response_data.get("ResponseObject", [])
            else:
                log_message(f"API error: {response_data.get('ResponseMessage')}", "ERROR")
                return None
        elif response.status_code == 401:
            # Token expired, clear it and try again
            log_message("Token expired. Will refresh on next attempt.", "WARNING")
            TOKEN = None
            store_in_db("TOKEN", token=None)
            return None
        else:
            log_message(f"Failed to get terminal data: HTTP {response.status_code}", "ERROR")
            return None
    except Exception as e:
        log_message(f"Exception getting terminal data: {e}", "ERROR")
        return None

def process_terminal_data(data):
    """Processes terminal data and stores it in the database."""
    try:
        if not data or not isinstance(data, list):
            log_message("No valid data to process", "WARNING")
            return False
        
        for retry in range(MAX_DB_RETRIES):
            try:
                conn = pyodbc.connect(
                    f"DRIVER={DB_CONFIG['driver']};"
                    f"SERVER={DB_CONFIG['server']};"
                    f"DATABASE={DB_CONFIG['database']};"
                    f"UID={DB_CONFIG['username']};"
                    f"PWD={DB_CONFIG['password']}"
                )
                cursor = conn.cursor()
                
                for item in data:
                    try:
                        # Check if record already exists
                        cursor.execute("SELECT COUNT(*) FROM terminal_data WHERE PSN = ?", (item.get("PSN"),))
                        count = cursor.fetchone()[0]
                        
                        if count == 0:
                            # Insert new record
                            cursor.execute("""
                                INSERT INTO terminal_data 
                                (TERM_ID, PSN, ADD_PSN, VIN_NO, MODEL, MODEL_DESC, COLOR_CODE, 
                                MSGN_CMNTS1, VAL1, MSGN_CMNTS2, VAL2, MSGN_CMNTS3, VAL3, MSGN_CMNTS4, VAL4, OK_NG) 
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, (
                                item.get("TERM_ID", ""),
                                item.get("PSN", ""),
                                item.get("ADD_PSN", ""),
                                item.get("VIN_NO", ""),
                                item.get("MODEL", ""),
                                item.get("MODEL_DESC", ""),
                                item.get("COLOR_CODE", ""),
                                item.get("MSGN_CMNTS1", ""),
                                item.get("VAL1", ""),
                                item.get("MSGN_CMNTS2", ""),
                                item.get("VAL2", ""),
                                item.get("MSGN_CMNTS3", ""),
                                item.get("VAL3", ""),
                                item.get("MSGN_CMNTS4", ""),
                                item.get("VAL4", ""),
                                item.get("OK_NG", "")
                            ))
                            log_message(f"Inserted data for PSN: {item.get('PSN')}")
                        else:
                            # Update existing record
                            cursor.execute("""
                                UPDATE terminal_data SET
                                TERM_ID = ?, ADD_PSN = ?, VIN_NO = ?, MODEL = ?, MODEL_DESC = ?, 
                                COLOR_CODE = ?, MSGN_CMNTS1 = ?, VAL1 = ?, MSGN_CMNTS2 = ?, VAL2 = ?, 
                                MSGN_CMNTS3 = ?, VAL3 = ?, MSGN_CMNTS4 = ?, VAL4 = ?, OK_NG = ?,
                                updated_at = GETDATE()
                                WHERE PSN = ?
                            """, (
                                item.get("TERM_ID", ""),
                                item.get("ADD_PSN", ""),
                                item.get("VIN_NO", ""),
                                item.get("MODEL", ""),
                                item.get("MODEL_DESC", ""),
                                item.get("COLOR_CODE", ""),
                                item.get("MSGN_CMNTS1", ""),
                                item.get("VAL1", ""),
                                item.get("MSGN_CMNTS2", ""),
                                item.get("VAL2", ""),
                                item.get("MSGN_CMNTS3", ""),
                                item.get("VAL3", ""),
                                item.get("MSGN_CMNTS4", ""),
                                item.get("VAL4", ""),
                                item.get("OK_NG", ""),
                                item.get("PSN", "")
                            ))
                            log_message(f"Updated data for PSN: {item.get('PSN')}")
                    except Exception as e:
                        log_message(f"Error processing item {item.get('PSN', 'unknown')}: {e}", "ERROR")
                        try:
                            # Add to rejected data
                            cursor.execute("""
                                INSERT INTO rejected_data 
                                (TERM_ID, PSN, ADD_PSN, VIN_NO, MODEL, MODEL_DESC, COLOR_CODE, 
                                MSGN_CMNTS1, VAL1, MSGN_CMNTS2, VAL2, MSGN_CMNTS3, VAL3, MSGN_CMNTS4, VAL4, OK_NG, error_reason) 
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, (
                                item.get("TERM_ID", ""),
                                item.get("PSN", ""),
                                item.get("ADD_PSN", ""),
                                item.get("VIN_NO", ""),
                                item.get("MODEL", ""),
                                item.get("MODEL_DESC", ""),
                                item.get("COLOR_CODE", ""),
                                item.get("MSGN_CMNTS1", ""),
                                item.get("VAL1", ""),
                                item.get("MSGN_CMNTS2", ""),
                                item.get("VAL2", ""),
                                item.get("MSGN_CMNTS3", ""),
                                item.get("VAL3", ""),
                                item.get("MSGN_CMNTS4", ""),
                                item.get("VAL4", ""),
                                item.get("OK_NG", ""),
                                str(e)[:100]  # Truncate error message if needed
                            ))
                            # Prune old rejected data to keep table size manageable
                            cursor.execute(f"""
                                WITH OldRows AS (
                                    SELECT ID, ROW_NUMBER() OVER (ORDER BY created_at DESC) as RowNum
                                    FROM rejected_data
                                )
                                DELETE FROM rejected_data WHERE ID IN (
                                    SELECT ID FROM OldRows WHERE RowNum > {REJECTED_TABLE_MAX_ROWS}
                                )
                            """)
                        except Exception as inner_e:
                            log_message(f"Failed to add to rejected data: {inner_e}", "ERROR")
                            
                conn.commit()
                cursor.close()
                conn.close()
                log_message(f"Successfully processed {len(data)} terminal data records")
                return True
                
            except pyodbc.Error as e:
                log_message(f"Database error (attempt {retry+1}/{MAX_DB_RETRIES}): {e}", "ERROR")
                if retry < MAX_DB_RETRIES - 1:
                    time.sleep(DB_RETRY_DELAY)
                else:
                    # Buffer data for later processing
                    log_message("Max retries reached, buffering data", "WARNING")
                    return buffer_data_with_retry(data)
    except Exception as e:
        log_message(f"Unexpected error in process_terminal_data: {e}", "ERROR")
        return False

def get_buffer_stats():
    """Get statistics about the buffer contents."""
    stats = {
        "buffer_count": 0,
        "backup_buffer_count": 0,
        "buffer_files": [],
        "backup_buffer_files": [],
        "buffer_full": False,
        "api_paused": API_PAUSED
    }
    
    try:
        if Path(BUFFER_DIR).exists():
            buffer_files = list(Path(BUFFER_DIR).glob(f"{BUFFER_FILE_PREFIX}*"))
            stats["buffer_count"] = len(buffer_files)
            stats["buffer_files"] = [
                {
                    "filename": str(f.name),
                    "size": f.stat().st_size,
                    "created": datetime.fromtimestamp(f.stat().st_ctime).strftime('%Y-%m-%d %H:%M:%S'),
                    "path": str(f)
                }
                for f in buffer_files[:10]  # Limit to 10 most recent files
            ]
            
        if Path(BACKUP_BUFFER_DIR).exists():
            backup_files = list(Path(BACKUP_BUFFER_DIR).glob(f"{BUFFER_FILE_PREFIX}*"))
            stats["backup_buffer_count"] = len(backup_files)
            stats["backup_buffer_files"] = [
                {
                    "filename": str(f.name),
                    "size": f.stat().st_size,
                    "created": datetime.fromtimestamp(f.stat().st_ctime).strftime('%Y-%m-%d %H:%M:%S'),
                    "path": str(f)
                }
                for f in backup_files[:10]  # Limit to 10 most recent files
            ]
        
        stats["buffer_full"] = stats["buffer_count"] >= MAX_BUFFER_SIZE
        
        return stats
    except Exception as e:
        log_message(f"Error getting buffer stats: {e}", "ERROR")
        return stats

def retry_buffer_file(file_path):
    """Retry processing a specific buffer file."""
    try:
        file_path = Path(file_path)
        if not file_path.exists():
            log_message(f"Buffer file not found: {file_path}", "ERROR")
            return False

        if file_path.suffix.lower() == '.json':
            with open(file_path, 'r') as f:
                buffer_data = json.load(f)
        elif file_path.suffix.lower() == '.pkl':
            with open(file_path, 'rb') as f:
                buffer_data = pickle.load(f)
        else:
            log_message(f"Unsupported buffer file format: {file_path}", "ERROR")
            return False
        
        data = buffer_data.get('data', [])
        metadata = buffer_data.get('metadata', {})
        retry_count = metadata.get('retry_count', 0) + 1
        
        log_message(f"Retrying buffer file: {file_path} (attempt {retry_count})")
        
        # Process the data
        success = process_terminal_data(data)
        
        if success:
            # If successful, delete the buffer file
            try:
                os.remove(file_path)
                log_message(f"Successfully processed and removed buffer file: {file_path}")
                return True
            except Exception as e:
                log_message(f"Error removing buffer file: {e}", "ERROR")
                return False
        else:
            # If unsuccessful, update retry count in the file
            metadata['retry_count'] = retry_count
            buffer_data['metadata'] = metadata
            
            # Write updated data back to file
            if file_path.suffix.lower() == '.json':
                with open(file_path, 'w') as f:
                    json.dump(buffer_data, f, indent=2)
            else:
                with open(file_path, 'wb') as f:
                    pickle.dump(buffer_data, f)
                    
            log_message(f"Buffer retry unsuccessful, updated retry count to {retry_count}")
            return False
    except Exception as e:
        log_message(f"Error retrying buffer file: {e}", "ERROR")
        return False

def get_db_terminal_data(limit=100, offset=0, search_term=None):
    """Retrieves terminal data from the database with pagination and search."""
    try:
        conn = pyodbc.connect(
            f"DRIVER={DB_CONFIG['driver']};"
            f"SERVER={DB_CONFIG['server']};"
            f"DATABASE={DB_CONFIG['database']};"
            f"UID={DB_CONFIG['username']};"
            f"PWD={DB_CONFIG['password']}"
        )
        cursor = conn.cursor()
        
        # Get total count (for pagination)
        count_query = "SELECT COUNT(*) FROM terminal_data"
        count_params = []
        
        if search_term:
            count_query += " WHERE PSN LIKE ? OR VIN_NO LIKE ? OR MODEL LIKE ?"
            search_pattern = f"%{search_term}%"
            count_params = [search_pattern, search_pattern, search_pattern]
            
        cursor.execute(count_query, count_params)
        total_count = cursor.fetchone()[0]
        
        # Get data with pagination
        data_query = """
            SELECT TERM_ID, PSN, ADD_PSN, VIN_NO, MODEL, MODEL_DESC, COLOR_CODE, 
                   MSGN_CMNTS1, VAL1, MSGN_CMNTS2, VAL2, MSGN_CMNTS3, VAL3, 
                   MSGN_CMNTS4, VAL4, OK_NG, created_at, updated_at
            FROM terminal_data
        """
        query_params = []
        
        if search_term:
            data_query += " WHERE PSN LIKE ? OR VIN_NO LIKE ? OR MODEL LIKE ?"
            search_pattern = f"%{search_term}%"
            query_params = [search_pattern, search_pattern, search_pattern]
            
        data_query += " ORDER BY created_at DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
        query_params.extend([offset, limit])
        
        cursor.execute(data_query, query_params)
        
        columns = [column[0] for column in cursor.description]
        results = []
        
        for row in cursor.fetchall():
            row_dict = {}
            for i, value in enumerate(row):
                # Convert datetime objects to strings for JSON serialization
                if isinstance(value, datetime):
                    row_dict[columns[i]] = value.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    row_dict[columns[i]] = value
            results.append(row_dict)
            
        cursor.close()
        conn.close()
        
        return {
            "total": total_count,
            "data": results,
            "page": offset // limit + 1,
            "page_size": limit,
            "total_pages": (total_count + limit - 1) // limit
        }
    except Exception as e:
        log_message(f"Error retrieving terminal data: {e}", "ERROR")
        return {
            "total": 0,
            "data": [],
            "page": 1,
            "page_size": limit,
            "total_pages": 0,
            "error": str(e)
        }

def get_db_rejected_data(limit=100, offset=0):
    """Retrieves rejected data from the database with pagination."""
    try:
        conn = pyodbc.connect(
            f"DRIVER={DB_CONFIG['driver']};"
            f"SERVER={DB_CONFIG['server']};"
            f"DATABASE={DB_CONFIG['database']};"
            f"UID={DB_CONFIG['username']};"
            f"PWD={DB_CONFIG['password']}"
        )
        cursor = conn.cursor()
        
        # Get total count
        cursor.execute("SELECT COUNT(*) FROM rejected_data")
        total_count = cursor.fetchone()[0]
        
        # Get data with pagination
        cursor.execute("""
            SELECT TERM_ID, PSN, ADD_PSN, VIN_NO, MODEL, MODEL_DESC, COLOR_CODE, 
                   MSGN_CMNTS1, VAL1, MSGN_CMNTS2, VAL2, MSGN_CMNTS3, VAL3, 
                   MSGN_CMNTS4, VAL4, OK_NG, error_reason, created_at
            FROM rejected_data
            ORDER BY created_at DESC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
        """, (offset, limit))
        
        columns = [column[0] for column in cursor.description]
        results = []
        
        for row in cursor.fetchall():
            row_dict = {}
            for i, value in enumerate(row):
                # Convert datetime objects to strings for JSON serialization
                if isinstance(value, datetime):
                    row_dict[columns[i]] = value.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    row_dict[columns[i]] = value
            results.append(row_dict)
            
        cursor.close()
        conn.close()
        
        return {
            "total": total_count,
            "data": results,
            "page": offset // limit + 1,
            "page_size": limit,
            "total_pages": (total_count + limit - 1) // limit
        }
    except Exception as e:
        log_message(f"Error retrieving rejected data: {e}", "ERROR")
        return {
            "total": 0,
            "data": [],
            "page": 1,
            "page_size": limit,
            "total_pages": 0,
            "error": str(e)
        }

def get_daily_api_stats(days=7):
    """Gets daily statistics for API data processing."""
    try:
        conn = pyodbc.connect(
            f"DRIVER={DB_CONFIG['driver']};"
            f"SERVER={DB_CONFIG['server']};"
            f"DATABASE={DB_CONFIG['database']};"
            f"UID={DB_CONFIG['username']};"
            f"PWD={DB_CONFIG['password']}"
        )
        cursor = conn.cursor()
        
        # Get daily stats for terminal data
        cursor.execute("""
            SELECT 
                CONVERT(date, created_at) as day,
                COUNT(*) as count
            FROM terminal_data
            WHERE created_at >= DATEADD(day, -?, GETDATE())
            GROUP BY CONVERT(date, created_at)
            ORDER BY day
        """, (days,))
        
        terminal_stats = {}
        for row in cursor.fetchall():
            terminal_stats[row[0].strftime('%Y-%m-%d')] = row[1]
            
        # Get daily stats for rejected data
        cursor.execute("""
            SELECT 
                CONVERT(date, created_at) as day,
                COUNT(*) as count
            FROM rejected_data
            WHERE created_at >= DATEADD(day, -?, GETDATE())
            GROUP BY CONVERT(date, created_at)
            ORDER BY day
        """, (days,))
        
        rejected_stats = {}
        for row in cursor.fetchall():
            rejected_stats[row[0].strftime('%Y-%m-%d')] = row[1]
            
        cursor.close()
        conn.close()
        
        # Generate stats for all days in range
        result = []
        for i in range(days, -1, -1):
            day = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            result.append({
                "date": day,
                "processed": terminal_stats.get(day, 0),
                "rejected": rejected_stats.get(day, 0)
            })
            
        return result
    except Exception as e:
        log_message(f"Error retrieving API stats: {e}", "ERROR")
        return []

def test_db_connection():
    """Tests the database connection and returns status."""
    try:
        conn = pyodbc.connect(
            f"DRIVER={DB_CONFIG['driver']};"
            f"SERVER={DB_CONFIG['server']};"
            f"DATABASE={DB_CONFIG['database']};"
            f"UID={DB_CONFIG['username']};"
            f"PWD={DB_CONFIG['password']}",
            timeout=5  # Short timeout for connection test
        )
        cursor = conn.cursor()
        cursor.execute("SELECT @@version")
        version = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        return {
            "status": "connected",
            "driver": DB_CONFIG['driver'],
            "server": DB_CONFIG['server'],
            "database": DB_CONFIG['database'],
            "version": version
        }
    except Exception as e:
        return {
            "status": "error",
            "driver": DB_CONFIG['driver'],
            "server": DB_CONFIG['server'],
            "database": DB_CONFIG['database'],
            "error": str(e)
        }

def test_api_connection():
    """Tests the API connection and returns status."""
    try:
        token = get_login_token()
        if not token:
            return {
                "status": "error",
                "message": "Failed to obtain token"
            }
            
        url = f"{BASE_URL}GetTerminalData"
        data = {
            "VendorCode": VENDOR_CODE,
            "TermID": TERM_IDS
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
            "VendorAPISecurity": API_KEY
        }
        
        response = requests.post(url, json=data, headers=headers, timeout=10)
        
        if response.status_code == 200:
            response_data = response.json()
            return {
                "status": "connected",
                "response_code": response_data.get("ResponseCode"),
                "message": response_data.get("ResponseMessage"),
                "base_url": BASE_URL,
                "vendor_code": VENDOR_CODE,
                "term_id": TERM_IDS
            }
        else:
            return {
                "status": "error",
                "http_status": response.status_code,
                "message": f"HTTP error {response.status_code}",
                "base_url": BASE_URL,
                "vendor_code": VENDOR_CODE,
                "term_id": TERM_IDS
            }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "base_url": BASE_URL,
            "vendor_code": VENDOR_CODE,
            "term_id": TERM_IDS
        }

def delete_buffer_file(file_path):
    """Deletes a specific buffer file."""
    try:
        path = Path(file_path)
        if path.exists():
            os.remove(path)
            log_message(f"Deleted buffer file: {file_path}")
            return True
        else:
            log_message(f"Buffer file not found: {file_path}", "WARNING")
            return False
    except Exception as e:
        log_message(f"Error deleting buffer file: {e}", "ERROR")
        return False

def process_all_buffer_files():
    """Process all buffered files in sequence."""
    log_message("Starting batch processing of buffer files")
    success_count = 0
    fail_count = 0
    
    try:
        # Process main buffer directory
        if Path(BUFFER_DIR).exists():
            buffer_files = list(Path(BUFFER_DIR).glob(f"{BUFFER_FILE_PREFIX}*"))
            log_message(f"Found {len(buffer_files)} files in main buffer")
            
            for file_path in buffer_files:
                if retry_buffer_file(file_path):
                    success_count += 1
                else:
                    fail_count += 1
                    
        # Process backup buffer directory
        if Path(BACKUP_BUFFER_DIR).exists():
            backup_files = list(Path(BACKUP_BUFFER_DIR).glob(f"{BUFFER_FILE_PREFIX}*"))
            log_message(f"Found {len(backup_files)} files in backup buffer")
            
            for file_path in backup_files:
                if retry_buffer_file(file_path):
                    success_count += 1
                else:
                    fail_count += 1
                    
        log_message(f"Buffer processing complete. Successful: {success_count}, Failed: {fail_count}")
        return {
            "success_count": success_count,
            "fail_count": fail_count,
            "total": success_count + fail_count
        }
    except Exception as e:
        log_message(f"Error processing buffer files: {e}", "ERROR")
        return {
            "success_count": success_count,
            "fail_count": fail_count,
            "total": success_count + fail_count,
            "error": str(e)
        }

def update_api_config(config_updates):
    """Updates API configuration values."""
    global BASE_URL, API_KEY, USER_ID, PASSWORD, VENDOR_CODE, TERM_IDS
    global MAX_BUFFER_SIZE, BUFFER_CHECK_INTERVAL, REJECTED_TABLE_MAX_ROWS
    
    updated = {}
    
    # Update API connection parameters
    if "base_url" in config_updates:
        BASE_URL = config_updates["base_url"]
        updated["base_url"] = BASE_URL
        
    if "api_key" in config_updates:
        API_KEY = config_updates["api_key"]
        updated["api_key"] = "****" + API_KEY[-8:] if API_KEY else ""
        
    if "user_id" in config_updates:
        USER_ID = config_updates["user_id"]
        updated["user_id"] = USER_ID
        
    if "password" in config_updates:
        PASSWORD = config_updates["password"]
        updated["password"] = "********" if PASSWORD else ""
        
    if "vendor_code" in config_updates:
        VENDOR_CODE = config_updates["vendor_code"]
        updated["vendor_code"] = VENDOR_CODE
        
    if "term_ids" in config_updates:
        TERM_IDS = config_updates["term_ids"]
        updated["term_ids"] = TERM_IDS
        
    # Update buffer configuration
    if "max_buffer_size" in config_updates:
        try:
            MAX_BUFFER_SIZE = int(config_updates["max_buffer_size"])
            updated["max_buffer_size"] = MAX_BUFFER_SIZE
        except (ValueError, TypeError):
            log_message("Invalid max_buffer_size value", "ERROR")
            
    if "buffer_check_interval" in config_updates:
        try:
            BUFFER_CHECK_INTERVAL = int(config_updates["buffer_check_interval"])
            updated["buffer_check_interval"] = BUFFER_CHECK_INTERVAL
        except (ValueError, TypeError):
            log_message("Invalid buffer_check_interval value", "ERROR")
            
    if "rejected_table_max_rows" in config_updates:
        try:
            REJECTED_TABLE_MAX_ROWS = int(config_updates["rejected_table_max_rows"])
            updated["rejected_table_max_rows"] = REJECTED_TABLE_MAX_ROWS
        except (ValueError, TypeError):
            log_message("Invalid rejected_table_max_rows value", "ERROR")
            
    log_message(f"Updated API configuration: {', '.join(updated.keys())}")
    return updated

def update_db_config(config_updates):
    """Updates database configuration values."""
    global DB_CONFIG
    
    updated = {}
    
    if "server" in config_updates:
        DB_CONFIG["server"] = config_updates["server"]
        updated["server"] = DB_CONFIG["server"]
        
    if "database" in config_updates:
        DB_CONFIG["database"] = config_updates["database"]
        updated["database"] = DB_CONFIG["database"]
        
    if "username" in config_updates:
        DB_CONFIG["username"] = config_updates["username"]
        updated["username"] = DB_CONFIG["username"]
        
    if "password" in config_updates:
        DB_CONFIG["password"] = config_updates["password"]
        updated["password"] = "********" if DB_CONFIG["password"] else ""
        
    if "driver" in config_updates:
        DB_CONFIG["driver"] = config_updates["driver"]
        updated["driver"] = DB_CONFIG["driver"]
        
    log_message(f"Updated database configuration: {', '.join(updated.keys())}")
    return updated

def get_current_config():
    """Returns the current configuration values."""
    return {
        "api": {
            "base_url": BASE_URL,
            "api_key": "****" + API_KEY[-8:] if API_KEY else "",
            "user_id": USER_ID,
            "password": "********" if PASSWORD else "",
            "vendor_code": VENDOR_CODE,
            "term_ids": TERM_IDS,
            "max_buffer_size": MAX_BUFFER_SIZE,
            "buffer_check_interval": BUFFER_CHECK_INTERVAL,
            "rejected_table_max_rows": REJECTED_TABLE_MAX_ROWS
        },
        "database": {
            "server": DB_CONFIG["server"],
            "database": DB_CONFIG["database"],
            "username": DB_CONFIG["username"],
            "password": "********" if DB_CONFIG["password"] else "",
            "driver": DB_CONFIG["driver"]
        }
    }

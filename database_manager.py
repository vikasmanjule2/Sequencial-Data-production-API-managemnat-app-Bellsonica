import pyodbc
import time
import traceback
from datetime import datetime
import logging
from typing import Dict, List, Optional, Tuple, Any

class DatabaseManager:
    # Database Configuration
    DB_CONFIG = {
        "server": "VIKPC",
        "database": "Bellsonica",
        "username": "sa",
        "password": "sql_123",
        "driver": "{ODBC Driver 17 for SQL Server}"
    }
    
    # Database Retry Configuration
    MAX_DB_RETRIES = 3
    DB_RETRY_DELAY = 1  # second
    REJECTED_TABLE_MAX_ROWS = 200  # Maximum rows to keep in rejected table
    
    def __init__(self, logger=None):
        self.logger = logger or logging.getLogger(__name__)
        self.check_and_update_tables()
        
    def get_connection(self):
        """Get a database connection with retry logic"""
        for attempt in range(self.MAX_DB_RETRIES):
            try:
                conn = pyodbc.connect(
                    f"DRIVER={self.DB_CONFIG['driver']};"
                    f"SERVER={self.DB_CONFIG['server']};"
                    f"DATABASE={self.DB_CONFIG['database']};"
                    f"UID={self.DB_CONFIG['username']};"
                    f"PWD={self.DB_CONFIG['password']}"
                )
                return conn
            except Exception as e:
                self.logger.error(f"Database connection attempt {attempt+1} failed: {e}")
                if attempt < self.MAX_DB_RETRIES - 1:
                    time.sleep(self.DB_RETRY_DELAY)
                else:
                    raise
        
        # Should never reach here due to the raise in the loop, but just in case
        raise ConnectionError("Failed to connect to database after multiple attempts")
    
    def check_and_update_tables(self):
        """Check if tables exist and have the correct columns, update if needed."""
        try:
            conn = self.get_connection()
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
            self.logger.info("Tables verified/updated successfully")
        except Exception as e:
            self.logger.error(f"Error updating tables: {e}")
            raise
    
    def get_from_db(self, key_name):
        """Retrieves an encrypted value or token from the database with backward compatibility."""
        try:
            conn = self.get_connection()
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
            self.logger.error(f"Error retrieving from database: {e}")
            raise
    
    def store_in_db(self, key_name, encrypted_value=None, token=None):
        """Stores data in the database with backward compatibility."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
    
            # Try with the new columns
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
            except pyodbc.Error as e:
                # If that fails, try with the old column format
                self.logger.warning(f"Insert with new columns failed: {e}. Trying legacy format.")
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
            self.logger.info(f"Data stored in database for key: {key_name}")
            return True
        except Exception as e:
            self.logger.error(f"Error storing in database: {e}")
            raise
    
    def get_terminal_data(self, limit=100, offset=0, search_term=None, sort_by="ID", sort_order="DESC"):
        """Get terminal data with pagination, search, and sorting"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Base query
            query = """
                SELECT ID, TERM_ID, PSN, ADD_PSN, VIN_NO, MODEL, MODEL_DESC, COLOR_CODE,
                       MSGN_CMNTS1, VAL1, MSGN_CMNTS2, VAL2, MSGN_CMNTS3, VAL3, MSGN_CMNTS4, VAL4, 
                       OK_NG, created_at, updated_at
                FROM terminal_data
            """
            
            # Add search condition if provided
            params = []
            if search_term:
                query += " WHERE PSN LIKE ? OR VIN_NO LIKE ? OR MODEL LIKE ?"
                search_pattern = f"%{search_term}%"
                params.extend([search_pattern, search_pattern, search_pattern])
            
            # Add sorting
            query += f" ORDER BY {sort_by} {sort_order}"
            
            # Add pagination
            query += " OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
            params.extend([offset, limit])
            
            cursor.execute(query, params)
            
            # Convert to list of dictionaries
            columns = [column[0] for column in cursor.description]
            results = []
            for row in cursor.fetchall():
                results.append(dict(zip(columns, row)))
            
            # Get total count
            count_query = "SELECT COUNT(*) FROM terminal_data"
            if search_term:
                count_query += " WHERE PSN LIKE ? OR VIN_NO LIKE ? OR MODEL LIKE ?"
                cursor.execute(count_query, [search_pattern, search_pattern, search_pattern])
            else:
                cursor.execute(count_query)
            
            total_count = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
            
            return {
                "data": results,
                "total_count": total_count,
                "page": offset // limit + 1,
                "total_pages": (total_count + limit - 1) // limit
            }
        except Exception as e:
            self.logger.error(f"Error retrieving terminal data: {e}")
            raise
    
    def get_rejected_data(self, limit=100, offset=0, search_term=None, sort_by="ID", sort_order="DESC"):
        """Get rejected data with pagination, search, and sorting"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Base query
            query = """
                SELECT ID, TERM_ID, PSN, ADD_PSN, VIN_NO, MODEL, MODEL_DESC, COLOR_CODE,
                       MSGN_CMNTS1, VAL1, MSGN_CMNTS2, VAL2, MSGN_CMNTS3, VAL3, MSGN_CMNTS4, VAL4, 
                       OK_NG, error_reason, created_at
                FROM rejected_data
            """
            
            # Add search condition if provided
            params = []
            if search_term:
                query += " WHERE PSN LIKE ? OR VIN_NO LIKE ? OR MODEL LIKE ? OR error_reason LIKE ?"
                search_pattern = f"%{search_term}%"
                params.extend([search_pattern, search_pattern, search_pattern, search_pattern])
            
            # Add sorting
            query += f" ORDER BY {sort_by} {sort_order}"
            
            # Add pagination
            query += " OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
            params.extend([offset, limit])
            
            cursor.execute(query, params)
            
            # Convert to list of dictionaries
            columns = [column[0] for column in cursor.description]
            results = []
            for row in cursor.fetchall():
                results.append(dict(zip(columns, row)))
            
            # Get total count
            count_query = "SELECT COUNT(*) FROM rejected_data"
            if search_term:
                count_query += " WHERE PSN LIKE ? OR VIN_NO LIKE ? OR MODEL LIKE ? OR error_reason LIKE ?"
                cursor.execute(count_query, [search_pattern, search_pattern, search_pattern, search_pattern])
            else:
                cursor.execute(count_query)
            
            total_count = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
            
            return {
                "data": results,
                "total_count": total_count,
                "page": offset // limit + 1,
                "total_pages": (total_count + limit - 1) // limit
            }
        except Exception as e:
            self.logger.error(f"Error retrieving rejected data: {e}")
            raise
    
    def get_db_stats(self):
        """Get various statistics about the database"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            stats = {}
            
            # Get terminal data count
            cursor.execute("SELECT COUNT(*) FROM terminal_data")
            stats['terminal_data_count'] = cursor.fetchone()[0]
            
            # Get rejected data count
            cursor.execute("SELECT COUNT(*) FROM rejected_data")
            stats['rejected_data_count'] = cursor.fetchone()[0]
            
            # Get latest records timestamp
            cursor.execute("SELECT MAX(created_at) FROM terminal_data")
            latest_terminal = cursor.fetchone()[0]
            stats['latest_terminal_timestamp'] = latest_terminal.strftime('%Y-%m-%d %H:%M:%S') if latest_terminal else None
            
            cursor.execute("SELECT MAX(created_at) FROM rejected_data")
            latest_rejected = cursor.fetchone()[0]
            stats['latest_rejected_timestamp'] = latest_rejected.strftime('%Y-%m-%d %H:%M:%S') if latest_rejected else None
            
            # Get token count
            cursor.execute("SELECT COUNT(*) FROM encryption_data WHERE key_name = 'TOKEN'")
            stats['token_count'] = cursor.fetchone()[0]
            
            # Get latest token timestamp
            cursor.execute("""
                SELECT MAX(COALESCE(created_at, timestamp)) 
                FROM encryption_data 
                WHERE key_name = 'TOKEN'
            """)
            latest_token = cursor.fetchone()[0]
            stats['latest_token_timestamp'] = latest_token.strftime('%Y-%m-%d %H:%M:%S') if latest_token else None
            
            cursor.close()
            conn.close()
            
            return stats
        except Exception as e:
            self.logger.error(f"Error retrieving database stats: {e}")
            return {
                'error': str(e),
                'terminal_data_count': 0,
                'rejected_data_count': 0,
                'latest_terminal_timestamp': None,
                'latest_rejected_timestamp': None,
                'token_count': 0,
                'latest_token_timestamp': None
            }

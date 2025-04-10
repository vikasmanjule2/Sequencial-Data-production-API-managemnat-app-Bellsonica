"""
Database operations utility module for Bellsonica API Manager
"""
import pyodbc
from datetime import datetime, timedelta
import threading
import time
from api_core import DB_CONFIG, log_message

class DatabaseMonitor:
    """Monitors database connectivity and performance"""
    
    def __init__(self, callback=None):
        self.callback = callback
        self.running = False
        self.monitoring_thread = None
        self.connection_status = "unknown"
        self.last_check_time = None
        self.response_time = None
        self.error_message = None
        
    def start_monitoring(self, interval=60):
        """Start the database monitoring thread"""
        if self.running:
            return
            
        self.running = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            args=(interval,),
            daemon=True
        )
        self.monitoring_thread.start()
        log_message("Database monitoring started")
        
    def stop_monitoring(self):
        """Stop the database monitoring thread"""
        self.running = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=1.0)
            self.monitoring_thread = None
        log_message("Database monitoring stopped")
        
    def _monitoring_loop(self, interval):
        """Internal monitoring loop that checks DB connectivity"""
        while self.running:
            self.check_connection()
            time.sleep(interval)
            
    def check_connection(self):
        """Check database connection and measure response time"""
        start_time = time.time()
        self.last_check_time = datetime.now()
        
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
            cursor.execute("SELECT 1")  # Simple query to test connection
            cursor.fetchone()
            cursor.close()
            conn.close()
            
            self.response_time = time.time() - start_time
            self.connection_status = "connected"
            self.error_message = None
            
        except Exception as e:
            self.response_time = time.time() - start_time
            self.connection_status = "error"
            self.error_message = str(e)
            log_message(f"Database connection error: {e}", "ERROR")
            
        # Send update through callback if available
        if self.callback:
            self.callback({
                "status": self.connection_status,
                "response_time": self.response_time,
                "last_check": self.last_check_time.strftime('%Y-%m-%d %H:%M:%S'),
                "error": self.error_message
            })
            
        return {
            "status": self.connection_status,
            "response_time": self.response_time,
            "last_check": self.last_check_time.strftime('%Y-%m-%d %H:%M:%S'),
            "error": self.error_message
        }
        
    def get_status(self):
        """Get the current database status"""
        if not self.last_check_time:
            self.check_connection()
            
        return {
            "status": self.connection_status,
            "response_time": self.response_time,
            "last_check": self.last_check_time.strftime('%Y-%m-%d %H:%M:%S') if self.last_check_time else None,
            "error": self.error_message
        }

def get_system_stats():
    """Get overall system statistics from the database"""
    try:
        conn = pyodbc.connect(
            f"DRIVER={DB_CONFIG['driver']};"
            f"SERVER={DB_CONFIG['server']};"
            f"DATABASE={DB_CONFIG['database']};"
            f"UID={DB_CONFIG['username']};"
            f"PWD={DB_CONFIG['password']}"
        )
        cursor = conn.cursor()
        
        # Get total counts
        stats = {}
        
        # Terminal data count
        cursor.execute("SELECT COUNT(*) FROM terminal_data")
        stats["terminal_data_count"] = cursor.fetchone()[0]
        
        # Rejected data count
        cursor.execute("SELECT COUNT(*) FROM rejected_data")
        stats["rejected_data_count"] = cursor.fetchone()[0]
        
        # Most recent terminal data
        cursor.execute("""
            SELECT TOP 1 created_at FROM terminal_data 
            ORDER BY created_at DESC
        """)
        row = cursor.fetchone()
        stats["last_terminal_data"] = row[0].strftime('%Y-%m-%d %H:%M:%S') if row else None
        
        # Most recent rejected data
        cursor.execute("""
            SELECT TOP 1 created_at FROM rejected_data 
            ORDER BY created_at DESC
        """)
        row = cursor.fetchone()
        stats["last_rejected_data"] = row[0].strftime('%Y-%m-%d %H:%M:%S') if row else None
        
        # Today's counts
        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute("""
            SELECT COUNT(*) FROM terminal_data 
            WHERE CONVERT(date, created_at) = ?
        """, (today,))
        stats["today_terminal_count"] = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT COUNT(*) FROM rejected_data 
            WHERE CONVERT(date, created_at) = ?
        """, (today,))
        stats["today_rejected_count"] = cursor.fetchone()[0]
        
        # Last 7 days trend
        cursor.execute("""
            SELECT 
                CONVERT(date, created_at) as day,
                COUNT(*) as count
            FROM terminal_data
            WHERE created_at >= DATEADD(day, -7, GETDATE())
            GROUP BY CONVERT(date, created_at)
            ORDER BY day
        """)
        
        weekly_trend = {}
        for i in range(7):
            day = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            weekly_trend[day] = 0
            
        for row in cursor.fetchall():
            weekly_trend[row[0].strftime('%Y-%m-%d')] = row[1]
            
        stats["weekly_trend"] = [
            {"date": date, "count": count} 
            for date, count in weekly_trend.items()
        ]
        
        cursor.close()
        conn.close()
        
        return stats
    except Exception as e:
        log_message(f"Error getting system stats: {e}", "ERROR")
        return {
            "error": str(e),
            "terminal_data_count": 0,
            "rejected_data_count": 0
        }

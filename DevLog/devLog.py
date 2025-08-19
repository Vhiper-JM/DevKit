# devlog.py
# The Ultimate Logging and Debugging Module

import logging
import logging.handlers
import sys
import json
from functools import wraps
from datetime import datetime

# --- 1. Core Functionality: Log Levels and Hierarchy ---

# Custom log level for TRACE
TRACE_LEVEL_NUM = 5
logging.addLevelName(TRACE_LEVEL_NUM, "TRACE")

def trace(self, message, *args, **kws):
    """Custom method for the TRACE log level."""
    # Ensure the custom method works with the standard logging system's level checking
    if self.isEnabledFor(TRACE_LEVEL_NUM):
        self._log(TRACE_LEVEL_NUM, message, args, **kws)

logging.Logger.trace = trace

# --- Global Logger Instance ---
# This holds the configured logger instance.
_logger = None

class DevLog:
    """
    Main class to interact with the logging system.
    This class wraps the standard logging library to provide the requested features.
    """

    def __init__(self, name='devlog'):
        """Initializes the logger instance."""
        self.logger = logging.getLogger(name)

    def fatal(self, msg, *args, **kwargs):
        """Logs a message with FATAL (CRITICAL) severity."""
        self.logger.critical(msg, *args, **kwargs)

    def error(self, msg, *args, **kwargs):
        """Logs a message with ERROR severity."""
        self.logger.error(msg, *args, **kwargs)

    def warn(self, msg, *args, **kwargs):
        """Logs a message with WARN severity."""
        self.logger.warning(msg, *args, **kwargs)

    def info(self, msg, *args, **kwargs):
        """Logs a message with INFO severity."""
        self.logger.info(msg, *args, **kwargs)

    def debug(self, msg, *args, **kwargs):
        """Logs a message with DEBUG severity."""
        self.logger.debug(msg, *args, **kwargs)

    def trace(self, msg, *args, **kwargs):
        """Logs a message with TRACE severity."""
        self.logger.trace(msg, *args, **kwargs)

    def error_with_traceback(self, e):
        """
        Logs an exception with its full stack trace.
        :param e: The exception object.
        """
        # The `exc_info=True` argument automatically adds the full traceback to the log message
        self.logger.error(f"Exception occurred: {e}", exc_info=True)

    def pretty_print(self, data, level='debug'):
        """
        Logs complex data structures in a readable, formatted way.
        :param data: The dictionary, list, or other object to log.
        :param level: The log level to use (e.g., 'debug', 'info').
        """
        # Use json.dumps with indent to format the data for readability
        formatted_data = json.dumps(data, indent=4, sort_keys=True, default=str)
        # Safely get the logging method based on the provided 'level' string, defaulting to debug
        log_method = getattr(self.logger, level, self.logger.debug)
        log_method(f"\n{formatted_data}")

# --- 2. Required Features: Configuration and Initialization ---

def init_logger(
    level='INFO',
    targets=['console'],
    log_format='[%(asctime)s] [%(levelname)-8s] [%(name)s:%(funcName)s:%(lineno)d] - %(message)s',
    filename='app.log',
    max_bytes=10*1024*1024, # 10 MB
    backup_count=5,
    memory_capacity=100
):
    """
    Initializes and configures the root logger.

    :param level: The minimum log level to output (e.g., 'DEBUG', 'INFO').
    :param targets: A list of output targets ('console', 'file', 'memory').
    :param log_format: The format string for log messages.
    :param filename: The name of the log file if 'file' target is used.
    :param max_bytes: The maximum size of a log file before rotation.
    :param backup_count: The number of backup log files to keep.
    :param memory_capacity: The number of log records to store in the memory buffer.
    """
    global _logger
    if _logger is not None:
        # Clear existing handlers to prevent duplicate logs if the function is called multiple times
        _logger.handlers.clear()
        
    _logger = logging.getLogger('devlog')
    
    # Set the log level
    # Use getattr to get the correct logging level constant from its string name
    log_level = getattr(logging, level.upper(), logging.INFO)
    _logger.setLevel(log_level)

    # Create formatter
    formatter = logging.Formatter(log_format)

    # --- B. Output Targets (Handlers) ---

    if 'console' in targets:
        # StreamHandler sends logs to the console (stdout or stderr)
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        _logger.addHandler(console_handler)

    if 'file' in targets:
        # RotatingFileHandler handles log rotation automatically to prevent large log files
        file_handler = logging.handlers.RotatingFileHandler(
            filename, maxBytes=max_bytes, backupCount=backup_count
        )
        file_handler.setFormatter(formatter)
        _logger.addHandler(file_handler)

    if 'memory' in targets:
        # MemoryHandler buffers log records in memory until a certain condition is met (e.g., flushLevel is reached)
        memory_handler = logging.handlers.MemoryHandler(
            capacity=memory_capacity,
            flushLevel=logging.ERROR, # Flushes when an ERROR or higher is logged
            # target=file_handler # Example: flush to file handler
        )
        memory_handler.setFormatter(formatter)
        _logger.addHandler(memory_handler)
        
    return DevLog('devlog')

def get_logger(name='default'):
    """
    Returns a named logger instance.
    This allows for per-component logging.
    """
    if _logger is None:
        # A check to ensure the logger has been configured before trying to use it
        raise RuntimeError("Logger not initialized. Call init_logger() first.")
    # Create a child logger (e.g., 'devlog.database') for better log organization
    return DevLog(f"devlog.{name}")

def set_level(level):
    """
    Dynamically changes the log level at runtime.
    :param level: The new log level string.
    """
    if _logger is None:
        raise RuntimeError("Logger not initialized. Call init_logger() first.")
    log_level = getattr(logging, level.upper(), logging.INFO)
    # This changes the logging threshold for all handlers attached to the root logger
    _logger.setLevel(log_level)
    print(f"Log level changed to {level.upper()}")


# --- C. Usability and Developer Experience ---

def trace_func(logger_instance):
    """
    A decorator to automatically log function entry, exit, arguments, and return value.
    :param logger_instance: An instance of the DevLog class.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            func_name = func.__name__
            # Log the function call and its arguments for debugging purposes
            logger_instance.trace(f"Entering: {func_name}(args={args}, kwargs={kwargs})")
            start_time = datetime.now()
            try:
                result = func(*args, **kwargs)
                end_time = datetime.now()
                duration = end_time - start_time
                # Log the function's return value and execution time
                logger_instance.trace(f"Exiting: {func_name} (return={result}, duration={duration})")
                return result
            except Exception as e:
                # If an exception occurs, log it and then re-raise to maintain the original program flow
                logger_instance.error(f"Exception in {func_name}: {e}", exc_info=True)
                raise
        return wrapper
    return decorator


# --- Example Usage ---
if __name__ == "__main__":
    # 1. Initialize the logger
    # Set to TRACE to see all levels of output for the demo
    log = init_logger(level='TRACE', targets=['console', 'file'], filename='example.log')

    log.info("Logger initialized. Starting application demo.")

    # 2. Demonstrate different log levels
    log.trace("This is a trace message. Very detailed.")
    log.debug("This is a debug message. Useful for developers.")
    log.info("This is an info message. Standard operational information.")
    log.warn("This is a warning. Something unexpected happened.")
    log.error("This is an error. A specific operation failed.")
    log.fatal("This is a fatal error. The application might crash.")

    # 3. Demonstrate per-component logging
    db_logger = get_logger('database')
    api_logger = get_logger('api')
    
    db_logger.info("Connecting to the database...")
    api_logger.debug("Received a request on /users endpoint.")

    # 4. Demonstrate dynamic level switching
    log.info("Switching log level to WARN.")
    set_level('WARN')
    log.debug("This debug message should NOT appear.")
    log.info("This info message should NOT appear either.")
    log.warn("This warning message WILL appear.")
    set_level('DEBUG') # Switch back for other demos
    log.info("Log level switched back to DEBUG.")


    # 5. Demonstrate the function tracing decorator
    @trace_func(log)
    def sample_calculation(a, b):
        """A simple function to demonstrate the tracer."""
        log.debug(f"Performing calculation: {a} + {b}")
        return a + b

    result = sample_calculation(10, 5)
    log.info(f"Result of sample_calculation: {result}")

    # 6. Demonstrate exception handling
    @trace_func(log)
    def risky_operation():
        """A function that will raise an exception."""
        log.info("Attempting a risky operation...")
        # This will raise a ZeroDivisionError
        result = 1 / 0
        return result

    try:
        risky_operation()
    except Exception as e:
        # The decorator will log the exception, but we can also log it manually
        log.error_with_traceback(e)
        log.fatal("Caught an exception from risky_operation. Application will now exit.")

    # 7. Demonstrate pretty printing of complex data
    user_data = {
        "userId": 123,
        "username": "testuser",
        "roles": ["admin", "editor"],
        "preferences": {
            "theme": "dark",
            "notifications": True
        }
    }
    log.info("Logging user data object:")
    log.pretty_print(user_data, level='info')
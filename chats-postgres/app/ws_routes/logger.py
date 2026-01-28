import logging
import sys

# Configure logging with proper formatting and stream output
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.StreamHandler(sys.stderr)
    ]
)

ws_logger = logging.getLogger("websocket")
ws_logger.setLevel(logging.DEBUG)
# Ensure websocket logger has a handler so logs appear even if root logging configured by ASGI server
if not ws_logger.handlers:
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG)
    handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    ws_logger.addHandler(handler)
    ws_logger.propagate = False

# WebSocket configuration
KEEP_ALIVE_INTERVAL = 30  # seconds

def log_connection(email: str, location: str, action: str):
    """Log WebSocket connection events"""
    ws_logger.info(f"Connection {action}: {email} at {location}")

def log_action(email: str, chat_id: str, action: str, status: str, details: str = ""):
    """Log user actions"""
    msg = f"Action: {email} -> {action} in chat {chat_id} [{status}]"
    if details:
        msg += f" - {details}"
    ws_logger.info(msg)

def log_error(email: str, location: str, error: Exception, context: str = ""):
    """Log errors"""
    msg = f"Error at {location} for {email}"
    if context:
        msg += f" [{context}]"
    msg += f": {str(error)}"
    ws_logger.error(msg, exc_info=True)

def log_broadcast(chat_id: str, event_type: str, count: int):
    """Log broadcast events"""
    ws_logger.debug(f"Broadcast: {event_type} to chat {chat_id} ({count} connections)")

def log_watchdog_error(service: str, error: Exception, context: str = ""):
    """Log watchdog errors"""
    msg = f"Watchdog error in {service}"
    if context:
        msg += f" [{context}]"
    msg += f": {str(error)}"
    ws_logger.error(msg, exc_info=True)

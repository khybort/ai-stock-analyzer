"""WebSocket connection manager"""
import json
import logging
from typing import Dict, Set

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections"""

    def __init__(self):
        # user_id -> Set[WebSocket]
        self.active_connections: Dict[int, Set[WebSocket]] = {}
        # WebSocket -> user_id
        self.connection_users: Dict[WebSocket, int] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        """Connect a new WebSocket"""
        await websocket.accept()

        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()

        self.active_connections[user_id].add(websocket)
        self.connection_users[websocket] = user_id

        logger.info(f"WebSocket connected for user {user_id}")

    def disconnect(self, websocket: WebSocket):
        """Disconnect a WebSocket"""
        user_id = self.connection_users.get(websocket)
        if user_id:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
            del self.connection_users[websocket]
            logger.info(f"WebSocket disconnected for user {user_id}")

    async def send_personal_message(self, message: dict, user_id: int):
        """Send message to specific user"""
        if user_id in self.active_connections:
            disconnected = set()
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Error sending message to user {user_id}: {e}")
                    disconnected.add(connection)

            # Remove disconnected connections
            for conn in disconnected:
                self.disconnect(conn)

    async def broadcast(self, message: dict):
        """Broadcast message to all connected users"""
        disconnected = set()
        for user_id, connections in self.active_connections.items():
            for connection in connections:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Error broadcasting to user {user_id}: {e}")
                    disconnected.add(connection)

        # Remove disconnected connections
        for conn in disconnected:
            self.disconnect(conn)

    async def send_stock_update(self, symbol: str, price_data: dict):
        """Send stock update to all connected users - optimized with error handling"""
        message = {
            "type": "price_update",
            "symbol": symbol,
            "data": {
                "price": price_data.get("price"),
                "change": price_data.get("change", 0),
                "change_percent": price_data.get("change_percent", 0),
                "volume": price_data.get("volume", 0),
                "timestamp": price_data.get("timestamp"),
            },
        }

        # Use broadcast but with better error handling
        disconnected = set()
        for user_id, connections in self.active_connections.items():
            for connection in connections:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.warning(f"Error sending stock update to user {user_id}: {e}")
                    disconnected.add(connection)

        # Clean up disconnected connections
        for conn in disconnected:
            self.disconnect(conn)

    async def send_analysis_complete(self, user_id: int, analysis_id: int, result: dict):
        """Send analysis completion to user"""
        await self.send_personal_message(
            {
                "type": "analysis_complete",
                "analysis_id": analysis_id,
                "result": result,
            },
            user_id,
        )

    async def send_notification(self, user_id: int, notification_type: str, message: str):
        """Send notification to user"""
        await self.send_personal_message(
            {
                "type": "notification",
                "notification_type": notification_type,
                "message": message,
            },
            user_id,
        )


# Global manager instance
manager = ConnectionManager()

"""WebSocket endpoint"""
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from jose import JWTError, jwt

from src.config import settings
from src.presentation.middleware.auth import get_current_user
from src.presentation.websocket.manager import manager

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = None):
    """WebSocket endpoint for real-time updates"""
    if not token:
        await websocket.close(code=1008, reason="Token required")
        return

    try:
        # Verify token
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        user_id = payload.get("sub")

        if not user_id:
            await websocket.close(code=1008, reason="Invalid token")
            return

        # Connect
        await manager.connect(websocket, user_id)

        # Send welcome message
        await websocket.send_json(
            {
                "type": "connected",
                "message": "WebSocket connected successfully",
            }
        )

        # Keep connection alive
        while True:
            try:
                data = await websocket.receive_json()
                # Echo back or handle client messages
                await websocket.send_json(
                    {
                        "type": "echo",
                        "data": data,
                    }
                )
            except WebSocketDisconnect:
                break

    except JWTError:
        await websocket.close(code=1008, reason="Invalid token")
    except Exception as e:
        await websocket.close(code=1011, reason=f"Server error: {str(e)}")
    finally:
        manager.disconnect(websocket)

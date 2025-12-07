"""
Logging infrastructure module
"""
from .loki_client import LokiClient, loki_client

__all__ = ["LokiClient", "loki_client"]


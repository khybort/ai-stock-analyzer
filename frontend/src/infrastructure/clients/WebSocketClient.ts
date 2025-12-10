/**
 * WebSocket Client
 * Clean Architecture - Infrastructure Layer
 */
import { io, Socket } from 'socket.io-client';
import { IAuthService } from '@/domain/services/IAuthService';

export class WebSocketClient {
  private socket: Socket | null = null;
  private authService: IAuthService;
  private url: string;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 10;
  private eventHandlers: Map<string, Set<(...args: any[]) => void>> = new Map();

  constructor(url: string, authService: IAuthService) {
    this.url = url;
    this.authService = authService;
  }

  async connect(): Promise<void> {
    const token = await this.authService.getAccessToken();
    
    if (!token) {
      throw new Error('No access token available');
    }

    // Disconnect existing connection if any
    if (this.socket) {
      this.socket.disconnect();
    }

    this.socket = io(this.url, {
      auth: {
        token,
      },
      transports: ['websocket'],
      reconnection: true,
      reconnectionDelay: 1000,
      reconnectionDelayMax: 5000,
      reconnectionAttempts: this.maxReconnectAttempts,
      timeout: 20000,
      forceNew: false, // Reuse connection if possible
    });

    this.socket.on('connect', () => {
      console.log('WebSocket connected');
      this.reconnectAttempts = 0;
      // Re-register all event handlers after reconnection
      this.eventHandlers.forEach((handlers, event) => {
        handlers.forEach(handler => {
          this.socket?.on(event, handler);
        });
      });
    });

    this.socket.on('disconnect', (reason) => {
      console.log('WebSocket disconnected:', reason);
      if (reason === 'io server disconnect') {
        // Server disconnected, reconnect manually
        this.socket?.connect();
      }
    });

    this.socket.on('error', (error) => {
      console.error('WebSocket error:', error);
    });

    this.socket.on('reconnect_attempt', (attemptNumber) => {
      console.log(`WebSocket reconnection attempt ${attemptNumber}`);
      this.reconnectAttempts = attemptNumber;
    });

    this.socket.on('reconnect_failed', () => {
      console.error('WebSocket reconnection failed after all attempts');
    });
  }

  disconnect(): void {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
    }
  }

  on(event: string, callback: (...args: any[]) => void): void {
    // Store handler for reconnection
    if (!this.eventHandlers.has(event)) {
      this.eventHandlers.set(event, new Set());
    }
    this.eventHandlers.get(event)!.add(callback);
    
    if (this.socket) {
      this.socket.on(event, callback);
    }
  }

  off(event: string, callback?: (...args: any[]) => void): void {
    if (callback && this.eventHandlers.has(event)) {
      this.eventHandlers.get(event)!.delete(callback);
    }
    
    if (this.socket) {
      if (callback) {
        this.socket.off(event, callback);
      } else {
        // Remove all handlers for this event
        this.socket.removeAllListeners(event);
        this.eventHandlers.delete(event);
      }
    }
  }

  emit(event: string, data?: any): void {
    if (this.socket) {
      this.socket.emit(event, data);
    }
  }

  get isConnected(): boolean {
    return this.socket?.connected || false;
  }

  setToken(token: string): void {
    // Update auth token for reconnection
    if (this.socket) {
      this.socket.auth = { token };
    }
  }

  async reconnect(): Promise<void> {
    if (this.socket && !this.socket.connected) {
      await this.connect();
    }
  }
}


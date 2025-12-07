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

  constructor(url: string, authService: IAuthService) {
    this.url = url;
    this.authService = authService;
  }

  async connect(): Promise<void> {
    const token = await this.authService.getAccessToken();
    
    if (!token) {
      throw new Error('No access token available');
    }

    this.socket = io(this.url, {
      auth: {
        token,
      },
      transports: ['websocket'],
      reconnection: true,
      reconnectionDelay: 1000,
      reconnectionAttempts: 5,
    });

    this.socket.on('connect', () => {
      console.log('WebSocket connected');
    });

    this.socket.on('disconnect', () => {
      console.log('WebSocket disconnected');
    });

    this.socket.on('error', (error) => {
      console.error('WebSocket error:', error);
    });
  }

  disconnect(): void {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
    }
  }

  on(event: string, callback: (...args: any[]) => void): void {
    if (this.socket) {
      this.socket.on(event, callback);
    }
  }

  off(event: string, callback?: (...args: any[]) => void): void {
    if (this.socket) {
      this.socket.off(event, callback);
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
}


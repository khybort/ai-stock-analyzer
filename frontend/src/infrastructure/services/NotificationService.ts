/**
 * Notification Service
 * Clean Architecture - Infrastructure Layer
 * Centralized notification management
 */
import { toast } from 'react-hot-toast';

export enum NotificationType {
  SUCCESS = 'success',
  ERROR = 'error',
  INFO = 'info',
  WARNING = 'warning',
  LOADING = 'loading',
}

export interface NotificationOptions {
  duration?: number;
  action?: {
    label: string;
    onClick: () => void;
  };
}

class NotificationService {
  /**
   * Show success notification
   */
  success(message: string, options?: NotificationOptions): string {
    return toast.success(message, {
      duration: options?.duration || 4000,
      id: this.generateId(),
    });
  }

  /**
   * Show error notification
   */
  error(message: string, options?: NotificationOptions): string {
    return toast.error(message, {
      duration: options?.duration || 5000,
      id: this.generateId(),
    });
  }

  /**
   * Show info notification
   */
  info(message: string, options?: NotificationOptions): string {
    return toast(message, {
      icon: 'ℹ️',
      duration: options?.duration || 4000,
      id: this.generateId(),
    });
  }

  /**
   * Show warning notification
   */
  warning(message: string, options?: NotificationOptions): string {
    return toast(message, {
      icon: '⚠️',
      duration: options?.duration || 4000,
      id: this.generateId(),
    });
  }

  /**
   * Show loading notification
   */
  loading(message: string): string {
    return toast.loading(message, {
      id: this.generateId(),
    });
  }

  /**
   * Update existing notification
   */
  update(toastId: string, message: string, type: NotificationType): void {
    switch (type) {
      case NotificationType.SUCCESS:
        toast.success(message, { id: toastId });
        break;
      case NotificationType.ERROR:
        toast.error(message, { id: toastId });
        break;
      case NotificationType.INFO:
        toast(message, { id: toastId, icon: 'ℹ️' });
        break;
      case NotificationType.WARNING:
        toast(message, { id: toastId, icon: '⚠️' });
        break;
      default:
        toast(message, { id: toastId });
    }
  }

  /**
   * Dismiss notification
   */
  dismiss(toastId: string): void {
    toast.dismiss(toastId);
  }

  /**
   * Dismiss all notifications
   */
  dismissAll(): void {
    toast.dismiss();
  }

  /**
   * Generate unique ID for notification
   */
  private generateId(): string {
    return `notification-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  }
}

export const notificationService = new NotificationService();


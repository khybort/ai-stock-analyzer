/**
 * Widgets Management Page
 * Clean Architecture - Presentation Layer
 */
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { WidgetRepository } from '@/infrastructure/repositories/WidgetRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { Widget } from '@/domain/entities/Widget';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Button from '@/presentation/components/common/Button';
import { useAuthStore } from '@/application/stores/authStore';
import { notificationService } from '@/infrastructure/services/NotificationService';
import WidgetRenderer from '@/presentation/components/widgets/WidgetRenderer';
import EmptyState from '@/presentation/components/common/EmptyState';
import LoadingSpinner from '@/presentation/components/common/LoadingSpinner';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const widgetRepository = new WidgetRepository(apiClient);

export default function WidgetsPage() {
  useAuth('/login');
  const router = useRouter();
  const { user } = useAuthStore();
  const queryClient = useQueryClient();

  const { data: widgets, isLoading } = useQuery<Widget[]>({
    queryKey: ['widgets', 'user', user?.id],
    queryFn: () => widgetRepository.getByUserId(user?.id || 0),
    enabled: !!user?.id,
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => widgetRepository.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['widgets'] });
      notificationService.success('Widget deleted successfully');
    },
    onError: () => {
      notificationService.error('Failed to delete widget');
    },
  });


  if (isLoading) {
    return (
      <MainLayout>
        <div className="flex items-center justify-center min-h-screen">
          <LoadingSpinner size="lg" text="Loading widgets..." />
        </div>
      </MainLayout>
    );
  }

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Widgets</h1>
            <p className="mt-1 text-sm text-gray-500">Manage your dashboard widgets</p>
          </div>
          <Button onClick={() => router.push('/widgets/create')} variant="primary">
            Add Widget
          </Button>
        </div>

        {widgets && widgets.length > 0 ? (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {widgets.map((widget) => (
              <div key={widget.id} className="relative group">
                <div className="absolute top-2 right-2 z-10 opacity-0 group-hover:opacity-100 transition-opacity">
                  <Button
                    onClick={() => {
                      if (confirm('Are you sure you want to delete this widget?')) {
                        deleteMutation.mutate(widget.id);
                      }
                    }}
                    variant="danger"
                    size="sm"
                  >
                    Delete
                  </Button>
                </div>
                <WidgetRenderer widget={widget} />
              </div>
            ))}
          </div>
        ) : (
          <EmptyState
            title="No widgets yet"
            description="Create your first widget to customize your dashboard"
            actionLabel="Add Widget"
            onAction={() => router.push('/widgets/create')}
          />
        )}
      </div>
    </MainLayout>
  );
}


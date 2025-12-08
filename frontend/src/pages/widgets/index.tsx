/**
 * Widgets Management Page - Optimized
 * Clean Architecture - Presentation Layer
 */
import { memo } from 'react';
import { useRouter } from 'next/router';
import dynamic from 'next/dynamic';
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
import { SkeletonCard } from '@/presentation/components/common/Skeleton';

// Lazy load widget renderer
const WidgetRenderer = dynamic(
  () => import('@/presentation/components/widgets/WidgetRenderer'),
  { 
    loading: () => <SkeletonCard />,
    ssr: false 
  }
);

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const widgetRepository = new WidgetRepository(apiClient);

// Widget Card Skeleton
const WidgetCardSkeleton = () => (
  <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-6">
    <div className="flex items-center justify-between mb-4">
      <div className="h-5 w-24 bg-gray-200 rounded animate-pulse" />
      <div className="h-6 w-16 bg-gray-200 rounded animate-pulse" />
    </div>
    <div className="space-y-3">
      <div className="h-20 w-full bg-gray-200 rounded animate-pulse" />
      <div className="h-4 w-3/4 bg-gray-200 rounded animate-pulse" />
    </div>
  </div>
);

// Memoized Widget Card Wrapper
const WidgetCardWrapper = memo(({ 
  widget, 
  onDelete,
  isDeleting,
}: { 
  widget: Widget; 
  onDelete: () => void;
  isDeleting: boolean;
}) => (
  <div className="relative group">
    <div className="absolute top-2 right-2 z-10 opacity-0 group-hover:opacity-100 transition-opacity">
      <Button
        onClick={(e) => {
          e.stopPropagation();
          onDelete();
        }}
        variant="danger"
        size="sm"
        disabled={isDeleting}
      >
        {isDeleting ? '...' : '🗑'}
      </Button>
    </div>
    <WidgetRenderer widget={widget} />
  </div>
));
WidgetCardWrapper.displayName = 'WidgetCardWrapper';

export default function WidgetsPage() {
  useAuth('/login');
  const router = useRouter();
  const { user } = useAuthStore();
  const queryClient = useQueryClient();

  const { data: widgets, isLoading } = useQuery<Widget[]>({
    queryKey: ['widgets', 'user', user?.id],
    queryFn: () => widgetRepository.getByUserId(user?.id || 0),
    enabled: !!user?.id,
    staleTime: 30000,
    gcTime: 300000,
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

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0">
        {/* Header */}
        <div className="mb-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Widgets</h1>
            <p className="mt-1 text-sm text-gray-500">Manage your dashboard widgets</p>
          </div>
          <Button onClick={() => router.push('/widgets/create')} variant="primary">
            + Add Widget
          </Button>
        </div>

        {/* Loading State */}
        {isLoading && (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((i) => (
              <WidgetCardSkeleton key={i} />
            ))}
          </div>
        )}

        {/* Widget Cards */}
        {!isLoading && widgets && widgets.length > 0 && (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {widgets.map((widget) => (
              <WidgetCardWrapper
                key={widget.id}
                widget={widget}
                onDelete={() => {
                  if (confirm('Are you sure you want to delete this widget?')) {
                    deleteMutation.mutate(widget.id);
                  }
                }}
                isDeleting={deleteMutation.isPending}
              />
            ))}
          </div>
        )}

        {/* Empty State */}
        {!isLoading && (!widgets || widgets.length === 0) && (
          <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-12 text-center">
            <div className="text-4xl mb-4">📊</div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No Widgets Yet</h3>
            <p className="text-gray-500 mb-6">
              Create widgets to display stock prices, analyses, and recommendations on your dashboard.
            </p>
            <Button onClick={() => router.push('/widgets/create')} variant="primary">
              Create Your First Widget
            </Button>
          </div>
        )}
      </div>
    </MainLayout>
  );
}

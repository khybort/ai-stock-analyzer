/**
 * Schedules List Page - Optimized with Skeleton Loading
 * Clean Architecture - Presentation Layer
 */
import { memo } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { ScheduleRepository } from '@/infrastructure/repositories/ScheduleRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { Schedule, ScheduleFrequency } from '@/domain/entities/Schedule';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Button from '@/presentation/components/common/Button';
import { useAuthStore } from '@/application/stores/authStore';
import { notificationService } from '@/infrastructure/services/NotificationService';
import { SkeletonCard } from '@/presentation/components/common/Skeleton';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const scheduleRepository = new ScheduleRepository(apiClient);

const frequencyLabels: Record<string, string> = {
  hourly: 'Hourly',
  daily: 'Daily',
  weekly: 'Weekly',
  monthly: 'Monthly',
};

// Memoized Schedule Card
const ScheduleCard = memo(({
  schedule,
  onView,
  onToggle,
  onDelete,
  isToggling,
}: {
  schedule: Schedule;
  onView: () => void;
  onToggle: () => void;
  onDelete: () => void;
  isToggling: boolean;
}) => (
  <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-6 hover:shadow-md transition-shadow">
    <div className="flex items-start justify-between mb-4">
      <div>
        <h3 className="text-lg font-semibold text-gray-900">Schedule #{schedule.id}</h3>
        <p className="text-sm text-gray-500">Stock ID: {schedule.stockId}</p>
      </div>
      <span
        className={`px-2.5 py-1 text-xs font-semibold rounded-full ${
          schedule.isActive
            ? 'bg-emerald-100 text-emerald-800'
            : 'bg-gray-100 text-gray-800'
        }`}
      >
        {schedule.isActive ? '🟢 Active' : '⚪ Inactive'}
      </span>
    </div>

    <div className="space-y-2 mb-4">
      <div className="flex justify-between text-sm">
        <span className="text-gray-500">Frequency:</span>
        <span className="font-medium text-gray-900">
          {frequencyLabels[schedule.frequency] || schedule.frequency}
        </span>
      </div>
      <div className="flex justify-between text-sm">
        <span className="text-gray-500">Analysis Type:</span>
        <span className="px-2 py-0.5 bg-indigo-100 text-indigo-800 text-xs font-medium rounded-full capitalize">
          {schedule.analysisType}
        </span>
      </div>
      {schedule.nextRunAt && (
        <div className="flex justify-between text-sm">
          <span className="text-gray-500">Next Run:</span>
          <span className="font-medium text-gray-900">
            {new Date(schedule.nextRunAt).toLocaleDateString()}
          </span>
        </div>
      )}
    </div>

    <div className="flex space-x-2 pt-4 border-t border-gray-100">
      <Button onClick={onView} variant="secondary" size="sm" className="flex-1">
        View
      </Button>
      <Button
        onClick={onToggle}
        variant={schedule.isActive ? 'secondary' : 'success'}
        size="sm"
        className="flex-1"
        disabled={isToggling}
      >
        {isToggling ? '...' : schedule.isActive ? 'Pause' : 'Start'}
      </Button>
      <Button onClick={onDelete} variant="danger" size="sm">
        🗑
      </Button>
    </div>
  </div>
));
ScheduleCard.displayName = 'ScheduleCard';

// Schedule Card Skeleton
const ScheduleCardSkeleton = () => (
  <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-6">
    <div className="flex items-start justify-between mb-4">
      <div className="space-y-2">
        <div className="h-5 w-32 bg-gray-200 rounded animate-pulse" />
        <div className="h-4 w-20 bg-gray-200 rounded animate-pulse" />
      </div>
      <div className="h-6 w-16 bg-gray-200 rounded-full animate-pulse" />
    </div>
    <div className="space-y-2 mb-4">
      {[1, 2, 3].map((i) => (
        <div key={i} className="flex justify-between">
          <div className="h-4 w-24 bg-gray-200 rounded animate-pulse" />
          <div className="h-4 w-16 bg-gray-200 rounded animate-pulse" />
        </div>
      ))}
    </div>
    <div className="flex space-x-2 pt-4 border-t border-gray-100">
      <div className="h-8 flex-1 bg-gray-200 rounded animate-pulse" />
      <div className="h-8 flex-1 bg-gray-200 rounded animate-pulse" />
      <div className="h-8 w-10 bg-gray-200 rounded animate-pulse" />
    </div>
  </div>
);

export default function SchedulesPage() {
  useAuth('/login');
  const router = useRouter();
  const { user } = useAuthStore();
  const queryClient = useQueryClient();

  const { data: schedules, isLoading } = useQuery<Schedule[]>({
    queryKey: ['schedules', 'user', user?.id],
    queryFn: () => scheduleRepository.getByUserId(user?.id || 0),
    enabled: !!user?.id,
    staleTime: 30000,
    gcTime: 300000,
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => scheduleRepository.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['schedules'] });
      notificationService.success('Schedule deleted successfully');
    },
    onError: () => {
      notificationService.error('Failed to delete schedule');
    },
  });

  const toggleActiveMutation = useMutation({
    mutationFn: ({ id, isActive }: { id: number; isActive: boolean }) =>
      scheduleRepository.update(id, { isActive }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['schedules'] });
      notificationService.success('Schedule updated');
    },
    onError: () => {
      notificationService.error('Failed to update schedule');
    },
  });

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0">
        {/* Header */}
        <div className="mb-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Schedules</h1>
            <p className="mt-1 text-sm text-gray-500">Manage your automated stock analyses</p>
          </div>
          <Button onClick={() => router.push('/schedules/create')} variant="primary">
            + New Schedule
          </Button>
        </div>

        {/* Loading State */}
        {isLoading && (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((i) => (
              <ScheduleCardSkeleton key={i} />
            ))}
          </div>
        )}

        {/* Schedule Cards */}
        {!isLoading && schedules && schedules.length > 0 && (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {schedules.map((schedule) => (
              <ScheduleCard
                key={schedule.id}
                schedule={schedule}
                onView={() => router.push(`/schedules/${schedule.id}`)}
                onToggle={() =>
                  toggleActiveMutation.mutate({ id: schedule.id, isActive: !schedule.isActive })
                }
                onDelete={() => {
                  if (confirm('Are you sure you want to delete this schedule?')) {
                    deleteMutation.mutate(schedule.id);
                  }
                }}
                isToggling={toggleActiveMutation.isPending}
              />
            ))}
          </div>
        )}

        {/* Empty State */}
        {!isLoading && (!schedules || schedules.length === 0) && (
          <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-12 text-center">
            <div className="text-4xl mb-4">📅</div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No Schedules Yet</h3>
            <p className="text-gray-500 mb-6">
              Create automated schedules to run analyses on your favorite stocks regularly.
            </p>
            <Button onClick={() => router.push('/schedules/create')} variant="primary">
              Create Your First Schedule
            </Button>
          </div>
        )}
      </div>
    </MainLayout>
  );
}

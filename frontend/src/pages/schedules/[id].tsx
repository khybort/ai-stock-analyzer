/**
 * Schedule Detail Page
 * Clean Architecture - Presentation Layer
 */
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { ScheduleRepository } from '@/infrastructure/repositories/ScheduleRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { Schedule, ScheduleFrequency } from '@/domain/entities/Schedule';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Button from '@/presentation/components/common/Button';
import { notificationService } from '@/infrastructure/services/NotificationService';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const scheduleRepository = new ScheduleRepository(apiClient);

export default function ScheduleDetailPage() {
  useAuth('/login');
  const router = useRouter();
  const { id } = router.query;
  const queryClient = useQueryClient();

  const { data: schedule, isLoading } = useQuery<Schedule>({
    queryKey: ['schedule', id],
    queryFn: () => scheduleRepository.getById(Number(id)),
    enabled: !!id,
  });

  const toggleActiveMutation = useMutation({
    mutationFn: (isActive: boolean) => scheduleRepository.update(Number(id), { isActive }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['schedule', id] });
      queryClient.invalidateQueries({ queryKey: ['schedules'] });
      notificationService.success('Schedule updated');
    },
    onError: () => {
      notificationService.error('Failed to update schedule');
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => scheduleRepository.delete(Number(id)),
    onSuccess: () => {
      notificationService.success('Schedule deleted');
      router.push('/schedules');
    },
    onError: () => {
      notificationService.error('Failed to delete schedule');
    },
  });

  if (isLoading) {
    return (
      <MainLayout>
        <div className="flex items-center justify-center min-h-screen">
          <div className="text-center">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
            <p className="mt-4 text-gray-500">Loading schedule...</p>
          </div>
        </div>
      </MainLayout>
    );
  }

  if (!schedule) {
    return (
      <MainLayout>
        <div className="text-center py-12">
          <p className="text-gray-500">Schedule not found</p>
          <Button onClick={() => router.push('/schedules')} className="mt-4">
            Back to Schedules
          </Button>
        </div>
      </MainLayout>
    );
  }

  const getFrequencyLabel = (frequency: ScheduleFrequency) => {
    const labels = {
      [ScheduleFrequency.HOURLY]: 'Hourly',
      [ScheduleFrequency.DAILY]: 'Daily',
      [ScheduleFrequency.WEEKLY]: 'Weekly',
      [ScheduleFrequency.MONTHLY]: 'Monthly',
    };
    return labels[frequency] || frequency;
  };

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0 max-w-4xl mx-auto">
        <div className="mb-6">
          <Button onClick={() => router.push('/schedules')} variant="secondary" size="sm" className="mb-4">
            ← Back to Schedules
          </Button>
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Schedule #{schedule.id}</h1>
              <p className="mt-1 text-sm text-gray-500">
                Created {new Date(schedule.createdAt).toLocaleString()}
              </p>
            </div>
            <span
              className={`px-3 py-1 rounded-full text-sm font-semibold ${
                schedule.isActive
                  ? 'bg-success-100 text-success-800'
                  : 'bg-gray-100 text-gray-800'
              }`}
            >
              {schedule.isActive ? 'Active' : 'Inactive'}
            </span>
          </div>
        </div>

        {/* Schedule Details */}
        <div className="bg-white shadow rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Schedule Details</h2>
          <dl className="grid grid-cols-2 gap-4">
            <div>
              <dt className="text-sm text-gray-500">Stock ID</dt>
              <dd className="text-sm font-medium text-gray-900">{schedule.stockId}</dd>
            </div>
            <div>
              <dt className="text-sm text-gray-500">Analysis Type</dt>
              <dd className="text-sm font-medium text-gray-900 capitalize">{schedule.analysisType}</dd>
            </div>
            <div>
              <dt className="text-sm text-gray-500">Frequency</dt>
              <dd className="text-sm font-medium text-gray-900">{getFrequencyLabel(schedule.frequency)}</dd>
            </div>
            <div>
              <dt className="text-sm text-gray-500">Status</dt>
              <dd className="text-sm font-medium text-gray-900">
                {schedule.isActive ? 'Active' : 'Inactive'}
              </dd>
            </div>
            {schedule.nextRunAt && (
              <div>
                <dt className="text-sm text-gray-500">Next Run</dt>
                <dd className="text-sm font-medium text-gray-900">
                  {new Date(schedule.nextRunAt).toLocaleString()}
                </dd>
              </div>
            )}
            {schedule.lastRunAt && (
              <div>
                <dt className="text-sm text-gray-500">Last Run</dt>
                <dd className="text-sm font-medium text-gray-900">
                  {new Date(schedule.lastRunAt).toLocaleString()}
                </dd>
              </div>
            )}
          </dl>
        </div>

        {/* Actions */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Actions</h2>
          <div className="flex space-x-4">
            <Button
              onClick={() => toggleActiveMutation.mutate(!schedule.isActive)}
              variant={schedule.isActive ? 'secondary' : 'success'}
              isLoading={toggleActiveMutation.isPending}
            >
              {schedule.isActive ? 'Deactivate' : 'Activate'}
            </Button>
            <Button
              onClick={() => router.push(`/schedules/${schedule.id}/edit`)}
              variant="secondary"
            >
              Edit
            </Button>
            <Button
              onClick={() => {
                if (confirm('Are you sure you want to delete this schedule?')) {
                  deleteMutation.mutate();
                }
              }}
              variant="danger"
              isLoading={deleteMutation.isPending}
            >
              Delete
            </Button>
          </div>
        </div>
      </div>
    </MainLayout>
  );
}


/**
 * Schedules List Page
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
import { useAuthStore } from '@/application/stores/authStore';
import { notificationService } from '@/infrastructure/services/NotificationService';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const scheduleRepository = new ScheduleRepository(apiClient);

export default function SchedulesPage() {
  useAuth('/login');
  const router = useRouter();
  const { user } = useAuthStore();
  const queryClient = useQueryClient();

  const { data: schedules, isLoading } = useQuery<Schedule[]>({
    queryKey: ['schedules', 'user', user?.id],
    queryFn: () => scheduleRepository.getByUserId(user?.id || 0),
    enabled: !!user?.id,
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
      <div className="px-4 py-6 sm:px-0">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Schedules</h1>
            <p className="mt-1 text-sm text-gray-500">Manage your automated stock analyses</p>
          </div>
          <Button onClick={() => router.push('/schedules/create')} variant="primary">
            Create Schedule
          </Button>
        </div>

        {isLoading ? (
          <div className="text-center py-12">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
            <p className="mt-4 text-gray-500">Loading schedules...</p>
          </div>
        ) : schedules && schedules.length > 0 ? (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {schedules.map((schedule) => (
              <div key={schedule.id} className="bg-white shadow rounded-lg p-6">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="text-lg font-semibold text-gray-900">Schedule #{schedule.id}</h3>
                    <p className="text-sm text-gray-500">Stock ID: {schedule.stockId}</p>
                  </div>
                  <span
                    className={`px-2 py-1 text-xs font-semibold rounded ${
                      schedule.isActive
                        ? 'bg-success-100 text-success-800'
                        : 'bg-gray-100 text-gray-800'
                    }`}
                  >
                    {schedule.isActive ? 'Active' : 'Inactive'}
                  </span>
                </div>

                <div className="space-y-2 mb-4">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-500">Frequency:</span>
                    <span className="font-medium text-gray-900">{getFrequencyLabel(schedule.frequency)}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-500">Analysis Type:</span>
                    <span className="font-medium text-gray-900 capitalize">{schedule.analysisType}</span>
                  </div>
                  {schedule.nextRunAt && (
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-500">Next Run:</span>
                      <span className="font-medium text-gray-900">
                        {new Date(schedule.nextRunAt).toLocaleString()}
                      </span>
                    </div>
                  )}
                  {schedule.lastRunAt && (
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-500">Last Run:</span>
                      <span className="font-medium text-gray-900">
                        {new Date(schedule.lastRunAt).toLocaleString()}
                      </span>
                    </div>
                  )}
                </div>

                <div className="flex space-x-2 pt-4 border-t">
                  <Button
                    onClick={() => router.push(`/schedules/${schedule.id}`)}
                    variant="secondary"
                    size="sm"
                    className="flex-1"
                  >
                    View
                  </Button>
                  <Button
                    onClick={() =>
                      toggleActiveMutation.mutate({ id: schedule.id, isActive: !schedule.isActive })
                    }
                    variant={schedule.isActive ? 'secondary' : 'success'}
                    size="sm"
                    className="flex-1"
                  >
                    {schedule.isActive ? 'Deactivate' : 'Activate'}
                  </Button>
                  <Button
                    onClick={() => {
                      if (confirm('Are you sure you want to delete this schedule?')) {
                        deleteMutation.mutate(schedule.id);
                      }
                    }}
                    variant="danger"
                    size="sm"
                  >
                    Delete
                  </Button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="bg-white shadow rounded-lg p-12 text-center">
            <p className="text-gray-500 mb-4">No schedules found.</p>
            <Button onClick={() => router.push('/schedules/create')} variant="primary">
              Create Your First Schedule
            </Button>
          </div>
        )}
      </div>
    </MainLayout>
  );
}


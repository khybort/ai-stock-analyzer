/**
 * Create Schedule Page
 * Clean Architecture - Presentation Layer
 */
import { useState, FormEvent, useEffect } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { ScheduleRepository } from '@/infrastructure/repositories/ScheduleRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { ScheduleFrequency, AnalysisType } from '@/domain/entities/Schedule';
import { useMutation } from '@tanstack/react-query';
import Button from '@/presentation/components/common/Button';
import Input from '@/presentation/components/common/Input';
import { toast } from 'react-hot-toast';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const scheduleRepository = new ScheduleRepository(apiClient);

export default function CreateSchedulePage() {
  useAuth('/login');
  const router = useRouter();

  const [stockId, setStockId] = useState<number | null>(null);
  const [stockSymbol, setStockSymbol] = useState('');
  const [analysisType, setAnalysisType] = useState<string>(AnalysisType.COMPREHENSIVE);
  const [frequency, setFrequency] = useState<ScheduleFrequency>(ScheduleFrequency.DAILY);
  const [isActive, setIsActive] = useState(true);
  const [scheduleTime, setScheduleTime] = useState('09:00');
  const [dayOfWeek, setDayOfWeek] = useState<number>(1);
  const [dayOfMonth, setDayOfMonth] = useState<number>(1);

  // Fetch stock by symbol
  useEffect(() => {
    if (stockSymbol.trim().length > 0) {
      apiClient.instance
        .get(`/stocks/${stockSymbol.toUpperCase()}`)
        .then((response) => {
          setStockId(response.data.id);
          toast.success('Stock found!');
        })
        .catch(() => {
          setStockId(null);
          toast.error('Stock not found');
        });
    }
  }, [stockSymbol]);

  const createMutation = useMutation({
    mutationFn: (data: any) => scheduleRepository.create(data),
    onSuccess: () => {
      toast.success('Schedule created successfully!');
      router.push('/schedules');
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Failed to create schedule');
    },
  });

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    if (!stockId) {
      toast.error('Please enter a valid stock symbol');
      return;
    }

    const config: any = {};
    if (frequency === ScheduleFrequency.DAILY || frequency === ScheduleFrequency.WEEKLY) {
      config.time = scheduleTime;
    }
    if (frequency === ScheduleFrequency.WEEKLY) {
      config.dayOfWeek = dayOfWeek;
    }
    if (frequency === ScheduleFrequency.MONTHLY) {
      config.dayOfMonth = dayOfMonth;
      config.time = scheduleTime;
    }

    createMutation.mutate({
      stockId,
      analysisType,
      frequency,
      isActive,
      config: Object.keys(config).length > 0 ? config : undefined,
    });
  };

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0 max-w-4xl mx-auto">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-900">Create Schedule</h1>
          <p className="mt-1 text-sm text-gray-500">Set up automated stock analysis</p>
        </div>

        <form onSubmit={handleSubmit} className="bg-white shadow rounded-lg p-6 space-y-6">
          {/* Stock Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Stock Symbol</label>
            <Input
              type="text"
              placeholder="Enter stock symbol (e.g., AAPL)"
              value={stockSymbol}
              onChange={(e) => setStockSymbol(e.target.value.toUpperCase())}
              required
            />
            {stockId && <p className="mt-1 text-sm text-success-600">Stock found! (ID: {stockId})</p>}
          </div>

          {/* Analysis Type */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Analysis Type</label>
            <select
              value={analysisType}
              onChange={(e) => setAnalysisType(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
            >
              <option value={AnalysisType.TECHNICAL}>Technical Analysis</option>
              <option value={AnalysisType.FUNDAMENTAL}>Fundamental Analysis</option>
              <option value={AnalysisType.SENTIMENT}>Sentiment Analysis</option>
              <option value={AnalysisType.COMPREHENSIVE}>Comprehensive Analysis</option>
            </select>
          </div>

          {/* Frequency */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Frequency</label>
            <select
              value={frequency}
              onChange={(e) => setFrequency(e.target.value as ScheduleFrequency)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
            >
              <option value={ScheduleFrequency.HOURLY}>Hourly</option>
              <option value={ScheduleFrequency.DAILY}>Daily</option>
              <option value={ScheduleFrequency.WEEKLY}>Weekly</option>
              <option value={ScheduleFrequency.MONTHLY}>Monthly</option>
            </select>
          </div>

          {/* Schedule Time */}
          {(frequency === ScheduleFrequency.DAILY ||
            frequency === ScheduleFrequency.WEEKLY ||
            frequency === ScheduleFrequency.MONTHLY) && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Time</label>
              <Input
                type="time"
                value={scheduleTime}
                onChange={(e) => setScheduleTime(e.target.value)}
                required
              />
            </div>
          )}

          {/* Day of Week (Weekly) */}
          {frequency === ScheduleFrequency.WEEKLY && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Day of Week</label>
              <select
                value={dayOfWeek}
                onChange={(e) => setDayOfWeek(Number(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
              >
                <option value={0}>Sunday</option>
                <option value={1}>Monday</option>
                <option value={2}>Tuesday</option>
                <option value={3}>Wednesday</option>
                <option value={4}>Thursday</option>
                <option value={5}>Friday</option>
                <option value={6}>Saturday</option>
              </select>
            </div>
          )}

          {/* Day of Month (Monthly) */}
          {frequency === ScheduleFrequency.MONTHLY && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Day of Month</label>
              <Input
                type="number"
                min="1"
                max="31"
                value={dayOfMonth}
                onChange={(e) => setDayOfMonth(Number(e.target.value))}
                required
              />
            </div>
          )}

          {/* Active Status */}
          <div className="flex items-center">
            <input
              id="isActive"
              type="checkbox"
              checked={isActive}
              onChange={(e) => setIsActive(e.target.checked)}
              className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
            />
            <label htmlFor="isActive" className="ml-2 block text-sm text-gray-900">
              Activate schedule immediately
            </label>
          </div>

          {/* Submit Button */}
          <div className="flex justify-end space-x-4">
            <Button
              type="button"
              variant="secondary"
              onClick={() => router.back()}
              disabled={createMutation.isPending}
            >
              Cancel
            </Button>
            <Button type="submit" isLoading={createMutation.isPending} disabled={!stockId}>
              Create Schedule
            </Button>
          </div>
        </form>
      </div>
    </MainLayout>
  );
}


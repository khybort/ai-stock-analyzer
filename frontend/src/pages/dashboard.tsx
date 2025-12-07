/**
 * Dashboard Page
 * Clean Architecture - Presentation Layer
 */
import { useEffect } from 'react';
import { useRouter } from 'next/router';
import Link from 'next/link';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuthStore } from '@/application/stores/authStore';
import { WidgetRepository } from '@/infrastructure/repositories/WidgetRepository';
import { DashboardRepository, DashboardSummary, DashboardStats } from '@/infrastructure/repositories/DashboardRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { Widget } from '@/domain/entities/Widget';
import { useQuery } from '@tanstack/react-query';
import WidgetRenderer from '@/presentation/components/widgets/WidgetRenderer';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const widgetRepository = new WidgetRepository(apiClient);
const dashboardRepository = new DashboardRepository(apiClient);

export default function DashboardPage() {
  const router = useRouter();
  const { isAuthenticated, refreshUser, user } = useAuthStore();

  const { data: widgets } = useQuery<Widget[]>({
    queryKey: ['widgets', 'user', user?.id],
    queryFn: () => widgetRepository.getByUserId(user?.id || 0),
    enabled: !!user?.id,
  });

  const { data: dashboardSummary, isLoading: summaryLoading } = useQuery<DashboardSummary>({
    queryKey: ['dashboard', 'summary', user?.id],
    queryFn: () => dashboardRepository.getSummary(),
    enabled: !!user?.id,
    refetchInterval: 30000, // Refetch every 30 seconds
  });

  const { data: dashboardStats, isLoading: statsLoading } = useQuery<DashboardStats>({
    queryKey: ['dashboard', 'stats', user?.id],
    queryFn: () => dashboardRepository.getStats(),
    enabled: !!user?.id,
    refetchInterval: 30000, // Refetch every 30 seconds
  });

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login');
      return;
    }

    // Refresh user data
    refreshUser();
  }, [isAuthenticated, router, refreshUser]);

  if (!isAuthenticated) {
    return null;
  }

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
          <p className="mt-1 text-sm text-gray-500">Welcome back, {user?.email}</p>
        </div>

        {/* Dashboard Stats Cards */}
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          <div className="bg-white overflow-hidden shadow rounded-lg">
            <div className="p-5">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-primary-500 rounded-md flex items-center justify-center">
                    <span className="text-white text-sm font-bold">S</span>
                  </div>
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">Stocks Tracked</dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {summaryLoading ? '...' : dashboardSummary?.total_watched_stocks || 0}
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white overflow-hidden shadow rounded-lg">
            <div className="p-5">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-success-500 rounded-md flex items-center justify-center">
                    <span className="text-white text-sm font-bold">A</span>
                  </div>
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">Total Analyses</dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {summaryLoading ? '...' : dashboardSummary?.total_analyses || 0}
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white overflow-hidden shadow rounded-lg">
            <div className="p-5">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-yellow-500 rounded-md flex items-center justify-center">
                    <span className="text-white text-sm font-bold">P</span>
                  </div>
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">Pending</dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {summaryLoading ? '...' : dashboardSummary?.pending_analyses || 0}
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white overflow-hidden shadow rounded-lg">
            <div className="p-5">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-purple-500 rounded-md flex items-center justify-center">
                    <span className="text-white text-sm font-bold">R</span>
                  </div>
                </div>
                <div className="ml-5 w-0 flex-1">
                  <dl>
                    <dt className="text-sm font-medium text-gray-500 truncate">Active Schedules</dt>
                    <dd className="text-lg font-medium text-gray-900">
                      {summaryLoading ? '...' : dashboardSummary?.active_schedules || 0}
                    </dd>
                  </dl>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Widgets Grid */}
        {widgets && widgets.length > 0 && (
          <div className="mt-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Widgets</h2>
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {widgets.map((widget) => (
                <WidgetRenderer key={widget.id} widget={widget} />
              ))}
            </div>
          </div>
        )}

        {/* Top Recommendations */}
        {dashboardSummary?.latest_recommendations && dashboardSummary.latest_recommendations.length > 0 && (
          <div className="mt-6 bg-white shadow rounded-lg p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Top Recommendations</h2>
            <div className="space-y-4">
              {dashboardSummary.latest_recommendations.map((rec) => (
                <div key={rec.id} className="border-b pb-4 last:border-b-0">
                  <div className="flex items-center justify-between">
                    <div className="flex-1">
                      <div className="flex items-center space-x-2">
                        <span
                          className={`px-3 py-1 rounded-full text-sm font-semibold ${
                            rec.recommendation_type === 'buy' || rec.recommendation_type === 'strong_buy'
                              ? 'bg-success-100 text-success-800'
                              : rec.recommendation_type === 'sell' || rec.recommendation_type === 'strong_sell'
                              ? 'bg-danger-100 text-danger-800'
                              : 'bg-yellow-100 text-yellow-800'
                          }`}
                        >
                          {rec.recommendation_type.replace('_', ' ').toUpperCase()}
                        </span>
                        <span className="text-lg font-bold text-gray-900">Score: {rec.score.toFixed(1)}</span>
                      </div>
                      <p className="text-sm text-gray-600 mt-2">{rec.reasoning}</p>
                      <p className="text-xs text-gray-500 mt-1">
                        Confidence: {(rec.confidence * 100).toFixed(1)}% •{' '}
                        {new Date(rec.created_at).toLocaleString()}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Recent Activity */}
        {dashboardStats?.recent_activity && dashboardStats.recent_activity.length > 0 && (
          <div className="mt-6 bg-white shadow rounded-lg p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Recent Activity</h2>
            <div className="space-y-3">
              {dashboardStats.recent_activity.map((activity) => (
                <div key={activity.id} className="flex items-center justify-between py-2 border-b last:border-b-0">
                  <div>
                    <span className="text-sm font-medium text-gray-900">
                      {activity.type === 'analysis' ? 'Analysis' : 'Activity'}
                    </span>
                    <span className="text-sm text-gray-500 ml-2">Status: {activity.status}</span>
                  </div>
                  <span className="text-xs text-gray-500">{new Date(activity.created_at).toLocaleString()}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {(!dashboardStats?.recent_activity || dashboardStats.recent_activity.length === 0) &&
          (!dashboardSummary?.latest_recommendations || dashboardSummary.latest_recommendations.length === 0) && (
            <div className="mt-6 bg-white shadow rounded-lg p-6">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">Get Started</h2>
              <p className="text-gray-500 mb-4">No activity yet. Start by searching for a stock!</p>
              <Link
                href="/stocks"
                className="inline-block px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
              >
                Search Stocks
              </Link>
            </div>
          )}
      </div>
    </MainLayout>
  );
}


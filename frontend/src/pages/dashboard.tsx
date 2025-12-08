/**
 * Dashboard Page - Optimized with Skeleton Loading
 * Clean Architecture - Presentation Layer
 */
import { useEffect, Suspense, lazy, memo } from 'react';
import { useRouter } from 'next/router';
import Link from 'next/link';
import dynamic from 'next/dynamic';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuthStore } from '@/application/stores/authStore';
import { WidgetRepository } from '@/infrastructure/repositories/WidgetRepository';
import { DashboardRepository, DashboardSummary, DashboardStats } from '@/infrastructure/repositories/DashboardRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { Widget } from '@/domain/entities/Widget';
import { useQuery } from '@tanstack/react-query';
import { 
  SkeletonStatsCard, 
  SkeletonCard, 
  SkeletonList,
  Skeleton 
} from '@/presentation/components/common/Skeleton';

// Lazy load heavy components
const WidgetRenderer = dynamic(
  () => import('@/presentation/components/widgets/WidgetRenderer'),
  { 
    loading: () => <SkeletonCard />,
    ssr: false 
  }
);

// Initialize services once
const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const widgetRepository = new WidgetRepository(apiClient);
const dashboardRepository = new DashboardRepository(apiClient);

// Memoized Stats Card Component
const StatsCard = memo(({ 
  icon, 
  label, 
  value, 
  color,
  isLoading 
}: { 
  icon: string; 
  label: string; 
  value: number | string; 
  color: string;
  isLoading?: boolean;
}) => {
  if (isLoading) {
    return <SkeletonStatsCard />;
  }
  
  return (
    <div className="bg-white overflow-hidden shadow-sm rounded-xl border border-gray-100 hover:shadow-md transition-shadow duration-200">
      <div className="p-5">
        <div className="flex items-center">
          <div className="flex-shrink-0">
            <div className={`w-10 h-10 ${color} rounded-lg flex items-center justify-center shadow-sm`}>
              <span className="text-white text-sm font-bold">{icon}</span>
            </div>
          </div>
          <div className="ml-4 w-0 flex-1">
            <dl>
              <dt className="text-sm font-medium text-gray-500 truncate">{label}</dt>
              <dd className="text-2xl font-semibold text-gray-900">{value}</dd>
            </dl>
          </div>
        </div>
      </div>
    </div>
  );
});
StatsCard.displayName = 'StatsCard';

// Memoized Recommendation Card
const RecommendationCard = memo(({ rec }: { rec: any }) => (
  <div className="border-b border-gray-100 pb-4 last:border-b-0 last:pb-0">
    <div className="flex items-center justify-between">
      <div className="flex-1">
        <div className="flex items-center space-x-3">
          <span
            className={`px-3 py-1 rounded-full text-sm font-semibold ${
              rec.recommendation_type === 'buy' || rec.recommendation_type === 'strong_buy'
                ? 'bg-emerald-100 text-emerald-800'
                : rec.recommendation_type === 'sell' || rec.recommendation_type === 'strong_sell'
                ? 'bg-red-100 text-red-800'
                : 'bg-amber-100 text-amber-800'
            }`}
          >
            {rec.recommendation_type.replace('_', ' ').toUpperCase()}
          </span>
          <span className="text-lg font-bold text-gray-900">
            Score: {typeof rec.score === 'number' ? rec.score.toFixed(1) : rec.score}
          </span>
        </div>
        <p className="text-sm text-gray-600 mt-2 line-clamp-2">{rec.reasoning}</p>
        <p className="text-xs text-gray-400 mt-1">
          Confidence: {(rec.confidence * 100).toFixed(1)}% • {new Date(rec.created_at).toLocaleDateString()}
        </p>
      </div>
    </div>
  </div>
));
RecommendationCard.displayName = 'RecommendationCard';

// Loading skeleton for recommendations
const RecommendationsSkeleton = () => (
  <div className="space-y-4">
    {[1, 2, 3].map((i) => (
      <div key={i} className="border-b border-gray-100 pb-4">
        <div className="flex items-center space-x-3 mb-2">
          <Skeleton className="h-6 w-20 rounded-full" />
          <Skeleton className="h-6 w-24" />
        </div>
        <Skeleton className="h-4 w-full mb-1" />
        <Skeleton className="h-4 w-3/4 mb-2" />
        <Skeleton className="h-3 w-40" />
      </div>
    ))}
  </div>
);

// Activity skeleton
const ActivitySkeleton = () => (
  <div className="space-y-3">
    {[1, 2, 3, 4].map((i) => (
      <div key={i} className="flex items-center justify-between py-2 border-b border-gray-100">
        <div className="flex items-center space-x-2">
          <Skeleton className="h-4 w-20" />
          <Skeleton className="h-4 w-16" />
        </div>
        <Skeleton className="h-3 w-24" />
      </div>
    ))}
  </div>
);

export default function DashboardPage() {
  const router = useRouter();
  const { isAuthenticated, refreshUser, user } = useAuthStore();

  // Fetch widgets with optimized settings
  const { data: widgets, isLoading: widgetsLoading } = useQuery<Widget[]>({
    queryKey: ['widgets', 'user', user?.id],
    queryFn: () => widgetRepository.getByUserId(user?.id || 0),
    enabled: !!user?.id,
    staleTime: 60000, // 1 minute
    gcTime: 300000, // 5 minutes cache
  });

  // Fetch dashboard summary
  const { data: dashboardSummary, isLoading: summaryLoading } = useQuery<DashboardSummary>({
    queryKey: ['dashboard', 'summary', user?.id],
    queryFn: () => dashboardRepository.getSummary(),
    enabled: !!user?.id,
    staleTime: 30000, // 30 seconds
    refetchInterval: 60000, // Refetch every 1 minute (reduced from 30s)
  });

  // Fetch dashboard stats (separate query for parallel loading)
  const { data: dashboardStats, isLoading: statsLoading } = useQuery<DashboardStats>({
    queryKey: ['dashboard', 'stats', user?.id],
    queryFn: () => dashboardRepository.getStats(),
    enabled: !!user?.id,
    staleTime: 30000,
    refetchInterval: 60000,
  });

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login');
      return;
    }
    refreshUser();
  }, [isAuthenticated, router, refreshUser]);

  if (!isAuthenticated) {
    return null;
  }

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
          <p className="mt-1 text-sm text-gray-500">
            Welcome back, {user?.email?.split('@')[0] || 'User'}
          </p>
        </div>

        {/* Stats Cards - Progressive Loading */}
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4 mb-8">
          <StatsCard
            icon="📈"
            label="Stocks Tracked"
            value={dashboardSummary?.total_watched_stocks || 0}
            color="bg-indigo-500"
            isLoading={summaryLoading}
          />
          <StatsCard
            icon="🔍"
            label="Total Analyses"
            value={dashboardSummary?.total_analyses || 0}
            color="bg-emerald-500"
            isLoading={summaryLoading}
          />
          <StatsCard
            icon="⏳"
            label="Pending"
            value={dashboardSummary?.pending_analyses || 0}
            color="bg-amber-500"
            isLoading={summaryLoading}
          />
          <StatsCard
            icon="📅"
            label="Active Schedules"
            value={dashboardSummary?.active_schedules || 0}
            color="bg-violet-500"
            isLoading={summaryLoading}
          />
        </div>

        {/* Two Column Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          {/* Top Recommendations */}
          <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">Top Recommendations</h2>
              <Link href="/analysis" className="text-sm text-indigo-600 hover:text-indigo-700">
                View All →
              </Link>
            </div>
            {summaryLoading ? (
              <RecommendationsSkeleton />
            ) : dashboardSummary?.latest_recommendations && dashboardSummary.latest_recommendations.length > 0 ? (
              <div className="space-y-4">
                {dashboardSummary.latest_recommendations.slice(0, 3).map((rec) => (
                  <RecommendationCard key={rec.id} rec={rec} />
                ))}
              </div>
            ) : (
              <div className="text-center py-8">
                <p className="text-gray-500 mb-4">No recommendations yet</p>
                <Link
                  href="/stocks"
                  className="text-sm text-indigo-600 hover:text-indigo-700"
                >
                  Create your first analysis →
                </Link>
              </div>
            )}
          </div>

          {/* Recent Activity */}
          <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">Recent Activity</h2>
              <Link href="/analysis" className="text-sm text-indigo-600 hover:text-indigo-700">
                View All →
              </Link>
            </div>
            {statsLoading ? (
              <ActivitySkeleton />
            ) : dashboardStats?.recent_activity && dashboardStats.recent_activity.length > 0 ? (
              <div className="space-y-3">
                {dashboardStats.recent_activity.slice(0, 5).map((activity) => (
                  <div key={activity.id} className="flex items-center justify-between py-2 border-b border-gray-100 last:border-b-0">
                    <div className="flex items-center space-x-2">
                      <span className={`w-2 h-2 rounded-full ${
                        activity.status === 'completed' ? 'bg-emerald-500' :
                        activity.status === 'failed' ? 'bg-red-500' :
                        'bg-amber-500'
                      }`} />
                      <span className="text-sm font-medium text-gray-900 capitalize">
                        {activity.type}
                      </span>
                      <span className={`text-xs px-2 py-0.5 rounded-full ${
                        activity.status === 'completed' ? 'bg-emerald-100 text-emerald-700' :
                        activity.status === 'failed' ? 'bg-red-100 text-red-700' :
                        'bg-amber-100 text-amber-700'
                      }`}>
                        {activity.status}
                      </span>
                    </div>
                    <span className="text-xs text-gray-400">
                      {new Date(activity.created_at).toLocaleDateString()}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8">
                <p className="text-gray-500">No recent activity</p>
              </div>
            )}
          </div>
        </div>

        {/* Widgets Grid - Lazy Loaded */}
        {(widgets && widgets.length > 0) || widgetsLoading ? (
          <div className="mb-8">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">Your Widgets</h2>
              <Link href="/widgets/create" className="text-sm text-indigo-600 hover:text-indigo-700">
                Add Widget →
              </Link>
            </div>
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {widgetsLoading ? (
                <>
                  <SkeletonCard />
                  <SkeletonCard />
                  <SkeletonCard />
                </>
              ) : (
                widgets?.map((widget) => (
                  <WidgetRenderer key={widget.id} widget={widget} />
                ))
              )}
            </div>
          </div>
        ) : null}

        {/* Quick Actions - Always visible */}
        <div className="bg-gradient-to-r from-indigo-500 to-purple-600 rounded-xl p-6 text-white">
          <h2 className="text-lg font-semibold mb-4">Quick Actions</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <Link
              href="/stocks"
              className="bg-white/20 hover:bg-white/30 rounded-lg p-4 text-center transition-colors"
            >
              <span className="block text-2xl mb-1">🔍</span>
              <span className="text-sm">Search Stocks</span>
            </Link>
            <Link
              href="/analysis/create"
              className="bg-white/20 hover:bg-white/30 rounded-lg p-4 text-center transition-colors"
            >
              <span className="block text-2xl mb-1">📊</span>
              <span className="text-sm">New Analysis</span>
            </Link>
            <Link
              href="/schedules/create"
              className="bg-white/20 hover:bg-white/30 rounded-lg p-4 text-center transition-colors"
            >
              <span className="block text-2xl mb-1">📅</span>
              <span className="text-sm">New Schedule</span>
            </Link>
            <Link
              href="/settings"
              className="bg-white/20 hover:bg-white/30 rounded-lg p-4 text-center transition-colors"
            >
              <span className="block text-2xl mb-1">⚙️</span>
              <span className="text-sm">Settings</span>
            </Link>
          </div>
        </div>
      </div>
    </MainLayout>
  );
}

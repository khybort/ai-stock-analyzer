/**
 * Analysis List Page - Optimized with Skeleton Loading
 * Clean Architecture - Presentation Layer
 */
import { memo } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { AnalysisRepository } from '@/infrastructure/repositories/AnalysisRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { Analysis, AnalysisStatus } from '@/domain/entities/Analysis';
import { useQuery } from '@tanstack/react-query';
import Button from '@/presentation/components/common/Button';
import { useAuthStore } from '@/application/stores/authStore';
import { SkeletonTable } from '@/presentation/components/common/Skeleton';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const analysisRepository = new AnalysisRepository(apiClient);

// Memoized status badge
const StatusBadge = memo(({ status }: { status: AnalysisStatus }) => {
  const getStatusStyle = () => {
    switch (status) {
      case AnalysisStatus.COMPLETED:
        return 'bg-emerald-100 text-emerald-800';
      case AnalysisStatus.IN_PROGRESS:
        return 'bg-blue-100 text-blue-800';
      case AnalysisStatus.PENDING:
        return 'bg-amber-100 text-amber-800';
      case AnalysisStatus.FAILED:
        return 'bg-red-100 text-red-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <span className={`px-2.5 py-1 inline-flex text-xs leading-5 font-semibold rounded-full ${getStatusStyle()}`}>
      {status.replace('_', ' ')}
    </span>
  );
});
StatusBadge.displayName = 'StatusBadge';

// Memoized table row
const AnalysisRow = memo(({ analysis, onClick }: { analysis: Analysis; onClick: () => void }) => (
  <tr className="hover:bg-gray-50 transition-colors cursor-pointer" onClick={onClick}>
    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
      #{analysis.id}
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{analysis.stockId}</td>
    <td className="px-6 py-4 whitespace-nowrap">
      <span className="px-2.5 py-1 bg-indigo-100 text-indigo-800 text-xs font-medium rounded-full capitalize">
        {analysis.analysisType}
      </span>
    </td>
    <td className="px-6 py-4 whitespace-nowrap">
      <StatusBadge status={analysis.status} />
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
      {analysis.confidence ? (
        <div className="flex items-center">
          <div className="w-16 bg-gray-200 rounded-full h-2 mr-2">
            <div
              className="bg-indigo-600 h-2 rounded-full"
              style={{ width: `${analysis.confidence * 100}%` }}
            />
          </div>
          <span>{(analysis.confidence * 100).toFixed(0)}%</span>
        </div>
      ) : (
        <span className="text-gray-400">N/A</span>
      )}
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
      {new Date(analysis.createdAt).toLocaleDateString()}
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
      <Button variant="secondary" size="sm" onClick={(e) => { e.stopPropagation(); onClick(); }}>
        View
      </Button>
    </td>
  </tr>
));
AnalysisRow.displayName = 'AnalysisRow';

export default function AnalysisListPage() {
  useAuth('/login');
  const router = useRouter();
  const { user } = useAuthStore();

  const { data: analyses, isLoading, error } = useQuery<Analysis[]>({
    queryKey: ['analyses', 'user', user?.id],
    queryFn: () => analysisRepository.getByUserId(user?.id || 0, 50),
    enabled: !!user?.id,
    staleTime: 30000, // 30 seconds
    gcTime: 300000, // 5 minutes
  });

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0">
        {/* Header */}
        <div className="mb-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Analyses</h1>
            <p className="mt-1 text-sm text-gray-500">View and manage your stock analyses</p>
          </div>
          <Button onClick={() => router.push('/analysis/create')} variant="primary">
            + New Analysis
          </Button>
        </div>

        {/* Loading State */}
        {isLoading && <SkeletonTable rows={5} cols={7} />}

        {/* Error State */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-xl p-6">
            <p className="text-red-800 font-semibold mb-2">Failed to load analyses</p>
            <p className="text-red-600 text-sm mb-4">
              {error instanceof Error ? error.message : 'Please try again.'}
            </p>
            <Button 
              onClick={() => window.location.reload()} 
              variant="primary" 
              size="sm"
            >
              Retry
            </Button>
            {process.env.NODE_ENV === 'development' && (
              <details className="mt-4">
                <summary className="text-red-600 text-sm cursor-pointer">Error Details</summary>
                <pre className="mt-2 text-xs bg-red-100 p-3 rounded overflow-auto">
                  {JSON.stringify(error, null, 2)}
                </pre>
              </details>
            )}
          </div>
        )}

        {/* Data Table */}
        {!isLoading && analyses && analyses.length > 0 && (
          <div className="bg-white shadow-sm rounded-xl border border-gray-100 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      ID
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Stock
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Type
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Status
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Confidence
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Created
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-100">
                  {analyses.map((analysis) => (
                    <AnalysisRow
                      key={analysis.id}
                      analysis={analysis}
                      onClick={() => router.push(`/analysis/${analysis.id}`)}
                    />
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Empty State */}
        {!isLoading && (!analyses || analyses.length === 0) && (
          <div className="bg-white shadow-sm rounded-xl border border-gray-100 p-12 text-center">
            <div className="text-4xl mb-4">📊</div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No Analyses Yet</h3>
            <p className="text-gray-500 mb-6">
              Start by creating your first stock analysis to get AI-powered insights.
            </p>
            <Button onClick={() => router.push('/analysis/create')} variant="primary">
              Create Your First Analysis
            </Button>
          </div>
        )}
      </div>
    </MainLayout>
  );
}

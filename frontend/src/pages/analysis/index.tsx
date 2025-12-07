/**
 * Analysis List Page
 * Clean Architecture - Presentation Layer
 */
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

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const analysisRepository = new AnalysisRepository(apiClient);

export default function AnalysisListPage() {
  useAuth('/login');
  const router = useRouter();
  const { user } = useAuthStore();

  const { data: analyses, isLoading } = useQuery<Analysis[]>({
    queryKey: ['analyses', 'user', user?.id],
    queryFn: () => analysisRepository.getByUserId(user?.id || 0, 50),
    enabled: !!user?.id,
  });

  const getStatusColor = (status: AnalysisStatus) => {
    switch (status) {
      case AnalysisStatus.COMPLETED:
        return 'bg-success-100 text-success-800';
      case AnalysisStatus.IN_PROGRESS:
      case AnalysisStatus.PENDING:
        return 'bg-primary-100 text-primary-800';
      case AnalysisStatus.FAILED:
        return 'bg-danger-100 text-danger-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Analyses</h1>
            <p className="mt-1 text-sm text-gray-500">View and manage your stock analyses</p>
          </div>
          <Button onClick={() => router.push('/analysis/create')} variant="primary">
            Create New Analysis
          </Button>
        </div>

        {isLoading ? (
          <div className="text-center py-12">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
            <p className="mt-4 text-gray-500">Loading analyses...</p>
          </div>
        ) : analyses && analyses.length > 0 ? (
          <div className="bg-white shadow rounded-lg overflow-hidden">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    ID
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Stock ID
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
              <tbody className="bg-white divide-y divide-gray-200">
                {analyses.map((analysis) => (
                  <tr key={analysis.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                      #{analysis.id}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{analysis.stockId}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 capitalize">
                      {analysis.analysisType}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span
                        className={`px-2 py-1 inline-flex text-xs leading-5 font-semibold rounded-full ${getStatusColor(
                          analysis.status
                        )}`}
                      >
                        {analysis.status.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {analysis.confidence ? `${(analysis.confidence * 100).toFixed(1)}%` : 'N/A'}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {new Date(analysis.createdAt).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                      <Button
                        onClick={() => router.push(`/analysis/${analysis.id}`)}
                        variant="secondary"
                        size="sm"
                      >
                        View
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="bg-white shadow rounded-lg p-12 text-center">
            <p className="text-gray-500 mb-4">No analyses found.</p>
            <Button onClick={() => router.push('/analysis/create')} variant="primary">
              Create Your First Analysis
            </Button>
          </div>
        )}
      </div>
    </MainLayout>
  );
}


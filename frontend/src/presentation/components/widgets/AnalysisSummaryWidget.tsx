/**
 * Analysis Summary Widget Component
 * Clean Architecture - Presentation Layer
 */
import { Widget } from '@/domain/entities/Widget';
import { Analysis } from '@/domain/entities/Analysis';
import { useQuery } from '@tanstack/react-query';
import { AnalysisRepository } from '@/infrastructure/repositories/AnalysisRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const analysisRepository = new AnalysisRepository(apiClient);

interface AnalysisSummaryWidgetProps {
  widget: Widget;
}

export default function AnalysisSummaryWidget({ widget }: AnalysisSummaryWidgetProps) {
  const stockId = widget.config.stockId;

  const { data: analysis, isLoading } = useQuery<Analysis>({
    queryKey: ['analysis', 'latest', stockId],
    queryFn: async () => {
      const analyses = await analysisRepository.getByStockId(stockId, 1);
      return analyses[0];
    },
    enabled: !!stockId,
  });

  if (!stockId) {
    return (
      <div className="bg-white shadow rounded-lg p-4">
        <p className="text-sm text-gray-500">Stock ID not configured</p>
      </div>
    );
  }

  return (
    <div className="bg-white shadow rounded-lg p-6">
      <h3 className="text-lg font-semibold text-gray-900 mb-4">Latest Analysis</h3>
      {isLoading ? (
        <div className="text-center py-4">
          <div className="inline-block animate-spin rounded-full h-6 w-6 border-b-2 border-primary-600"></div>
        </div>
      ) : analysis ? (
        <div>
          <div className="flex items-center space-x-2 mb-3">
            <span className="px-2 py-1 bg-primary-100 text-primary-800 rounded text-xs font-medium capitalize">
              {analysis.analysisType}
            </span>
            <span
              className={`px-2 py-1 rounded text-xs font-medium ${
                analysis.status === 'completed'
                  ? 'bg-success-100 text-success-800'
                  : analysis.status === 'in_progress'
                  ? 'bg-primary-100 text-primary-800'
                  : 'bg-gray-100 text-gray-800'
              }`}
            >
              {analysis.status}
            </span>
          </div>
          {analysis.confidence && (
            <div className="mb-3">
              <div className="flex items-center justify-between text-sm mb-1">
                <span className="text-gray-500">Confidence</span>
                <span className="font-semibold">{(analysis.confidence * 100).toFixed(1)}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                  className="bg-primary-600 h-2 rounded-full"
                  style={{ width: `${analysis.confidence * 100}%` }}
                ></div>
              </div>
            </div>
          )}
          {analysis.result?.overallScore && (
            <div className="mt-3">
              <p className="text-sm text-gray-500">Overall Score</p>
              <p className="text-2xl font-bold text-gray-900">{analysis.result.overallScore}/100</p>
            </div>
          )}
          <p className="text-xs text-gray-400 mt-3">
            {new Date(analysis.createdAt).toLocaleDateString()}
          </p>
        </div>
      ) : (
        <p className="text-sm text-gray-500">No analysis available</p>
      )}
    </div>
  );
}


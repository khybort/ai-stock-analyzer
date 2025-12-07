/**
 * Analysis Detail Page
 * Clean Architecture - Presentation Layer
 */
import { useEffect } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { AnalysisRepository } from '@/infrastructure/repositories/AnalysisRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { Analysis, AnalysisStatus } from '@/domain/entities/Analysis';
import { useQuery } from '@tanstack/react-query';
import Button from '@/presentation/components/common/Button';
import { notificationService } from '@/infrastructure/services/NotificationService';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const analysisRepository = new AnalysisRepository(apiClient);

export default function AnalysisDetailPage() {
  useAuth('/login');
  const router = useRouter();
  const { id } = router.query;

  const { data: analysis, isLoading, refetch } = useQuery<Analysis>({
    queryKey: ['analysis', id],
    queryFn: () => analysisRepository.getById(Number(id)),
    enabled: !!id,
    refetchInterval: (data) => {
      // Poll if analysis is in progress
      return data?.status === AnalysisStatus.IN_PROGRESS || data?.status === AnalysisStatus.PENDING
        ? 3000
        : false;
    },
  });

  useEffect(() => {
    if (analysis?.status === AnalysisStatus.COMPLETED) {
      notificationService.success('Analysis completed!');
    } else if (analysis?.status === AnalysisStatus.FAILED) {
      notificationService.error('Analysis failed');
    }
  }, [analysis?.status]);

  if (isLoading) {
    return (
      <MainLayout>
        <div className="flex items-center justify-center min-h-screen">
          <div className="text-center">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
            <p className="mt-4 text-gray-500">Loading analysis...</p>
          </div>
        </div>
      </MainLayout>
    );
  }

  if (!analysis) {
    return (
      <MainLayout>
        <div className="text-center py-12">
          <p className="text-gray-500">Analysis not found</p>
          <Button onClick={() => router.push('/analysis')} className="mt-4">
            Back to Analyses
          </Button>
        </div>
      </MainLayout>
    );
  }

  const isCompleted = analysis.status === AnalysisStatus.COMPLETED;
  const isInProgress = analysis.status === AnalysisStatus.IN_PROGRESS || analysis.status === AnalysisStatus.PENDING;
  const isFailed = analysis.status === AnalysisStatus.FAILED;

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0 max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-6">
          <Button onClick={() => router.push('/analysis')} variant="secondary" size="sm" className="mb-4">
            ← Back to Analyses
          </Button>
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Analysis #{analysis.id}</h1>
              <p className="mt-1 text-sm text-gray-500">
                {analysis.analysisType} • Created {new Date(analysis.createdAt).toLocaleString()}
              </p>
            </div>
            <div className="flex items-center space-x-2">
              <span
                className={`px-3 py-1 rounded-full text-sm font-semibold ${
                  isCompleted
                    ? 'bg-success-100 text-success-800'
                    : isInProgress
                    ? 'bg-primary-100 text-primary-800'
                    : isFailed
                    ? 'bg-danger-100 text-danger-800'
                    : 'bg-gray-100 text-gray-800'
                }`}
              >
                {analysis.status.replace('_', ' ').toUpperCase()}
              </span>
            </div>
          </div>
        </div>

        {/* Status Card */}
        {isInProgress && (
          <div className="bg-primary-50 border border-primary-200 rounded-lg p-4 mb-6">
            <div className="flex items-center">
              <div className="inline-block animate-spin rounded-full h-5 w-5 border-b-2 border-primary-600 mr-3"></div>
              <div>
                <p className="text-primary-800 font-medium">Analysis in progress...</p>
                <p className="text-primary-600 text-sm">This page will update automatically when complete.</p>
              </div>
            </div>
          </div>
        )}

        {/* Confidence Score */}
        {analysis.confidence && (
          <div className="bg-white shadow rounded-lg p-6 mb-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Confidence Score</h2>
            <div className="flex items-center">
              <div className="flex-1">
                <div className="w-full bg-gray-200 rounded-full h-4">
                  <div
                    className="bg-primary-600 h-4 rounded-full"
                    style={{ width: `${analysis.confidence * 100}%` }}
                  ></div>
                </div>
              </div>
              <span className="ml-4 text-2xl font-bold text-gray-900">
                {(analysis.confidence * 100).toFixed(1)}%
              </span>
            </div>
          </div>
        )}

        {/* Analysis Result */}
        {isCompleted && analysis.result && (
          <div className="bg-white shadow rounded-lg p-6 mb-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Analysis Results</h2>
            <div className="space-y-4">
              {analysis.result.overallScore && (
                <div className="bg-gray-50 rounded-lg p-4">
                  <p className="text-sm text-gray-500 mb-1">Overall Score</p>
                  <p className="text-3xl font-bold text-gray-900">{analysis.result.overallScore}/100</p>
                </div>
              )}

              {analysis.result.recommendation && (
                <div className="bg-gray-50 rounded-lg p-4">
                  <p className="text-sm text-gray-500 mb-1">Recommendation</p>
                  <p className="text-xl font-semibold text-gray-900 capitalize">
                    {analysis.result.recommendation}
                  </p>
                </div>
              )}

              {analysis.result.summary && (
                <div className="bg-gray-50 rounded-lg p-4">
                  <p className="text-sm text-gray-500 mb-2">Summary</p>
                  <p className="text-gray-700">{analysis.result.summary}</p>
                </div>
              )}

              {/* Technical Analysis */}
              {analysis.result.technical && (
                <div className="border-t pt-4">
                  <h3 className="text-lg font-semibold text-gray-900 mb-3">Technical Analysis</h3>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <p className="text-sm text-gray-500">Trend</p>
                      <p className="text-lg font-semibold capitalize">{analysis.result.technical.trend}</p>
                    </div>
                    {analysis.result.technical.support && (
                      <div>
                        <p className="text-sm text-gray-500">Support</p>
                        <p className="text-lg font-semibold">${analysis.result.technical.support}</p>
                      </div>
                    )}
                    {analysis.result.technical.resistance && (
                      <div>
                        <p className="text-sm text-gray-500">Resistance</p>
                        <p className="text-lg font-semibold">${analysis.result.technical.resistance}</p>
                      </div>
                    )}
                  </div>
                  {analysis.result.technical.indicators && (
                    <div className="mt-4">
                      <p className="text-sm text-gray-500 mb-2">Indicators</p>
                      <div className="grid grid-cols-3 gap-2">
                        {Object.entries(analysis.result.technical.indicators).map(([key, value]) => (
                          <div key={key} className="bg-white rounded p-2">
                            <p className="text-xs text-gray-500">{key}</p>
                            <p className="text-sm font-semibold">{value}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Fundamental Analysis */}
              {analysis.result.fundamental && (
                <div className="border-t pt-4">
                  <h3 className="text-lg font-semibold text-gray-900 mb-3">Fundamental Analysis</h3>
                  <div className="grid grid-cols-2 gap-4">
                    {analysis.result.fundamental.peRatio && (
                      <div>
                        <p className="text-sm text-gray-500">P/E Ratio</p>
                        <p className="text-lg font-semibold">{analysis.result.fundamental.peRatio}</p>
                      </div>
                    )}
                    {analysis.result.fundamental.earningsPerShare && (
                      <div>
                        <p className="text-sm text-gray-500">EPS</p>
                        <p className="text-lg font-semibold">${analysis.result.fundamental.earningsPerShare}</p>
                      </div>
                    )}
                    {analysis.result.fundamental.revenue && (
                      <div>
                        <p className="text-sm text-gray-500">Revenue</p>
                        <p className="text-lg font-semibold">${analysis.result.fundamental.revenue.toLocaleString()}</p>
                      </div>
                    )}
                    {analysis.result.fundamental.profitMargin && (
                      <div>
                        <p className="text-sm text-gray-500">Profit Margin</p>
                        <p className="text-lg font-semibold">
                          {(analysis.result.fundamental.profitMargin * 100).toFixed(2)}%
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Sentiment Analysis */}
              {analysis.result.sentiment && (
                <div className="border-t pt-4">
                  <h3 className="text-lg font-semibold text-gray-900 mb-3">Sentiment Analysis</h3>
                  <div className="flex items-center">
                    <div className="flex-1">
                      <div className="w-full bg-gray-200 rounded-full h-4">
                        <div
                          className={`h-4 rounded-full ${
                            analysis.result.sentiment.score > 0.5 ? 'bg-success-600' : 'bg-danger-600'
                          }`}
                          style={{ width: `${Math.abs(analysis.result.sentiment.score) * 100}%` }}
                        ></div>
                      </div>
                    </div>
                    <span className="ml-4 text-lg font-semibold">
                      {(analysis.result.sentiment.score * 100).toFixed(1)}%
                    </span>
                  </div>
                  {analysis.result.sentiment.sources && analysis.result.sentiment.sources.length > 0 && (
                    <div className="mt-3">
                      <p className="text-sm text-gray-500 mb-1">Sources</p>
                      <div className="flex flex-wrap gap-2">
                        {analysis.result.sentiment.sources.map((source, idx) => (
                          <span key={idx} className="px-2 py-1 bg-gray-100 rounded text-xs">
                            {source}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Full Result JSON (Collapsible) */}
              <details className="mt-4">
                <summary className="cursor-pointer text-sm text-gray-500 hover:text-gray-700">
                  View Full Result (JSON)
                </summary>
                <pre className="mt-2 bg-gray-50 rounded p-4 text-xs overflow-auto">
                  {JSON.stringify(analysis.result, null, 2)}
                </pre>
              </details>
            </div>
          </div>
        )}

        {/* Error Message */}
        {isFailed && (
          <div className="bg-danger-50 border border-danger-200 rounded-lg p-6">
            <p className="text-danger-800 font-medium">Analysis Failed</p>
            <p className="text-danger-600 text-sm mt-2">
              The analysis could not be completed. Please try again or contact support.
            </p>
            <Button
              onClick={() => router.push(`/analysis/create?stock=${analysis.stockId}`)}
              variant="primary"
              className="mt-4"
            >
              Retry Analysis
            </Button>
          </div>
        )}

        {/* Metadata */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Analysis Details</h2>
          <dl className="grid grid-cols-2 gap-4">
            <div>
              <dt className="text-sm text-gray-500">Stock ID</dt>
              <dd className="text-sm font-medium text-gray-900">{analysis.stockId}</dd>
            </div>
            <div>
              <dt className="text-sm text-gray-500">Analysis Type</dt>
              <dd className="text-sm font-medium text-gray-900 capitalize">{analysis.analysisType}</dd>
            </div>
            <div>
              <dt className="text-sm text-gray-500">Created At</dt>
              <dd className="text-sm font-medium text-gray-900">
                {new Date(analysis.createdAt).toLocaleString()}
              </dd>
            </div>
            {analysis.completedAt && (
              <div>
                <dt className="text-sm text-gray-500">Completed At</dt>
                <dd className="text-sm font-medium text-gray-900">
                  {new Date(analysis.completedAt).toLocaleString()}
                </dd>
              </div>
            )}
          </dl>
        </div>
      </div>
    </MainLayout>
  );
}


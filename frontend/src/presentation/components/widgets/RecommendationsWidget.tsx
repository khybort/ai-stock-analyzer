/**
 * Recommendations Widget Component
 * Clean Architecture - Presentation Layer
 */
import { Widget } from '@/domain/entities/Widget';
import { Recommendation, RecommendationType } from '@/domain/entities/Recommendation';
import { useQuery } from '@tanstack/react-query';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { useAuthStore } from '@/application/stores/authStore';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);

interface RecommendationsWidgetProps {
  widget: Widget;
}

export default function RecommendationsWidget({ widget }: RecommendationsWidgetProps) {
  const { user } = useAuthStore();

  const { data: recommendations, isLoading } = useQuery<Recommendation[]>({
    queryKey: ['recommendations', 'top', user?.id],
    queryFn: async () => {
      const response = await apiClient.instance.get('/recommendations/top', {
        params: { limit: widget.config.limit || 5 },
      });
      return response.data;
    },
    enabled: !!user?.id,
  });

  const getRecommendationColor = (type: RecommendationType) => {
    switch (type) {
      case RecommendationType.STRONG_BUY:
      case RecommendationType.BUY:
        return 'bg-success-100 text-success-800';
      case RecommendationType.SELL:
      case RecommendationType.STRONG_SELL:
        return 'bg-danger-100 text-danger-800';
      default:
        return 'bg-yellow-100 text-yellow-800';
    }
  };

  return (
    <div className="bg-white shadow rounded-lg p-6">
      <h3 className="text-lg font-semibold text-gray-900 mb-4">Top Recommendations</h3>
      {isLoading ? (
        <div className="text-center py-4">
          <div className="inline-block animate-spin rounded-full h-6 w-6 border-b-2 border-primary-600"></div>
        </div>
      ) : recommendations && recommendations.length > 0 ? (
        <div className="space-y-3">
          {recommendations.map((rec) => (
            <div key={rec.id} className="border-b pb-3 last:border-b-0">
              <div className="flex items-center justify-between mb-2">
                <span className={`px-2 py-1 rounded text-xs font-semibold ${getRecommendationColor(rec.recommendationType)}`}>
                  {rec.recommendationType.replace('_', ' ').toUpperCase()}
                </span>
                <span className="text-lg font-bold text-gray-900">{rec.score.toFixed(1)}</span>
              </div>
              <p className="text-sm text-gray-600 line-clamp-2">{rec.reasoning}</p>
              <p className="text-xs text-gray-400 mt-1">
                {new Date(rec.createdAt).toLocaleDateString()}
              </p>
            </div>
          ))}
        </div>
      ) : (
        <p className="text-sm text-gray-500">No recommendations available</p>
      )}
    </div>
  );
}


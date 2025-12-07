/**
 * Create Analysis Page
 * Clean Architecture - Presentation Layer
 */
import { useState, FormEvent, useEffect } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { AnalysisRepository } from '@/infrastructure/repositories/AnalysisRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { AnalysisType, LLMProvider } from '@/domain/entities/Analysis';
import { UserAPIKey } from '@/domain/entities/ApiKey';
import { useQuery, useMutation } from '@tanstack/react-query';
import Button from '@/presentation/components/common/Button';
import Input from '@/presentation/components/common/Input';
import StockSearchAutocomplete from '@/presentation/components/common/StockSearchAutocomplete';
import { notificationService } from '@/infrastructure/services/NotificationService';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const analysisRepository = new AnalysisRepository(apiClient);

export default function CreateAnalysisPage() {
  useAuth('/login');
  const router = useRouter();
  const { stock } = router.query;

  const [stockId, setStockId] = useState<number | null>(null);
  const [analysisType, setAnalysisType] = useState<AnalysisType>(AnalysisType.COMPREHENSIVE);
  const [provider, setProvider] = useState<string>('');
  const [modelName, setModelName] = useState<string>('');
  const [customPrompt, setCustomPrompt] = useState<string>('');

  // Fetch user API keys
  const { data: apiKeys } = useQuery<UserAPIKey[]>({
    queryKey: ['api-keys'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/api/v1/api-keys');
      return response.data;
    },
  });

  // Fetch stock if symbol provided
  useEffect(() => {
    if (stock && typeof stock === 'string') {
      apiClient.instance
        .get(`/api/v1/stocks/${stock}`)
        .then((response) => {
          setStockId(response.data.id);
        })
        .catch(() => {
          notificationService.error('Stock not found');
        });
    }
  }, [stock]);

  const createAnalysisMutation = useMutation({
    mutationFn: (data: any) => analysisRepository.create(data),
    onSuccess: (analysis) => {
      notificationService.success('Analysis created successfully!');
      router.push(`/analysis/${analysis.id}`);
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Failed to create analysis');
    },
  });

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    if (!stockId) {
      notificationService.error('Please select a stock');
      return;
    }

    createAnalysisMutation.mutate({
      stockId,
      analysisType,
      customPrompt: customPrompt || undefined,
      provider: provider || undefined,
      modelName: modelName || undefined,
    });
  };

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0 max-w-4xl mx-auto">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-900">Create Analysis</h1>
          <p className="mt-1 text-sm text-gray-500">Analyze a stock using AI-powered insights</p>
        </div>

        <form onSubmit={handleSubmit} className="bg-white shadow rounded-lg p-6 space-y-6">
          {/* Stock Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Stock</label>
            <StockSearchAutocomplete
              onSelect={(selectedStock) => {
                setStockId(selectedStock.id);
                router.push(`/analysis/create?stock=${selectedStock.symbol}`, undefined, { shallow: true });
              }}
              placeholder="Search for a stock by symbol or company name..."
            />
            {stockId && <p className="mt-1 text-sm text-success-600">Stock selected! (ID: {stockId})</p>}
          </div>

          {/* Analysis Type */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Analysis Type</label>
            <select
              value={analysisType}
              onChange={(e) => setAnalysisType(e.target.value as AnalysisType)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
            >
              <option value={AnalysisType.TECHNICAL}>Technical Analysis</option>
              <option value={AnalysisType.FUNDAMENTAL}>Fundamental Analysis</option>
              <option value={AnalysisType.SENTIMENT}>Sentiment Analysis</option>
              <option value={AnalysisType.COMPREHENSIVE}>Comprehensive Analysis</option>
            </select>
          </div>

          {/* LLM Provider Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">LLM Provider (Optional)</label>
            <select
              value={provider}
              onChange={(e) => {
                setProvider(e.target.value);
                setModelName(''); // Reset model when provider changes
              }}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
            >
              <option value="">Use Default (Local)</option>
              {apiKeys
                ?.filter((key) => key.isActive)
                .map((key) => (
                  <option key={key.id} value={key.provider}>
                    {key.provider} - {key.modelName}
                  </option>
                ))}
              <option value={LLMProvider.OPENAI}>OpenAI (System)</option>
              <option value={LLMProvider.ANTHROPIC}>Anthropic (System)</option>
              <option value={LLMProvider.GEMINI}>Gemini (System)</option>
              <option value={LLMProvider.LOCAL}>Local (Ollama)</option>
            </select>
            <p className="mt-1 text-xs text-gray-500">
              Select a provider to use for this analysis. Your API keys are preferred over system defaults.
            </p>
          </div>

          {/* Model Name (if provider selected) */}
          {provider && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Model Name (Optional)</label>
              <Input
                type="text"
                placeholder="e.g., gpt-4, claude-3-opus, gemini-pro, llama2"
                value={modelName}
                onChange={(e) => setModelName(e.target.value)}
              />
            </div>
          )}

          {/* Custom Prompt */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Custom Prompt (Optional)</label>
            <textarea
              value={customPrompt}
              onChange={(e) => setCustomPrompt(e.target.value)}
              rows={6}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
              placeholder="Enter a custom prompt for the analysis..."
            />
            <p className="mt-1 text-xs text-gray-500">
              Leave empty to use the default prompt for the selected analysis type.
            </p>
          </div>

          {/* Submit Button */}
          <div className="flex justify-end space-x-4">
            <Button
              type="button"
              variant="secondary"
              onClick={() => router.back()}
              disabled={createAnalysisMutation.isPending}
            >
              Cancel
            </Button>
            <Button type="submit" isLoading={createAnalysisMutation.isPending} disabled={!stockId}>
              Create Analysis
            </Button>
          </div>
        </form>
      </div>
    </MainLayout>
  );
}


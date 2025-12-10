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
  const [stockSymbol, setStockSymbol] = useState<string>('');
  const [analysisType, setAnalysisType] = useState<AnalysisType>(AnalysisType.COMPREHENSIVE);
  const [provider, setProvider] = useState<string>('');
  const [modelName, setModelName] = useState<string>('');
  const [customPrompt, setCustomPrompt] = useState<string>('');

  // Fetch user API keys
  const { data: apiKeys, isLoading: apiKeysLoading } = useQuery<UserAPIKey[]>({
    queryKey: ['api-keys'],
    queryFn: async () => {
      try {
        const response = await apiClient.instance.get('/api-keys');
        return response.data || [];
      } catch (error: any) {
        console.error('Error fetching API keys:', error);
        return [];
      }
    },
  });

  // Fetch stock if symbol provided
  useEffect(() => {
    if (stock && typeof stock === 'string') {
      setStockSymbol(stock.toUpperCase());
      apiClient.instance
        .get(`/stocks/${stock}`)
        .then((response) => {
          if (response.data?.id) {
            setStockId(response.data.id);
          }
        })
        .catch(() => {
          // Stock might not exist yet, that's okay - we'll create it
          console.log('Stock not found, will be created during analysis');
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

    if (!stockId && !stockSymbol) {
      notificationService.error('Please select a stock');
      return;
    }

    const requestData: any = {
      analysisType,
    };

    if (stockId) {
      requestData.stockId = stockId;
    } else if (stockSymbol) {
      requestData.symbol = stockSymbol.toUpperCase();
    }

    if (customPrompt) {
      requestData.customPrompt = customPrompt;
    }

    if (provider) {
      requestData.provider = provider;
    }

    if (modelName) {
      requestData.modelName = modelName;
    }

    createAnalysisMutation.mutate(requestData);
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
                setStockSymbol(selectedStock.symbol);
                router.push(`/analysis/create?stock=${selectedStock.symbol}`, undefined, { shallow: true });
              }}
              placeholder="Search for a stock by symbol or company name..."
            />
            {(stockId || stockSymbol) && (
              <p className="mt-1 text-sm text-green-600">
                Stock selected: {stockSymbol} {stockId && `(ID: ${stockId})`}
              </p>
            )}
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
            <label className="block text-sm font-medium text-gray-700 mb-2">
              LLM Provider {apiKeysLoading && <span className="text-xs text-gray-400">(Loading...)</span>}
            </label>
            <select
              value={provider}
              onChange={(e) => {
                setProvider(e.target.value);
                setModelName(''); // Reset model when provider changes
              }}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
              disabled={apiKeysLoading}
            >
              <option value="">Use Default (Local/Ollama)</option>
              
              {/* User's API Keys */}
              {apiKeys && apiKeys.length > 0 && (
                <optgroup label="Your API Keys">
                  {apiKeys
                    .filter((key) => key.isActive)
                    .map((key) => (
                      <option key={key.id} value={key.provider}>
                        {key.provider.charAt(0).toUpperCase() + key.provider.slice(1)}
                        {key.modelName ? ` - ${key.modelName}` : ''}
                      </option>
                    ))}
                </optgroup>
              )}
              
              {/* System Providers */}
              <optgroup label="System Providers">
                <option value={LLMProvider.LOCAL}>Local (Ollama) - Free</option>
                <option value={LLMProvider.OPENAI}>OpenAI - Requires API Key</option>
                <option value={LLMProvider.ANTHROPIC}>Anthropic - Requires API Key</option>
                <option value={LLMProvider.GEMINI}>Gemini - Requires API Key</option>
              </optgroup>
            </select>
            <p className="mt-1 text-xs text-gray-500">
              {provider 
                ? `Using ${provider.charAt(0).toUpperCase() + provider.slice(1)} for this analysis.`
                : 'Using default local provider (Ollama). Add API keys in Settings to use other providers.'}
            </p>
            {!apiKeys || apiKeys.length === 0 ? (
              <p className="mt-1 text-xs text-blue-600">
                💡 <a href="/settings" className="underline">Add API keys in Settings</a> to use premium providers
              </p>
            ) : null}
          </div>

          {/* Model Name (if provider selected) */}
          {provider && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Model Name {provider !== LLMProvider.LOCAL && <span className="text-xs text-gray-500">(Optional)</span>}
              </label>
              <Input
                type="text"
                placeholder={
                  provider === LLMProvider.OPENAI ? "e.g., gpt-4, gpt-3.5-turbo" :
                  provider === LLMProvider.ANTHROPIC ? "e.g., claude-3-opus, claude-3-sonnet" :
                  provider === LLMProvider.GEMINI ? "e.g., gemini-pro, gemini-ultra" :
                  "e.g., llama2, mistral, codellama"
                }
                value={modelName}
                onChange={(e) => setModelName(e.target.value)}
              />
              <p className="mt-1 text-xs text-gray-500">
                {provider === LLMProvider.LOCAL 
                  ? "Specify the local model name (e.g., llama2, mistral). Leave empty for default."
                  : "Leave empty to use your default model for this provider."}
              </p>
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
            <Button 
              type="submit" 
              isLoading={createAnalysisMutation.isPending} 
              disabled={!stockId && !stockSymbol}
            >
              {createAnalysisMutation.isPending ? 'Creating...' : 'Create Analysis'}
            </Button>
          </div>
        </form>
      </div>
    </MainLayout>
  );
}


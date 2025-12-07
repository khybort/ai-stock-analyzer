/**
 * Create Widget Page
 * Clean Architecture - Presentation Layer
 */
import { useState, FormEvent } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { WidgetRepository } from '@/infrastructure/repositories/WidgetRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { WidgetType } from '@/domain/entities/Widget';
import { useMutation } from '@tanstack/react-query';
import Button from '@/presentation/components/common/Button';
import Input from '@/presentation/components/common/Input';
import StockSearchAutocomplete from '@/presentation/components/common/StockSearchAutocomplete';
import { notificationService } from '@/infrastructure/services/NotificationService';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const widgetRepository = new WidgetRepository(apiClient);

export default function CreateWidgetPage() {
  useAuth('/login');
  const router = useRouter();

  const [widgetType, setWidgetType] = useState<WidgetType>(WidgetType.STOCK_PRICE);
  const [stockSymbol, setStockSymbol] = useState('');
  const [stockId, setStockId] = useState<number | null>(null);
  const [limit, setLimit] = useState<number>(5);

  // Handle stock selection from autocomplete
  const handleStockSelect = (stock: any) => {
    setStockSymbol(stock.symbol);
    setStockId(stock.id);
    notificationService.success('Stock selected!');
  };

  const createMutation = useMutation({
    mutationFn: (data: any) => widgetRepository.create(data),
    onSuccess: () => {
      notificationService.success('Widget created successfully!');
      router.push('/widgets');
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Failed to create widget');
    },
  });

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    const config: any = {};

    switch (widgetType) {
      case WidgetType.STOCK_PRICE:
        if (!stockSymbol || !stockId) {
          notificationService.error('Please select a stock');
          return;
        }
        config.stockSymbol = stockSymbol;
        config.stockId = stockId;
        break;
      case WidgetType.ANALYSIS_SUMMARY:
        if (!stockId) {
          notificationService.error('Please select a valid stock');
          return;
        }
        config.stockId = stockId;
        break;
      case WidgetType.RECOMMENDATIONS:
        config.limit = limit;
        break;
      default:
        break;
    }

    createMutation.mutate({
      widgetType,
      config,
    });
  };

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0 max-w-4xl mx-auto">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-900">Create Widget</h1>
          <p className="mt-1 text-sm text-gray-500">Add a new widget to your dashboard</p>
        </div>

        <form onSubmit={handleSubmit} className="bg-white shadow rounded-lg p-6 space-y-6">
          {/* Widget Type */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Widget Type</label>
            <select
              value={widgetType}
              onChange={(e) => setWidgetType(e.target.value as WidgetType)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
            >
              <option value={WidgetType.STOCK_PRICE}>Stock Price</option>
              <option value={WidgetType.ANALYSIS_SUMMARY}>Analysis Summary</option>
              <option value={WidgetType.RECOMMENDATIONS}>Recommendations</option>
              <option value={WidgetType.PORTFOLIO_SUMMARY}>Portfolio Summary</option>
              <option value={WidgetType.MARKET_TRENDS}>Market Trends</option>
              <option value={WidgetType.CUSTOM_CHART}>Custom Chart</option>
            </select>
          </div>

          {/* Stock Selection (for Stock Price and Analysis Summary) */}
          {(widgetType === WidgetType.STOCK_PRICE || widgetType === WidgetType.ANALYSIS_SUMMARY) && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Stock</label>
              <StockSearchAutocomplete
                onSelect={handleStockSelect}
                placeholder="Search for a stock by symbol or company name..."
              />
              {stockId && <p className="mt-1 text-sm text-success-600">Stock selected! (ID: {stockId})</p>}
            </div>
          )}

          {/* Limit (for Recommendations) */}
          {widgetType === WidgetType.RECOMMENDATIONS && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Number of Recommendations</label>
              <Input
                type="number"
                min="1"
                max="20"
                value={limit}
                onChange={(e) => setLimit(Number(e.target.value))}
                required
              />
            </div>
          )}

          {/* Widget Type Info */}
          <div className="bg-primary-50 border border-primary-200 rounded-lg p-4">
            <h3 className="text-sm font-semibold text-primary-900 mb-2">Widget Information</h3>
            <p className="text-sm text-primary-700">
              {widgetType === WidgetType.STOCK_PRICE &&
                'Displays real-time stock price with live updates via WebSocket.'}
              {widgetType === WidgetType.ANALYSIS_SUMMARY &&
                'Shows the latest analysis summary for the selected stock.'}
              {widgetType === WidgetType.RECOMMENDATIONS &&
                'Displays top stock recommendations based on AI analysis.'}
              {widgetType === WidgetType.PORTFOLIO_SUMMARY &&
                'Shows a summary of your portfolio performance.'}
              {widgetType === WidgetType.MARKET_TRENDS &&
                'Displays current market trends and insights.'}
              {widgetType === WidgetType.CUSTOM_CHART &&
                'Create a custom chart with your preferred settings.'}
            </p>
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
            <Button type="submit" isLoading={createMutation.isPending}>
              Create Widget
            </Button>
          </div>
        </form>
      </div>
    </MainLayout>
  );
}


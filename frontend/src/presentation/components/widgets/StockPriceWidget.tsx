/**
 * Stock Price Widget Component
 * Clean Architecture - Presentation Layer
 */
import { useEffect, useState } from 'react';
import { Widget, WidgetData } from '@/domain/entities/Widget';
import { StockPrice } from '@/domain/entities/Stock';
import { useQuery } from '@tanstack/react-query';
import { StockRepository } from '@/infrastructure/repositories/StockRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { WebSocketClient } from '@/infrastructure/clients/WebSocketClient';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);
const stockRepository = new StockRepository(apiClient);

interface StockPriceWidgetProps {
  widget: Widget;
}

export default function StockPriceWidget({ widget }: StockPriceWidgetProps) {
  const symbol = widget.config.stockSymbol;
  const [realTimePrice, setRealTimePrice] = useState<number | null>(null);
  const [wsClient, setWsClient] = useState<WebSocketClient | null>(null);

  const { data: price, isLoading } = useQuery<StockPrice>({
    queryKey: ['stock', 'price', symbol],
    queryFn: () => stockRepository.getPrice(symbol),
    enabled: !!symbol,
    refetchInterval: 60000, // Refetch every minute
  });

  // WebSocket for real-time updates
  useEffect(() => {
    if (!symbol) return;

    const wsUrl = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';
    const token = authService.getAccessToken();
    if (!token) return;

    const client = new WebSocketClient(wsUrl);
    client.setToken(token);
    client.connect();

    client.on('price_update', (data: any) => {
      if (data.symbol === symbol) {
        setRealTimePrice(data.data.price);
      }
    });

    setWsClient(client);

    return () => {
      client.disconnect();
    };
  }, [symbol]);

  if (!symbol) {
    return (
      <div className="bg-white shadow rounded-lg p-4">
        <p className="text-sm text-gray-500">Stock symbol not configured</p>
      </div>
    );
  }

  const currentPrice = realTimePrice || price?.price || 0;
  const isLive = wsClient?.isConnected && realTimePrice !== null;

  return (
    <div className="bg-white shadow rounded-lg p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900">{symbol}</h3>
        {isLive && (
          <span className="flex items-center text-xs text-success-600">
            <span className="w-2 h-2 bg-success-500 rounded-full mr-1 animate-pulse"></span>
            Live
          </span>
        )}
      </div>
      {isLoading ? (
        <div className="text-center py-4">
          <div className="inline-block animate-spin rounded-full h-6 w-6 border-b-2 border-primary-600"></div>
        </div>
      ) : (
        <div>
          <p className="text-3xl font-bold text-gray-900">${currentPrice.toFixed(2)}</p>
          {price && (
            <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
              <div>
                <p className="text-gray-500">Volume</p>
                <p className="font-semibold">{price.volume.toLocaleString()}</p>
              </div>
              <div>
                <p className="text-gray-500">Updated</p>
                <p className="font-semibold">{new Date(price.timestamp).toLocaleTimeString()}</p>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}


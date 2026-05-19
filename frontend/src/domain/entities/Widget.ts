/**
 * Domain Entity: Widget
 * Clean Architecture - Domain Layer
 */
export enum WidgetType {
  STOCK_PRICE = 'stock_price',
  ANALYSIS_SUMMARY = 'analysis_summary',
  RECOMMENDATIONS = 'recommendations',
  PORTFOLIO_SUMMARY = 'portfolio_summary',
  MARKET_TRENDS = 'market_trends',
  CUSTOM_CHART = 'custom_chart',
  NEWS_FEED = 'news_feed',
  NEWS_PULSE = 'news_pulse',
}

export interface Widget {
  id: number;
  userId: number;
  widgetType: WidgetType;
  config: WidgetConfig;
  position?: WidgetPosition;
  createdAt: string;
  updatedAt: string;
}

export interface WidgetConfig {
  [key: string]: any;
  stockSymbol?: string;
  stockId?: number;
  chartType?: string;
  period?: string;
}

export interface WidgetPosition {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface WidgetData {
  widgetId: number;
  type: WidgetType;
  config: WidgetConfig;
  data: any;
  error?: string;
  updatedAt: string;
}


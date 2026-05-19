/**
 * Widget Renderer Component
 * Clean Architecture - Presentation Layer
 * Renders appropriate widget component based on widget type
 */
import { Widget, WidgetType } from '@/domain/entities/Widget';
import StockPriceWidget from './StockPriceWidget';
import AnalysisSummaryWidget from './AnalysisSummaryWidget';
import RecommendationsWidget from './RecommendationsWidget';
import NewsFeedWidget from './NewsFeedWidget';
import NewsPulseWidget from './NewsPulseWidget';

interface WidgetRendererProps {
  widget: Widget;
}

export default function WidgetRenderer({ widget }: WidgetRendererProps) {
  switch (widget.widgetType) {
    case WidgetType.STOCK_PRICE:
      return <StockPriceWidget widget={widget} />;
    case WidgetType.ANALYSIS_SUMMARY:
      return <AnalysisSummaryWidget widget={widget} />;
    case WidgetType.RECOMMENDATIONS:
      return <RecommendationsWidget widget={widget} />;
    case WidgetType.PORTFOLIO_SUMMARY:
      return (
        <div className="bg-white shadow rounded-lg p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Portfolio Summary</h3>
          <p className="text-sm text-gray-500">Portfolio widget coming soon...</p>
        </div>
      );
    case WidgetType.MARKET_TRENDS:
      return (
        <div className="bg-white shadow rounded-lg p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Market Trends</h3>
          <p className="text-sm text-gray-500">Market trends widget coming soon...</p>
        </div>
      );
    case WidgetType.CUSTOM_CHART:
      return (
        <div className="bg-white shadow rounded-lg p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Custom Chart</h3>
          <p className="text-sm text-gray-500">Custom chart widget coming soon...</p>
        </div>
      );
    case WidgetType.NEWS_FEED:
      return <NewsFeedWidget widget={widget} />;
    case WidgetType.NEWS_PULSE:
      return <NewsPulseWidget widget={widget} />;
    default:
      return (
        <div className="bg-white shadow rounded-lg p-6">
          <p className="text-sm text-gray-500">Unknown widget type</p>
        </div>
      );
  }
}


/**
 * Risk Profile Page - AI-powered investment profiling
 * User can update anytime, platform adapts automatically
 */
import { useState, useEffect } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { notificationService } from '@/infrastructure/services/NotificationService';
import Button from '@/presentation/components/common/Button';
import { Skeleton } from '@/presentation/components/common/Skeleton';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);

interface RiskProfile {
  id?: number;
  riskTolerance: string;
  investmentGoal: string;
  timeHorizon: string;
  experienceLevel: string;
  annualIncome?: number;
  netWorth?: number;
  liquidAssets?: number;
  monthlySavings?: number;
  preferredSectors?: string;
  avoidSectors?: string;
  esgPreference: boolean;
  dividendPreference: boolean;
  maxLossTolerance?: number;
  volatilityComfort?: number;
  aiRiskScore?: number;
  aiRecommendation?: string;
  aiPortfolioSuggestion?: string;
}

interface AIAnalysis {
  riskScore: number;
  riskCategory: string;
  aiRecommendation: string;
  portfolioAllocation: Record<string, number>;
  recommendedStocks: Array<any>;
  screenersForYou: string[];
}

const RISK_TOLERANCES = [
  { value: 'very_conservative', label: '🛡️ Very Conservative', desc: 'Minimal risk, stable returns' },
  { value: 'conservative', label: '🔒 Conservative', desc: 'Low risk, steady growth' },
  { value: 'moderate', label: '⚖️ Moderate', desc: 'Balanced risk/reward' },
  { value: 'aggressive', label: '🚀 Aggressive', desc: 'Higher risk for higher returns' },
  { value: 'very_aggressive', label: '🔥 Very Aggressive', desc: 'Maximum risk tolerance' },
];

const INVESTMENT_GOALS = [
  { value: 'capital_preservation', label: 'Capital Preservation', desc: 'Protect principal' },
  { value: 'income', label: 'Income', desc: 'Generate regular dividends' },
  { value: 'balanced', label: 'Balanced', desc: 'Mix of growth and income' },
  { value: 'growth', label: 'Growth', desc: 'Long-term appreciation' },
  { value: 'aggressive_growth', label: 'Aggressive Growth', desc: 'Maximum growth' },
  { value: 'speculation', label: 'Speculation', desc: 'Short-term trading' },
];

const TIME_HORIZONS = [
  { value: 'short', label: 'Short Term', desc: 'Less than 1 year' },
  { value: 'medium', label: 'Medium Term', desc: '1-5 years' },
  { value: 'long', label: 'Long Term', desc: '5-10 years' },
  { value: 'very_long', label: 'Very Long Term', desc: '10+ years' },
];

const EXPERIENCE_LEVELS = [
  { value: 'beginner', label: '🌱 Beginner', desc: 'New to investing' },
  { value: 'intermediate', label: '📈 Intermediate', desc: 'Some experience' },
  { value: 'advanced', label: '💼 Advanced', desc: 'Experienced investor' },
  { value: 'expert', label: '🏆 Expert', desc: 'Professional level' },
];

const SECTORS = [
  'Technology', 'Healthcare', 'Finance', 'Energy', 'Consumer Discretionary',
  'Consumer Staples', 'Industrials', 'Materials', 'Real Estate', 'Utilities', 'Communication'
];

export default function RiskProfilePage() {
  useAuth('/login');
  const router = useRouter();
  const queryClient = useQueryClient();
  
  const [formData, setFormData] = useState<Partial<RiskProfile>>({
    riskTolerance: 'moderate',
    investmentGoal: 'growth',
    timeHorizon: 'medium',
    experienceLevel: 'beginner',
    esgPreference: false,
    dividendPreference: false,
  });
  
  const [showAnalysis, setShowAnalysis] = useState(false);
  const [savedAnalysis, setSavedAnalysis] = useState<Partial<AIAnalysis> | null>(null);

  // Fetch existing profile with saved analysis
  const { data: profile, isLoading } = useQuery<RiskProfile | null>({
    queryKey: ['riskProfile'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/risk-profile/');
      if (!response.data) return null;
      return {
        id: response.data.id,
        riskTolerance: response.data.risk_tolerance,
        investmentGoal: response.data.investment_goal,
        timeHorizon: response.data.time_horizon,
        experienceLevel: response.data.experience_level,
        annualIncome: response.data.annual_income,
        netWorth: response.data.net_worth,
        liquidAssets: response.data.liquid_assets,
        monthlySavings: response.data.monthly_savings,
        preferredSectors: response.data.preferred_sectors,
        avoidSectors: response.data.avoid_sectors,
        esgPreference: response.data.esg_preference,
        dividendPreference: response.data.dividend_preference,
        maxLossTolerance: response.data.max_loss_tolerance,
        volatilityComfort: response.data.volatility_comfort,
        aiRiskScore: response.data.ai_risk_score,
        aiRecommendation: response.data.ai_recommendation,
        aiPortfolioSuggestion: response.data.ai_portfolio_suggestion,
      };
    },
  });

  // Update form when profile loads and restore saved analysis
  useEffect(() => {
    if (profile) {
      setFormData(profile);

      // If there's saved AI analysis, restore it
      if (profile.aiRiskScore && profile.aiRecommendation) {
        // Parse portfolio allocation from saved string
        let portfolioAllocation: Record<string, number> = {};
        if (profile.aiPortfolioSuggestion) {
          try {
            // It's stored as a stringified dict like "{'bonds': 25, 'large_cap': 30, ...}"
            const cleaned = profile.aiPortfolioSuggestion
              .replace(/'/g, '"'); // Convert Python dict to JSON
            portfolioAllocation = JSON.parse(cleaned);
          } catch (e) {
            // Default allocation
            portfolioAllocation = { bonds: 25, large_cap: 30, mid_cap: 15, small_cap: 10, international: 15, alternatives: 0, cash: 5 };
          }
        }

        // Determine risk category from score
        const riskCategory = profile.aiRiskScore < 30 ? 'Conservative'
          : profile.aiRiskScore < 60 ? 'Moderate'
          : 'Aggressive';

        setSavedAnalysis({
          riskScore: profile.aiRiskScore,
          riskCategory,
          aiRecommendation: profile.aiRecommendation,
          portfolioAllocation,
          recommendedStocks: [], // Will be fetched fresh if needed
          screenersForYou: [], // Will be fetched fresh if needed
        });
      }
    }
  }, [profile]);

  // Save profile mutation
  const saveMutation = useMutation({
    mutationFn: async (data: Partial<RiskProfile>) => {
      const payload = {
        risk_tolerance: data.riskTolerance,
        investment_goal: data.investmentGoal,
        time_horizon: data.timeHorizon,
        experience_level: data.experienceLevel,
        annual_income: data.annualIncome,
        net_worth: data.netWorth,
        liquid_assets: data.liquidAssets,
        monthly_savings: data.monthlySavings,
        preferred_sectors: data.preferredSectors,
        avoid_sectors: data.avoidSectors,
        esg_preference: data.esgPreference,
        dividend_preference: data.dividendPreference,
        max_loss_tolerance: data.maxLossTolerance,
        volatility_comfort: data.volatilityComfort,
      };
      const response = await apiClient.instance.post('/risk-profile/', payload);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['riskProfile'] });
      queryClient.invalidateQueries({ queryKey: ['signals'] });
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
      notificationService.success('Risk profile updated! Platform will adapt to your preferences.');
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Failed to save profile');
    },
  });

  // AI Analysis mutation with force_regenerate option
  const analysisMutation = useMutation<AIAnalysis>({
    mutationFn: async (forceRegenerate: boolean = false) => {
      const response = await apiClient.instance.post('/risk-profile/analyze', {
        include_stock_recommendations: true,
        include_portfolio_allocation: true,
        force_regenerate: forceRegenerate,
      });
      // Parse portfolio allocation - ensure it's a proper object with number values
      let portfolioAllocation: Record<string, number> = {};
      if (response.data.portfolio_allocation) {
        if (typeof response.data.portfolio_allocation === 'string') {
          try {
            const cleaned = response.data.portfolio_allocation.replace(/'/g, '"');
            portfolioAllocation = JSON.parse(cleaned);
          } catch (e) {
            console.error('Failed to parse portfolio_allocation:', e);
          }
        } else if (typeof response.data.portfolio_allocation === 'object') {
          // Ensure all values are numbers
          portfolioAllocation = Object.fromEntries(
            Object.entries(response.data.portfolio_allocation).map(([key, value]) => [
              key,
              typeof value === 'number' ? value : typeof value === 'string' ? parseFloat(value) || 0 : 0
            ])
          );
        }
      }

      return {
        riskScore: response.data.risk_score,
        riskCategory: response.data.risk_category,
        aiRecommendation: response.data.ai_recommendation,
        portfolioAllocation,
        recommendedStocks: response.data.recommended_stocks || [],
        screenersForYou: response.data.screeners_for_you || [],
      };
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['riskProfile'] });
      setShowAnalysis(true);
      // Update saved analysis with fresh data
      setSavedAnalysis(data);
      notificationService.success('AI analysis complete!');
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Analysis failed');
    },
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await saveMutation.mutateAsync(formData);
  };

  const handleAnalyze = async (forceRegenerate: boolean = false) => {
    if (!profile?.id) {
      await saveMutation.mutateAsync(formData);
    }
    await analysisMutation.mutateAsync(forceRegenerate);
  };

  if (isLoading) {
    return (
      <MainLayout>
        <div className="min-h-screen bg-gradient-to-b from-slate-900 to-slate-800 py-8">
          <div className="max-w-4xl mx-auto px-4">
            <Skeleton className="h-12 w-64 mb-8 bg-slate-700" />
            <Skeleton className="h-96 w-full bg-slate-700" />
          </div>
        </div>
      </MainLayout>
    );
  }

  return (
    <MainLayout>
      <div className="min-h-screen bg-gradient-to-b from-slate-900 to-slate-800 py-8">
        <div className="max-w-4xl mx-auto px-4">
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-white flex items-center gap-3">
              🎯 Risk Profile
            </h1>
            <p className="text-slate-400 mt-2">
              Update your profile anytime - the entire platform adapts to your preferences
            </p>
          </div>

          {/* AI Score Banner */}
          {profile?.aiRiskScore && (
            <div className="mb-8 bg-gradient-to-r from-indigo-600 to-purple-600 rounded-xl p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-white/80 text-sm">Your AI Risk Score</p>
                  <p className="text-4xl font-bold text-white">{profile.aiRiskScore}/100</p>
                </div>
                <div className="text-right">
                  <p className="text-white/80 text-sm">Profile Type</p>
                  <p className="text-xl font-semibold text-white capitalize">
                    {profile.riskTolerance.replace('_', ' ')}
                  </p>
                </div>
              </div>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-8">
            {/* Risk Tolerance */}
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              <h2 className="text-lg font-semibold text-white mb-4">🎚️ Risk Tolerance</h2>
              <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
                {RISK_TOLERANCES.map((option) => (
                  <button
                    key={option.value}
                    type="button"
                    onClick={() => setFormData({ ...formData, riskTolerance: option.value })}
                    className={`p-4 rounded-lg border-2 transition-all text-left ${
                      formData.riskTolerance === option.value
                        ? 'border-indigo-500 bg-indigo-500/20'
                        : 'border-slate-600 hover:border-slate-500'
                    }`}
                  >
                    <p className="text-white font-medium text-sm">{option.label}</p>
                    <p className="text-slate-400 text-xs mt-1">{option.desc}</p>
                  </button>
                ))}
              </div>
            </div>

            {/* Investment Goal */}
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              <h2 className="text-lg font-semibold text-white mb-4">🎯 Investment Goal</h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                {INVESTMENT_GOALS.map((option) => (
                  <button
                    key={option.value}
                    type="button"
                    onClick={() => setFormData({ ...formData, investmentGoal: option.value })}
                    className={`p-4 rounded-lg border-2 transition-all text-left ${
                      formData.investmentGoal === option.value
                        ? 'border-emerald-500 bg-emerald-500/20'
                        : 'border-slate-600 hover:border-slate-500'
                    }`}
                  >
                    <p className="text-white font-medium">{option.label}</p>
                    <p className="text-slate-400 text-sm">{option.desc}</p>
                  </button>
                ))}
              </div>
            </div>

            {/* Time Horizon & Experience */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
                <h2 className="text-lg font-semibold text-white mb-4">⏳ Time Horizon</h2>
                <div className="space-y-2">
                  {TIME_HORIZONS.map((option) => (
                    <button
                      key={option.value}
                      type="button"
                      onClick={() => setFormData({ ...formData, timeHorizon: option.value })}
                      className={`w-full p-3 rounded-lg border-2 transition-all text-left flex justify-between ${
                        formData.timeHorizon === option.value
                          ? 'border-amber-500 bg-amber-500/20'
                          : 'border-slate-600 hover:border-slate-500'
                      }`}
                    >
                      <span className="text-white">{option.label}</span>
                      <span className="text-slate-400 text-sm">{option.desc}</span>
                    </button>
                  ))}
                </div>
              </div>

              <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
                <h2 className="text-lg font-semibold text-white mb-4">📊 Experience Level</h2>
                <div className="space-y-2">
                  {EXPERIENCE_LEVELS.map((option) => (
                    <button
                      key={option.value}
                      type="button"
                      onClick={() => setFormData({ ...formData, experienceLevel: option.value })}
                      className={`w-full p-3 rounded-lg border-2 transition-all text-left flex justify-between ${
                        formData.experienceLevel === option.value
                          ? 'border-cyan-500 bg-cyan-500/20'
                          : 'border-slate-600 hover:border-slate-500'
                      }`}
                    >
                      <span className="text-white">{option.label}</span>
                      <span className="text-slate-400 text-sm">{option.desc}</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* Financial Info */}
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              <h2 className="text-lg font-semibold text-white mb-4">💰 Financial Situation (Optional)</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-slate-400 mb-1">Annual Income ($)</label>
                  <input
                    type="number"
                    value={formData.annualIncome || ''}
                    onChange={(e) => setFormData({ ...formData, annualIncome: parseFloat(e.target.value) || undefined })}
                    className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white"
                    placeholder="100000"
                  />
                </div>
                <div>
                  <label className="block text-sm text-slate-400 mb-1">Monthly Savings ($)</label>
                  <input
                    type="number"
                    value={formData.monthlySavings || ''}
                    onChange={(e) => setFormData({ ...formData, monthlySavings: parseFloat(e.target.value) || undefined })}
                    className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white"
                    placeholder="2000"
                  />
                </div>
                <div>
                  <label className="block text-sm text-slate-400 mb-1">Max Loss Tolerance (%)</label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={formData.maxLossTolerance || ''}
                    onChange={(e) => setFormData({ ...formData, maxLossTolerance: parseFloat(e.target.value) || undefined })}
                    className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-white"
                    placeholder="20"
                  />
                </div>
                <div>
                  <label className="block text-sm text-slate-400 mb-1">Volatility Comfort (1-10)</label>
                  <input
                    type="range"
                    min="1"
                    max="10"
                    value={formData.volatilityComfort || 5}
                    onChange={(e) => setFormData({ ...formData, volatilityComfort: parseInt(e.target.value) })}
                    className="w-full"
                  />
                  <div className="flex justify-between text-xs text-slate-500">
                    <span>Low</span>
                    <span className="text-white font-bold">{formData.volatilityComfort || 5}</span>
                    <span>High</span>
                  </div>
                </div>
              </div>
            </div>

            {/* Preferences */}
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              <h2 className="text-lg font-semibold text-white mb-4">⚙️ Preferences</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <label className="block text-sm text-slate-400 mb-2">Preferred Sectors</label>
                  <div className="flex flex-wrap gap-2">
                    {SECTORS.map((sector) => (
                      <button
                        key={sector}
                        type="button"
                        onClick={() => {
                          const current = formData.preferredSectors?.split(',').filter(Boolean) || [];
                          const updated = current.includes(sector)
                            ? current.filter(s => s !== sector)
                            : [...current, sector];
                          setFormData({ ...formData, preferredSectors: updated.join(',') });
                        }}
                        className={`px-3 py-1 rounded-full text-sm transition-all ${
                          formData.preferredSectors?.includes(sector)
                            ? 'bg-emerald-500 text-white'
                            : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                        }`}
                      >
                        {sector}
                      </button>
                    ))}
                  </div>
                </div>
                <div>
                  <label className="block text-sm text-slate-400 mb-2">Sectors to Avoid</label>
                  <div className="flex flex-wrap gap-2">
                    {SECTORS.map((sector) => (
                      <button
                        key={sector}
                        type="button"
                        onClick={() => {
                          const current = formData.avoidSectors?.split(',').filter(Boolean) || [];
                          const updated = current.includes(sector)
                            ? current.filter(s => s !== sector)
                            : [...current, sector];
                          setFormData({ ...formData, avoidSectors: updated.join(',') });
                        }}
                        className={`px-3 py-1 rounded-full text-sm transition-all ${
                          formData.avoidSectors?.includes(sector)
                            ? 'bg-red-500 text-white'
                            : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                        }`}
                      >
                        {sector}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
              
              <div className="flex gap-6 mt-6">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formData.esgPreference}
                    onChange={(e) => setFormData({ ...formData, esgPreference: e.target.checked })}
                    className="w-5 h-5 rounded border-slate-600 bg-slate-900 text-emerald-500"
                  />
                  <span className="text-white">🌱 ESG/Sustainable Investing</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formData.dividendPreference}
                    onChange={(e) => setFormData({ ...formData, dividendPreference: e.target.checked })}
                    className="w-5 h-5 rounded border-slate-600 bg-slate-900 text-emerald-500"
                  />
                  <span className="text-white">💵 Dividend Stocks</span>
                </label>
              </div>
            </div>

            {/* Actions */}
            <div className="flex gap-4">
              <Button
                type="submit"
                variant="primary"
                isLoading={saveMutation.isPending}
                className="flex-1"
              >
                💾 Save Profile
              </Button>
              <Button
                type="button"
                variant="secondary"
                onClick={() => handleAnalyze(false)}
                isLoading={analysisMutation.isPending}
                className="flex-1"
              >
                🤖 Get AI Analysis
              </Button>
              {savedAnalysis && (
                <Button
                  type="button"
                  variant="primary"
                  onClick={() => handleAnalyze(true)}
                  isLoading={analysisMutation.isPending}
                  className="flex-1 bg-gradient-to-r from-indigo-600 to-purple-600"
                >
                  🔄 Update Analysis
                </Button>
              )}
            </div>
          </form>

          {/* AI Analysis Results - show fresh analysis or saved analysis */}
          {(() => {
            const analysisData = (showAnalysis && analysisMutation.data) ? analysisMutation.data : savedAnalysis;
            const isSavedAnalysis = !showAnalysis && !!savedAnalysis;

            if (!analysisData) return null;

            return (
              <div className="mt-8 bg-gradient-to-br from-indigo-900/50 to-purple-900/50 rounded-xl p-6 border border-indigo-500/30">
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-xl font-bold text-white flex items-center gap-2">
                    🤖 AI Analysis Results
                  </h2>
                  {isSavedAnalysis && (
                    <span className="text-xs text-indigo-300 bg-indigo-500/20 px-2 py-1 rounded">
                      Saved Analysis • Click "Get AI Analysis" for fresh results
                    </span>
                  )}
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                  <div className="bg-slate-800/50 rounded-lg p-4 text-center">
                    <p className="text-slate-400 text-sm">Risk Score</p>
                    <p className="text-4xl font-bold text-white">{analysisData.riskScore}</p>
                    <p className="text-indigo-400">{analysisData.riskCategory}</p>
                  </div>

                  {analysisData.portfolioAllocation && Object.keys(analysisData.portfolioAllocation).length > 0 && (
                    <div className="bg-slate-800/50 rounded-lg p-4">
                      <p className="text-slate-400 text-sm mb-2">Portfolio Allocation</p>
                      {Object.entries(analysisData.portfolioAllocation)
                        .filter(([_, value]) => typeof value === 'number')
                        .map(([key, value]) => (
                          <div key={key} className="flex justify-between text-sm mb-1">
                            <span className="text-white capitalize">{key.replace('_', ' ')}</span>
                            <span className="text-indigo-400 font-mono">{Number(value).toFixed(1)}%</span>
                          </div>
                        ))}
                    </div>
                  )}

                  {analysisData.screenersForYou && analysisData.screenersForYou.length > 0 && (
                    <div className="bg-slate-800/50 rounded-lg p-4">
                      <p className="text-slate-400 text-sm mb-2">Screeners For You</p>
                      {analysisData.screenersForYou.map((screener) => (
                        <span key={screener} className="inline-block bg-indigo-500/30 text-indigo-300 px-2 py-1 rounded text-xs mr-1 mb-1">
                          {screener}
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                <div className="bg-slate-800/50 rounded-lg p-4 mb-6">
                  <p className="text-slate-400 text-sm mb-2">AI Recommendation</p>
                  <p className="text-white whitespace-pre-line">{analysisData.aiRecommendation}</p>
                </div>

                {analysisData.recommendedStocks && analysisData.recommendedStocks.length > 0 && (
                  <div>
                    <p className="text-slate-400 text-sm mb-2">Recommended Stocks Based on Your Profile</p>
                    <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                      {analysisData.recommendedStocks.slice(0, 10).map((stock: any, i: number) => (
                        <button
                          key={i}
                          onClick={() => router.push(`/stocks/${stock.symbol}`)}
                          className="bg-slate-800 hover:bg-slate-700 rounded-lg p-3 text-left transition-colors"
                        >
                          <p className="text-white font-bold">{stock.symbol}</p>
                          <p className="text-slate-400 text-xs truncate">{stock.name}</p>
                          <p className={`text-sm ${stock.change_percent >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                            {stock.change_percent >= 0 ? '+' : ''}{stock.change_percent?.toFixed(2)}%
                          </p>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })()}
        </div>
      </div>
    </MainLayout>
  );
}


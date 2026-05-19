/**
 * Admin Dashboard - User Management & System Stats
 * Only accessible to admin users
 */
import { useState } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import Button from '@/presentation/components/common/Button';
import { notificationService } from '@/infrastructure/services/NotificationService';
import { Skeleton } from '@/presentation/components/common/Skeleton';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);

interface User {
  id: number;
  email: string;
  role: string;
  balance: number | null;
  totalDeposited: number | null;
  positionsCount: number;
  analysesCount: number;
  createdAt: string;
}

interface LLMUsageRow {
  provider: string;
  model: string;
  operation: string;
  tokens: Record<string, number>;
  total_tokens: number;
  cost_usd: number;
  calls: number;
  errors: number;
}

interface LLMUsage {
  window: string;
  total_tokens: number;
  total_cost_usd: number;
  total_calls: number;
  error_calls: number;
  breakdown: LLMUsageRow[];
  error?: string;
}

interface SystemStats {
  totalUsers: number;
  totalAnalyses: number;
  rateLimits: Record<string, { limit: number; used: number; remaining: number; error?: string }>;
  llmUsage?: LLMUsage;
}

export default function AdminPage() {
  useAuth('/login');
  const router = useRouter();
  const queryClient = useQueryClient();

  const [selectedUser, setSelectedUser] = useState<User | null>(null);
  const [adjustAmount, setAdjustAmount] = useState('');
  const [adjustReason, setAdjustReason] = useState('');
  const [showAdjustModal, setShowAdjustModal] = useState(false);
  const [newRole, setNewRole] = useState('');
  const [llmWindow, setLlmWindow] = useState<'1h' | '24h' | '7d'>('24h');

  // Fetch system stats — refetch when the LLM window changes
  const { data: stats, isLoading: statsLoading } = useQuery<SystemStats>({
    queryKey: ['admin', 'stats', llmWindow],
    queryFn: async () => {
      const response = await apiClient.instance.get('/admin/stats', {
        params: { window: llmWindow },
      });
      return {
        totalUsers: response.data.total_users,
        totalAnalyses: response.data.total_analyses,
        rateLimits: response.data.rate_limits,
        llmUsage: response.data.llm_usage as LLMUsage | undefined,
      };
    },
    refetchInterval: 30_000,
  });

  // Fetch users with details
  const { data: users, isLoading: usersLoading, error: usersError } = useQuery<User[]>({
    queryKey: ['admin', 'users'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/admin/users/detailed');
      return response.data.map((u: any) => ({
        id: u.id,
        email: u.email,
        role: u.role,
        balance: u.balance ? parseFloat(u.balance) : null,
        totalDeposited: u.total_deposited ? parseFloat(u.total_deposited) : null,
        positionsCount: u.positions_count,
        analysesCount: u.analyses_count,
        createdAt: u.created_at,
      }));
    },
  });

  // Adjust balance mutation
  const adjustBalanceMutation = useMutation({
    mutationFn: async (data: { userId: number; amount: number; reason: string }) => {
      const response = await apiClient.instance.post(`/admin/users/${data.userId}/adjust-balance`, {
        user_id: data.userId,
        amount: data.amount,
        reason: data.reason,
      });
      return response.data;
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'users'] });
      notificationService.success(data.message);
      setShowAdjustModal(false);
      setAdjustAmount('');
      setAdjustReason('');
      setSelectedUser(null);
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Failed to adjust balance');
    },
  });

  // Update role mutation
  const updateRoleMutation = useMutation({
    mutationFn: async (data: { userId: number; role: string }) => {
      const response = await apiClient.instance.patch(`/admin/users/${data.userId}/role?new_role=${data.role}`);
      return response.data;
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'users'] });
      notificationService.success(data.message);
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Failed to update role');
    },
  });

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
    }).format(value);
  };

  const getRoleColor = (role: string) => {
    switch (role.toUpperCase()) {
      case 'ADMIN': return 'bg-amber-500/20 text-amber-400 border-amber-500/30';
      case 'PREMIUM': return 'bg-purple-500/20 text-purple-400 border-purple-500/30';
      default: return 'bg-slate-500/20 text-slate-400 border-slate-500/30';
    }
  };

  const handleAdjustBalance = () => {
    if (!selectedUser || !adjustAmount) return;
    const amount = parseFloat(adjustAmount);
    if (isNaN(amount) || amount === 0) {
      notificationService.error('Please enter a valid amount');
      return;
    }
    adjustBalanceMutation.mutate({
      userId: selectedUser.id,
      amount,
      reason: adjustReason || 'Admin adjustment',
    });
  };

  // Check if user is not admin
  if (usersError) {
    return (
      <MainLayout>
        <div className="min-h-screen bg-gradient-to-b from-slate-900 to-slate-800 flex items-center justify-center">
          <div className="text-center">
            <div className="text-6xl mb-4">🔒</div>
            <h2 className="text-2xl font-bold text-white mb-2">Access Denied</h2>
            <p className="text-slate-400 mb-6">You don't have permission to view this page</p>
            <Button onClick={() => router.push('/dashboard')} variant="primary">
              Go to Dashboard
            </Button>
          </div>
        </div>
      </MainLayout>
    );
  }

  return (
    <MainLayout>
      <div className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-900 to-slate-800 py-8">
        <div className="max-w-7xl mx-auto px-4">
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-white flex items-center gap-3">
              👑 Admin Dashboard
            </h1>
            <p className="text-slate-400 mt-1">Manage users, balances, and system settings</p>
          </div>

          {/* System Stats */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Total Users</p>
              {statsLoading ? (
                <Skeleton className="h-8 w-16 bg-slate-700 mt-2" />
              ) : (
                <p className="text-3xl font-bold text-white">{stats?.totalUsers || 0}</p>
              )}
            </div>
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Total Analyses</p>
              {statsLoading ? (
                <Skeleton className="h-8 w-16 bg-slate-700 mt-2" />
              ) : (
                <p className="text-3xl font-bold text-white">{stats?.totalAnalyses || 0}</p>
              )}
            </div>
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Admin Users</p>
              <p className="text-3xl font-bold text-amber-400">
                {users?.filter(u => u.role === 'admin').length || 0}
              </p>
            </div>
            <div className="bg-slate-800/50 rounded-xl p-6 border border-slate-700/50">
              <p className="text-slate-400 text-sm">Premium Users</p>
              <p className="text-3xl font-bold text-purple-400">
                {users?.filter(u => u.role === 'premium').length || 0}
              </p>
            </div>
          </div>

          {/* Users Table */}
          <div className="bg-slate-800/50 rounded-xl border border-slate-700/50 overflow-hidden">
            <div className="p-6 border-b border-slate-700/50">
              <h2 className="text-xl font-semibold text-white">User Management</h2>
            </div>

            {usersLoading ? (
              <div className="p-6 space-y-4">
                {[1, 2, 3, 4, 5].map((i) => (
                  <Skeleton key={i} className="h-16 w-full bg-slate-700" />
                ))}
              </div>
            ) : users && users.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="bg-slate-700/30">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">User</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">Role</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">Balance</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">Positions</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">Analyses</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">Joined</th>
                      <th className="px-6 py-3 text-right text-xs font-medium text-slate-400 uppercase tracking-wider">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-700/50">
                    {users.map((user) => (
                      <tr key={user.id} className="hover:bg-slate-700/20">
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div>
                            <p className="text-white font-medium">{user.email}</p>
                            <p className="text-slate-500 text-sm">ID: {user.id}</p>
                          </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <select
                            value={user.role}
                            onChange={(e) => {
                              if (e.target.value !== user.role) {
                                updateRoleMutation.mutate({ userId: user.id, role: e.target.value });
                              }
                            }}
                            className={`px-3 py-1 rounded-full text-sm font-medium border ${getRoleColor(user.role)} bg-transparent cursor-pointer`}
                          >
                            <option value="free">FREE</option>
                            <option value="premium">PREMIUM</option>
                            <option value="admin">ADMIN</option>
                          </select>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <p className="text-white font-mono">
                            {user.balance !== null ? formatCurrency(user.balance) : 'No wallet'}
                          </p>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-slate-300">
                          {user.positionsCount}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-slate-300">
                          {user.analysesCount}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-slate-400 text-sm">
                          {new Date(user.createdAt).toLocaleDateString()}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-right">
                          <button
                            onClick={() => {
                              setSelectedUser(user);
                              setShowAdjustModal(true);
                            }}
                            className="text-indigo-400 hover:text-indigo-300 text-sm font-medium"
                          >
                            Adjust Balance
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-12 text-center">
                <p className="text-slate-400">No users found</p>
              </div>
            )}
          </div>

          {/* LLM Rate Limits — user-initiated hourly quota (Redis-backed) */}
          {stats?.rateLimits && Object.keys(stats.rateLimits).length > 0 && (
            <div className="mt-8 bg-slate-800/50 rounded-xl border border-slate-700/50 p-6">
              <div className="flex items-baseline justify-between mb-4">
                <h2 className="text-xl font-semibold text-white">LLM Rate Limits</h2>
                <p className="text-xs text-slate-500">User-initiated only · hourly window</p>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                {Object.entries(stats.rateLimits).map(([provider, limits]) => (
                  <div key={provider} className="bg-slate-700/30 rounded-lg p-4">
                    <p className="text-white font-medium capitalize mb-2">{provider}</p>
                    {'error' in limits && limits.error ? (
                      <p className="text-red-400 text-sm">{limits.error}</p>
                    ) : (
                      <>
                        <div className="flex justify-between text-sm mb-1">
                          <span className="text-slate-400">Used:</span>
                          <span className="text-white">{limits.used} / {limits.limit}</span>
                        </div>
                        <div className="w-full bg-slate-600 rounded-full h-2">
                          <div
                            className={`rounded-full h-2 ${limits.used / limits.limit > 0.8 ? 'bg-red-500' : 'bg-emerald-500'}`}
                            style={{ width: `${(limits.used / limits.limit) * 100}%` }}
                          />
                        </div>
                      </>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* LLM Usage (Prometheus) — system-wide, includes background jobs */}
          {stats?.llmUsage && !stats.llmUsage.error && (
            <div className="mt-8 bg-slate-800/50 rounded-xl border border-slate-700/50 p-6">
              <div className="flex items-baseline justify-between mb-4">
                <h2 className="text-xl font-semibold text-white">LLM Usage</h2>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-slate-500">Window:</span>
                  {(['1h', '24h', '7d'] as const).map((w) => (
                    <button
                      key={w}
                      type="button"
                      onClick={() => setLlmWindow(w)}
                      className={`px-3 py-1 text-xs rounded-md font-medium ${
                        llmWindow === w
                          ? 'bg-indigo-500 text-white'
                          : 'bg-slate-700/50 text-slate-300 hover:bg-slate-700'
                      }`}
                    >
                      {w}
                    </button>
                  ))}
                </div>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                <div className="bg-slate-700/30 rounded-lg p-4">
                  <p className="text-slate-400 text-xs uppercase">Total Tokens</p>
                  <p className="text-2xl font-bold text-white font-mono">
                    {stats.llmUsage.total_tokens.toLocaleString()}
                  </p>
                </div>
                <div className="bg-slate-700/30 rounded-lg p-4">
                  <p className="text-slate-400 text-xs uppercase">Cost (USD)</p>
                  <p className="text-2xl font-bold text-emerald-300 font-mono">
                    ${stats.llmUsage.total_cost_usd.toFixed(4)}
                  </p>
                </div>
                <div className="bg-slate-700/30 rounded-lg p-4">
                  <p className="text-slate-400 text-xs uppercase">Calls</p>
                  <p className="text-2xl font-bold text-white font-mono">
                    {stats.llmUsage.total_calls.toLocaleString()}
                  </p>
                </div>
                <div className="bg-slate-700/30 rounded-lg p-4">
                  <p className="text-slate-400 text-xs uppercase">Errors</p>
                  <p
                    className={`text-2xl font-bold font-mono ${
                      stats.llmUsage.error_calls > 0 ? 'text-red-400' : 'text-white'
                    }`}
                  >
                    {stats.llmUsage.error_calls.toLocaleString()}
                  </p>
                </div>
              </div>

              {stats.llmUsage.breakdown.length > 0 ? (
                <div className="overflow-x-auto rounded-lg border border-slate-700">
                  <table className="w-full text-sm">
                    <thead className="bg-slate-700/50 text-slate-300">
                      <tr>
                        <th className="px-3 py-2 text-left">Provider</th>
                        <th className="px-3 py-2 text-left">Model</th>
                        <th className="px-3 py-2 text-left">Operation</th>
                        <th className="px-3 py-2 text-right">Input</th>
                        <th className="px-3 py-2 text-right">Output</th>
                        <th className="px-3 py-2 text-right">Cache Read</th>
                        <th className="px-3 py-2 text-right">Calls</th>
                        <th className="px-3 py-2 text-right">Cost (USD)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {stats.llmUsage.breakdown.map((row) => (
                        <tr
                          key={`${row.provider}/${row.model}/${row.operation}`}
                          className="border-t border-slate-700/50"
                        >
                          <td className="px-3 py-2 text-white capitalize">{row.provider}</td>
                          <td className="px-3 py-2 text-slate-200 font-mono text-xs">{row.model}</td>
                          <td className="px-3 py-2 text-slate-300">{row.operation}</td>
                          <td className="px-3 py-2 text-right text-slate-200 font-mono">
                            {(row.tokens.input ?? 0).toLocaleString()}
                          </td>
                          <td className="px-3 py-2 text-right text-slate-200 font-mono">
                            {(row.tokens.output ?? 0).toLocaleString()}
                          </td>
                          <td className="px-3 py-2 text-right text-slate-400 font-mono">
                            {(row.tokens.cache_read ?? 0).toLocaleString()}
                          </td>
                          <td className="px-3 py-2 text-right text-slate-200 font-mono">
                            {row.calls.toLocaleString()}
                            {row.errors > 0 && (
                              <span className="text-red-400 text-xs"> ({row.errors} err)</span>
                            )}
                          </td>
                          <td className="px-3 py-2 text-right text-emerald-300 font-mono">
                            ${row.cost_usd.toFixed(4)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-sm text-slate-500">
                  No LLM calls recorded in this window. Trigger an analysis or wait for the next
                  signal cycle.
                </p>
              )}
              <p className="text-xs text-slate-500 mt-3">
                Source: Prometheus · sample interval 15s · refresh 30s
              </p>
            </div>
          )}
          {stats?.llmUsage?.error && (
            <div className="mt-8 bg-slate-800/50 rounded-xl border border-red-500/30 p-6">
              <h2 className="text-xl font-semibold text-white mb-2">LLM Usage</h2>
              <p className="text-sm text-red-300">
                Could not reach Prometheus: {stats.llmUsage.error}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Adjust Balance Modal */}
      {showAdjustModal && selectedUser && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50">
          <div className="bg-slate-800 rounded-2xl p-8 max-w-lg w-full mx-4 border border-slate-700">
            <h2 className="text-2xl font-bold text-white mb-6">Adjust Balance</h2>

            <div className="bg-slate-700/50 rounded-lg p-4 mb-6">
              <p className="text-slate-400 text-sm">User</p>
              <p className="text-white font-medium">{selectedUser.email}</p>
              <p className="text-slate-400 text-sm mt-2">Current Balance</p>
              <p className="text-2xl font-bold text-white font-mono">
                {selectedUser.balance !== null ? formatCurrency(selectedUser.balance) : 'No wallet'}
              </p>
            </div>

            <div className="mb-4">
              <label className="block text-sm text-slate-400 mb-2">
                Amount (positive to add, negative to subtract)
              </label>
              <div className="relative">
                <span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 text-xl">$</span>
                <input
                  type="number"
                  value={adjustAmount}
                  onChange={(e) => setAdjustAmount(e.target.value)}
                  placeholder="1000 or -500"
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg pl-10 pr-4 py-3 text-white text-xl font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <div className="mb-6">
              <label className="block text-sm text-slate-400 mb-2">Reason</label>
              <input
                type="text"
                value={adjustReason}
                onChange={(e) => setAdjustReason(e.target.value)}
                placeholder="Reason for adjustment..."
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-indigo-500"
              />
            </div>

            {/* Quick buttons */}
            <div className="flex gap-2 mb-6">
              {[1000, 5000, 10000, -1000].map((amount) => (
                <button
                  key={amount}
                  onClick={() => setAdjustAmount(amount.toString())}
                  className={`flex-1 py-2 rounded-lg text-sm font-medium transition-colors ${
                    amount < 0
                      ? 'bg-red-500/20 text-red-400 hover:bg-red-500/30'
                      : 'bg-emerald-500/20 text-emerald-400 hover:bg-emerald-500/30'
                  }`}
                >
                  {amount < 0 ? '' : '+'}${Math.abs(amount).toLocaleString()}
                </button>
              ))}
            </div>

            <div className="flex gap-3">
              <Button
                onClick={handleAdjustBalance}
                variant="primary"
                className="flex-1"
                disabled={adjustBalanceMutation.isPending || !adjustAmount}
              >
                {adjustBalanceMutation.isPending ? 'Processing...' : 'Adjust Balance'}
              </Button>
              <Button
                onClick={() => {
                  setShowAdjustModal(false);
                  setAdjustAmount('');
                  setAdjustReason('');
                  setSelectedUser(null);
                }}
                variant="secondary"
                className="flex-1"
              >
                Cancel
              </Button>
            </div>
          </div>
        </div>
      )}
    </MainLayout>
  );
}

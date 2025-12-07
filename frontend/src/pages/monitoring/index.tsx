/**
 * Monitoring Dashboard Page
 * Clean Architecture - Presentation Layer
 * Loki Logs and Alerts Viewer
 */
import { useState, useEffect } from 'react';
import { useRouter } from 'next/router';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { MonitoringRepository } from '@/infrastructure/repositories/MonitoringRepository';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { Log, LogLevel, LogStats } from '@/domain/entities/Log';
import { useQuery } from '@tanstack/react-query';
import { useAuthStore } from '@/application/stores/authStore';
import { UserRole } from '@/domain/entities/User';
import Button from '@/presentation/components/common/Button';
import LoadingSpinner from '@/presentation/components/common/LoadingSpinner';
import ErrorMessage from '@/presentation/components/common/ErrorMessage';
import { notificationService } from '@/infrastructure/services/NotificationService';

const authService = new AuthService();
const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
const apiClient = new ApiClient(API_BASE_URL, authService);
const monitoringRepository = new MonitoringRepository(apiClient);

export default function MonitoringPage() {
  useAuth('/login');
  const router = useRouter();
  const { user } = useAuthStore();
  const [activeTab, setActiveTab] = useState<'logs' | 'errors' | 'alerts' | 'query'>('logs');
  const [selectedService, setSelectedService] = useState<string>('');
  const [selectedLevel, setSelectedLevel] = useState<string>('');
  const [selectedAlert, setSelectedAlert] = useState<string>('');
  const [hours, setHours] = useState<number>(24);
  const [limit, setLimit] = useState<number>(100);
  const [customQuery, setCustomQuery] = useState<string>('{}');
  const [autoRefresh, setAutoRefresh] = useState<boolean>(false);
  const [refreshInterval, setRefreshInterval] = useState<number>(30); // seconds

  // Check if user is admin
  const isAdmin = user?.role === UserRole.ADMIN;

  // Fetch services
  const { data: services } = useQuery<string[]>({
    queryKey: ['monitoring', 'services'],
    queryFn: () => monitoringRepository.getServices(),
    enabled: isAdmin,
  });

  // Fetch stats
  const { data: stats, refetch: refetchStats } = useQuery<LogStats>({
    queryKey: ['monitoring', 'stats', hours],
    queryFn: () => monitoringRepository.getStats(hours),
    enabled: isAdmin,
    refetchInterval: autoRefresh ? refreshInterval * 1000 : false,
  });

  // Fetch logs based on active tab
  const { data: logs, isLoading, error, refetch } = useQuery<Log[]>({
    queryKey: [
      'monitoring',
      activeTab,
      selectedService,
      selectedLevel,
      selectedAlert,
      hours,
      limit,
      customQuery,
    ],
    queryFn: async () => {
      switch (activeTab) {
        case 'errors':
          return monitoringRepository.getErrorLogs({
            service: selectedService || undefined,
            limit,
            hours,
          });
        case 'alerts':
          return monitoringRepository.getAlertLogs({
            alert_name: selectedAlert || undefined,
            limit,
            hours,
          });
        case 'query':
          return monitoringRepository.queryLogs({
            query: customQuery,
            limit,
          });
        default:
          return monitoringRepository.getLogs({
            service: selectedService || undefined,
            level: selectedLevel || undefined,
            limit,
            hours,
          });
      }
    },
    enabled: isAdmin,
    refetchInterval: autoRefresh ? refreshInterval * 1000 : false,
  });

  useEffect(() => {
    if (!isAdmin) {
      notificationService.error('Access denied. Admin privileges required.');
      router.push('/dashboard');
    }
  }, [isAdmin, router]);

  if (!isAdmin) {
    return (
      <MainLayout>
        <div className="text-center py-12">
          <ErrorMessage
            title="Access Denied"
            message="You need admin privileges to access the monitoring dashboard."
          />
        </div>
      </MainLayout>
    );
  }

  const getLogLevelColor = (level?: string) => {
    switch (level?.toUpperCase()) {
      case 'ERROR':
        return 'bg-danger-100 text-danger-800 border-danger-200';
      case 'WARNING':
        return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      case 'INFO':
        return 'bg-primary-100 text-primary-800 border-primary-200';
      case 'DEBUG':
        return 'bg-gray-100 text-gray-800 border-gray-200';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const formatTimestamp = (timestamp: string) => {
    try {
      const date = new Date(timestamp);
      return date.toLocaleString();
    } catch {
      return timestamp;
    }
  };

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-900">Monitoring Dashboard</h1>
          <p className="mt-1 text-sm text-gray-500">View system logs, errors, and alerts from Loki</p>
        </div>

        {/* Stats Cards */}
        {stats && (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-4 mb-6">
            <div className="bg-white shadow rounded-lg p-4">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-danger-500 rounded-md flex items-center justify-center">
                    <span className="text-white text-sm font-bold">E</span>
                  </div>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Errors</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.total_errors}</p>
                </div>
              </div>
            </div>
            <div className="bg-white shadow rounded-lg p-4">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-yellow-500 rounded-md flex items-center justify-center">
                    <span className="text-white text-sm font-bold">W</span>
                  </div>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Warnings</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.total_warnings}</p>
                </div>
              </div>
            </div>
            <div className="bg-white shadow rounded-lg p-4">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-primary-500 rounded-md flex items-center justify-center">
                    <span className="text-white text-sm font-bold">I</span>
                  </div>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Info</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.total_info}</p>
                </div>
              </div>
            </div>
            <div className="bg-white shadow rounded-lg p-4">
              <div className="flex items-center">
                <div className="flex-shrink-0">
                  <div className="w-8 h-8 bg-purple-500 rounded-md flex items-center justify-center">
                    <span className="text-white text-sm font-bold">A</span>
                  </div>
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-500">Alerts</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.total_alerts}</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Filters and Controls */}
        <div className="bg-white shadow rounded-lg p-6 mb-6">
          <div className="flex flex-wrap items-center gap-4 mb-4">
            <div className="flex-1 min-w-[200px]">
              <label className="block text-sm font-medium text-gray-700 mb-2">Time Range</label>
              <select
                value={hours}
                onChange={(e) => setHours(Number(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
              >
                <option value={1}>Last 1 hour</option>
                <option value={6}>Last 6 hours</option>
                <option value={24}>Last 24 hours</option>
                <option value={48}>Last 48 hours</option>
                <option value={168}>Last 7 days</option>
              </select>
            </div>
            <div className="flex-1 min-w-[200px]">
              <label className="block text-sm font-medium text-gray-700 mb-2">Limit</label>
              <input
                type="number"
                min="1"
                max="1000"
                value={limit}
                onChange={(e) => setLimit(Number(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
              />
            </div>
            <div className="flex items-center space-x-4">
              <label className="flex items-center">
                <input
                  type="checkbox"
                  checked={autoRefresh}
                  onChange={(e) => setAutoRefresh(e.target.checked)}
                  className="mr-2"
                />
                <span className="text-sm text-gray-700">Auto Refresh</span>
              </label>
              {autoRefresh && (
                <input
                  type="number"
                  min="5"
                  max="300"
                  value={refreshInterval}
                  onChange={(e) => setRefreshInterval(Number(e.target.value))}
                  className="w-20 px-2 py-1 border border-gray-300 rounded-md text-sm"
                  placeholder="sec"
                />
              )}
            </div>
            <Button onClick={() => refetch()} variant="secondary" size="sm">
              Refresh
            </Button>
          </div>

          {/* Service and Level Filters */}
          {activeTab !== 'query' && (
            <div className="flex flex-wrap items-center gap-4">
              {services && services.length > 0 && (
                <div className="flex-1 min-w-[200px]">
                  <label className="block text-sm font-medium text-gray-700 mb-2">Service</label>
                  <select
                    value={selectedService}
                    onChange={(e) => setSelectedService(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                  >
                    <option value="">All Services</option>
                    {services.map((service) => (
                      <option key={service} value={service}>
                        {service}
                      </option>
                    ))}
                  </select>
                </div>
              )}
              {activeTab === 'logs' && (
                <div className="flex-1 min-w-[200px]">
                  <label className="block text-sm font-medium text-gray-700 mb-2">Level</label>
                  <select
                    value={selectedLevel}
                    onChange={(e) => setSelectedLevel(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                  >
                    <option value="">All Levels</option>
                    {Object.values(LogLevel).map((level) => (
                      <option key={level} value={level}>
                        {level}
                      </option>
                    ))}
                  </select>
                </div>
              )}
              {activeTab === 'alerts' && (
                <div className="flex-1 min-w-[200px]">
                  <label className="block text-sm font-medium text-gray-700 mb-2">Alert Name</label>
                  <input
                    type="text"
                    value={selectedAlert}
                    onChange={(e) => setSelectedAlert(e.target.value)}
                    placeholder="Filter by alert name"
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                  />
                </div>
              )}
            </div>
          )}

          {/* Custom Query Input */}
          {activeTab === 'query' && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">LogQL Query</label>
              <input
                type="text"
                value={customQuery}
                onChange={(e) => setCustomQuery(e.target.value)}
                placeholder='e.g., {service="backend", level="ERROR"}'
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500 font-mono text-sm"
              />
              <p className="mt-1 text-xs text-gray-500">
                Enter a LogQL query. Example: {'{service="backend", level="ERROR"}'}
              </p>
            </div>
          )}
        </div>

        {/* Tabs */}
        <div className="border-b border-gray-200 mb-4">
          <nav className="-mb-px flex space-x-8">
            {(['logs', 'errors', 'alerts', 'query'] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`py-4 px-1 border-b-2 font-medium text-sm capitalize ${
                  activeTab === tab
                    ? 'border-primary-500 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                {tab}
              </button>
            ))}
          </nav>
        </div>

        {/* Logs Table */}
        {isLoading ? (
          <div className="text-center py-12">
            <LoadingSpinner size="lg" text="Loading logs..." />
          </div>
        ) : error ? (
          <ErrorMessage
            title="Error Loading Logs"
            message="Failed to fetch logs. Please try again."
            onRetry={() => refetch()}
          />
        ) : logs && logs.length > 0 ? (
          <div className="bg-white shadow rounded-lg overflow-hidden">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Timestamp
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Level
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Service
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Message
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Labels
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {logs.map((log, index) => (
                    <tr key={index} className="hover:bg-gray-50">
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        {formatTimestamp(log.timestamp)}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span
                          className={`px-2 py-1 inline-flex text-xs leading-5 font-semibold rounded border ${getLogLevelColor(
                            log.labels.level
                          )}`}
                        >
                          {log.labels.level || 'N/A'}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        {log.labels.service || 'N/A'}
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-900 max-w-md">
                        <div className="truncate" title={log.message}>
                          {log.message}
                        </div>
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-500">
                        <details className="cursor-pointer">
                          <summary className="text-primary-600 hover:text-primary-800">View Labels</summary>
                          <pre className="mt-2 text-xs bg-gray-50 p-2 rounded overflow-auto max-h-32">
                            {JSON.stringify(log.labels, null, 2)}
                          </pre>
                        </details>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="bg-gray-50 px-6 py-3 text-sm text-gray-500">
              Showing {logs.length} log entries
            </div>
          </div>
        ) : (
          <div className="bg-white shadow rounded-lg p-12 text-center">
            <p className="text-gray-500">No logs found for the selected filters.</p>
          </div>
        )}
      </div>
    </MainLayout>
  );
}


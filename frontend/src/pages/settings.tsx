/**
 * Settings Page
 * Clean Architecture - Presentation Layer
 * API Keys Management
 */
import { useState } from 'react';
import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { UserAPIKey, LLMProvider } from '@/domain/entities/ApiKey';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import Button from '@/presentation/components/common/Button';
import Input from '@/presentation/components/common/Input';
import { notificationService } from '@/infrastructure/services/NotificationService';

const authService = new AuthService();
const apiClient = new ApiClient(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000', authService);

export default function SettingsPage() {
  useAuth('/login');
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<'api-keys' | 'profile'>('api-keys');
  const [editingKey, setEditingKey] = useState<UserAPIKey | null>(null);
  const [showKeyForm, setShowKeyForm] = useState(false);
  const [formProvider, setFormProvider] = useState<LLMProvider>(LLMProvider.OPENAI);
  const [formApiKey, setFormApiKey] = useState('');
  const [formModelName, setFormModelName] = useState('');

  const { data: apiKeys, isLoading } = useQuery<UserAPIKey[]>({
    queryKey: ['api-keys'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/api-keys');
      // Transform snake_case to camelCase
      return response.data.map((key: any) => ({
        id: key.id,
        userId: key.user_id,
        provider: key.provider,
        modelName: key.model_name || '',
        isActive: key.is_active !== undefined ? key.is_active : true, // Default to true if not provided
        createdAt: key.created_at || new Date().toISOString(),
        updatedAt: key.updated_at || new Date().toISOString(),
      }));
    },
  });

  const createKeyMutation = useMutation({
    mutationFn: (data: any) => apiClient.instance.post('/api-keys', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['api-keys'] });
      notificationService.success('API key added successfully!');
      setShowKeyForm(false);
      resetForm();
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Failed to add API key');
    },
  });

  const updateKeyMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: any }) =>
      apiClient.instance.put(`/api-keys/${id}`, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['api-keys'] });
      notificationService.success('API key updated successfully!');
      setEditingKey(null);
      resetForm();
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Failed to update API key');
    },
  });

  const deleteKeyMutation = useMutation({
    mutationFn: (id: number) => apiClient.instance.delete(`/api-keys/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['api-keys'] });
      notificationService.success('API key deleted successfully!');
    },
    onError: (error: any) => {
      notificationService.error(error.response?.data?.detail || 'Failed to delete API key');
    },
  });

  const resetForm = () => {
    setFormProvider(LLMProvider.OPENAI);
    setFormApiKey('');
    setFormModelName('');
  };

  const handleEdit = (key: UserAPIKey) => {
    setEditingKey(key);
    setFormProvider(key.provider);
    setFormModelName(key.modelName);
    setFormApiKey(''); // Don't show existing key for security
    setShowKeyForm(true);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    if (editingKey) {
      updateKeyMutation.mutate({
        id: editingKey.id,
        data: {
          api_key: formApiKey || undefined,
          model_name: formModelName || undefined,
        },
      });
    } else {
      createKeyMutation.mutate({
        provider: formProvider,
        api_key: formApiKey,
        model_name: formModelName,
      });
    }
  };

  const getProviderModels = (provider: LLMProvider): string[] => {
    switch (provider) {
      case LLMProvider.OPENAI:
        return ['gpt-4', 'gpt-4-turbo', 'gpt-3.5-turbo'];
      case LLMProvider.ANTHROPIC:
        return ['claude-3-opus-20240229', 'claude-3-sonnet-20240229', 'claude-3-haiku-20240307'];
      case LLMProvider.GEMINI:
        return ['gemini-pro', 'gemini-pro-vision'];
      case LLMProvider.LOCAL:
        return ['llama2', 'mistral', 'codellama'];
      default:
        return [];
    }
  };

  return (
    <MainLayout>
      <div className="px-4 py-6 sm:px-0 max-w-4xl mx-auto">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-900">Settings</h1>
          <p className="mt-1 text-sm text-gray-500">Manage your account settings and API keys</p>
        </div>

        {/* Tabs */}
        <div className="border-b border-gray-200 mb-6">
          <nav className="-mb-px flex space-x-8">
            <button
              onClick={() => setActiveTab('api-keys')}
              className={`py-4 px-1 border-b-2 font-medium text-sm ${
                activeTab === 'api-keys'
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              API Keys
            </button>
            <button
              onClick={() => setActiveTab('profile')}
              className={`py-4 px-1 border-b-2 font-medium text-sm ${
                activeTab === 'profile'
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              Profile
            </button>
          </nav>
        </div>

        {/* API Keys Tab */}
        {activeTab === 'api-keys' && (
          <div className="space-y-6">
            <div className="bg-white shadow rounded-lg p-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-xl font-semibold text-gray-900">LLM API Keys</h2>
                <Button
                  onClick={() => {
                    setEditingKey(null);
                    resetForm();
                    setShowKeyForm(true);
                  }}
                  variant="primary"
                  size="sm"
                >
                  Add API Key
                </Button>
              </div>

              {/* API Key Form */}
              {showKeyForm && (
                <form onSubmit={handleSubmit} className="bg-gray-50 rounded-lg p-4 mb-6 space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Provider</label>
                    <select
                      value={formProvider}
                      onChange={(e) => {
                        setFormProvider(e.target.value as LLMProvider);
                        setFormModelName('');
                      }}
                      disabled={!!editingKey}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                    >
                      <option value={LLMProvider.OPENAI}>OpenAI</option>
                      <option value={LLMProvider.ANTHROPIC}>Anthropic (Claude)</option>
                      <option value={LLMProvider.GEMINI}>Google Gemini</option>
                      <option value={LLMProvider.LOCAL}>Local (Ollama)</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      API Key {editingKey && '(leave empty to keep current)'}
                    </label>
                    <Input
                      type="password"
                      placeholder="Enter API key"
                      value={formApiKey}
                      onChange={(e) => setFormApiKey(e.target.value)}
                      required={!editingKey}
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Model Name</label>
                    <select
                      value={formModelName}
                      onChange={(e) => setFormModelName(e.target.value)}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                    >
                      <option value="">Select model...</option>
                      {getProviderModels(formProvider).map((model) => (
                        <option key={model} value={model}>
                          {model}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="flex justify-end space-x-2">
                    <Button
                      type="button"
                      variant="secondary"
                      onClick={() => {
                        setShowKeyForm(false);
                        setEditingKey(null);
                        resetForm();
                      }}
                    >
                      Cancel
                    </Button>
                    <Button
                      type="submit"
                      isLoading={createKeyMutation.isPending || updateKeyMutation.isPending}
                    >
                      {editingKey ? 'Update' : 'Add'} API Key
                    </Button>
                  </div>
                </form>
              )}

              {/* API Keys List */}
              {isLoading ? (
                <div className="text-center py-8">
                  <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
                </div>
              ) : apiKeys && apiKeys.length > 0 ? (
                <div className="space-y-4">
                  {apiKeys.map((key) => (
                    <div
                      key={key.id}
                      className="border border-gray-200 rounded-lg p-4 flex items-center justify-between"
                    >
                      <div className="flex-1">
                        <div className="flex items-center space-x-3">
                          <h3 className="text-lg font-semibold text-gray-900 capitalize">{key.provider}</h3>
                          <span
                            className={`px-2 py-1 text-xs font-semibold rounded ${
                              key.isActive
                                ? 'bg-success-100 text-success-800'
                                : 'bg-gray-100 text-gray-800'
                            }`}
                          >
                            {key.isActive ? 'Active' : 'Inactive'}
                          </span>
                        </div>
                        <p className="text-sm text-gray-500 mt-1">Model: {key.modelName}</p>
                        <p className="text-xs text-gray-400 mt-1">
                          Created: {new Date(key.createdAt).toLocaleDateString()}
                        </p>
                      </div>
                      <div className="flex space-x-2">
                        <Button
                          onClick={() => handleEdit(key)}
                          variant="secondary"
                          size="sm"
                        >
                          Edit
                        </Button>
                        <Button
                          onClick={() => {
                            if (confirm('Are you sure you want to delete this API key?')) {
                              deleteKeyMutation.mutate(key.id);
                            }
                          }}
                          variant="danger"
                          size="sm"
                        >
                          Delete
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8 text-gray-500">
                  <p>No API keys configured. Add one to use custom LLM providers.</p>
                </div>
              )}

              {/* Local Model Info */}
              <div className="mt-6 bg-primary-50 border border-primary-200 rounded-lg p-4">
                <h3 className="text-sm font-semibold text-primary-900 mb-2">Local Model (Ollama)</h3>
                <p className="text-sm text-primary-700">
                  Local models don't require an API key. They use the Ollama service running on your server.
                  Available models are managed through the Ollama interface.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Profile Tab */}
        {activeTab === 'profile' && (
          <div className="bg-white shadow rounded-lg p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Profile Settings</h2>
            <p className="text-gray-500">Profile settings coming soon...</p>
          </div>
        )}
      </div>
    </MainLayout>
  );
}


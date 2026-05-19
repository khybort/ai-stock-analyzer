/**
 * Settings — LLM API keys + future preferences.
 * Design-system migration; mirrors dashboard / wallet / portfolios.
 */
import { useEffect, useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import MainLayout from '@/presentation/layouts/MainLayout';
import { useAuth } from '@/presentation/hooks/useAuth';
import { LLMProvider, UserAPIKey } from '@/domain/entities/ApiKey';
import { ApiClient } from '@/infrastructure/clients/ApiClient';
import { AuthService } from '@/infrastructure/services/AuthService';
import { notificationService } from '@/infrastructure/services/NotificationService';
import {
  Badge,
  Button,
  Card,
  EmptyState,
  FormField,
  Input,
  PageHeader,
  Select,
  Skeleton,
  Table,
  Tabs,
  TBody,
  TD,
  TH,
  THead,
  TR,
} from '@/design-system';

const authService = new AuthService();
const apiClient = new ApiClient(
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  authService,
);

// Provider models — kept in sync with backend defaults. Gemini is fetched
// dynamically once the user supplies an API key (provider lists evolve
// faster on Google's side, so server-side lookup is the source of truth).
const MODEL_OPTIONS: Record<LLMProvider, { value: string; label: string }[]> = {
  [LLMProvider.ANTHROPIC]: [
    { value: 'claude-opus-4-7', label: 'Claude Opus 4.7 (highest quality)' },
    { value: 'claude-sonnet-4-6', label: 'Claude Sonnet 4.6 (system default)' },
    { value: 'claude-haiku-4-5-20251001', label: 'Claude Haiku 4.5 (fastest)' },
    { value: 'claude-3-7-sonnet-20250219', label: 'Claude Sonnet 3.7 (legacy)' },
  ],
  [LLMProvider.OPENAI]: [
    { value: 'gpt-4o', label: 'GPT-4o' },
    { value: 'gpt-4o-mini', label: 'GPT-4o mini' },
    { value: 'o1', label: 'o1' },
    { value: 'o1-mini', label: 'o1 mini' },
    { value: 'gpt-4-turbo', label: 'GPT-4 Turbo' },
  ],
  [LLMProvider.GEMINI]: [
    { value: 'gemini-2.0-flash', label: 'Gemini 2.0 Flash' },
    { value: 'gemini-1.5-flash', label: 'Gemini 1.5 Flash' },
    { value: 'gemini-1.5-pro', label: 'Gemini 1.5 Pro' },
  ],
};

const PROVIDER_LABELS: Record<LLMProvider, string> = {
  [LLMProvider.ANTHROPIC]: 'Anthropic',
  [LLMProvider.OPENAI]: 'OpenAI',
  [LLMProvider.GEMINI]: 'Google Gemini',
};

interface ApiKeyFormState {
  provider: LLMProvider;
  apiKey: string;
  modelName: string;
}

const DEFAULT_FORM: ApiKeyFormState = {
  provider: LLMProvider.ANTHROPIC,
  apiKey: '',
  modelName: 'claude-sonnet-4-6',
};

export default function SettingsPage() {
  useAuth('/login');
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState<'api-keys' | 'preferences'>('api-keys');
  const [editingKey, setEditingKey] = useState<UserAPIKey | null>(null);
  const [form, setForm] = useState<ApiKeyFormState>(DEFAULT_FORM);
  const [showForm, setShowForm] = useState(false);

  const apiKeysQuery = useQuery<UserAPIKey[]>({
    queryKey: ['api-keys'],
    queryFn: async () => {
      const response = await apiClient.instance.get('/api-keys');
      return response.data.map((k: any) => ({
        id: k.id,
        userId: k.user_id,
        provider: k.provider as LLMProvider,
        modelName: k.model_name ?? '',
        isActive: k.is_active ?? true,
        createdAt: k.created_at ?? new Date().toISOString(),
        updatedAt: k.updated_at ?? new Date().toISOString(),
      }));
    },
  });

  // Dynamically fetch Gemini models once the user picks Gemini AND we have an
  // existing Gemini key — falls back silently if the endpoint errors.
  const hasGeminiKey = (apiKeysQuery.data ?? []).some(
    (k) => k.provider === LLMProvider.GEMINI && k.isActive,
  );
  const geminiModelsQuery = useQuery<{ name: string; display_name: string }[]>({
    queryKey: ['api-keys', 'gemini-models'],
    enabled: form.provider === LLMProvider.GEMINI && hasGeminiKey,
    queryFn: async () => {
      const response = await apiClient.instance.get('/api-keys/gemini/models');
      return response.data ?? [];
    },
    retry: false,
  });

  const createMutation = useMutation({
    mutationFn: (data: { provider: LLMProvider; api_key: string; model_name?: string }) =>
      apiClient.instance.post('/api-keys', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['api-keys'] });
      notificationService.success('API key saved');
      setShowForm(false);
      setForm(DEFAULT_FORM);
    },
    onError: (err: any) => {
      notificationService.error(err?.response?.data?.detail ?? 'Failed to save API key');
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({
      id,
      data,
    }: {
      id: number;
      data: { api_key?: string; is_active?: boolean; model_name?: string };
    }) => apiClient.instance.put(`/api-keys/${id}`, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['api-keys'] });
      notificationService.success('API key updated');
      setEditingKey(null);
      setShowForm(false);
      setForm(DEFAULT_FORM);
    },
    onError: (err: any) => {
      notificationService.error(err?.response?.data?.detail ?? 'Failed to update API key');
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => apiClient.instance.delete(`/api-keys/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['api-keys'] });
      notificationService.success('API key removed');
    },
    onError: (err: any) => {
      notificationService.error(err?.response?.data?.detail ?? 'Failed to remove API key');
    },
  });

  // Whenever provider changes, default the model to the first option.
  useEffect(() => {
    if (editingKey) return;
    const defaults = MODEL_OPTIONS[form.provider];
    if (defaults.length > 0) {
      setForm((f) => ({ ...f, modelName: defaults[0].value }));
    }
  }, [form.provider, editingKey]);

  const modelOptions = useMemo(() => {
    if (form.provider === LLMProvider.GEMINI && (geminiModelsQuery.data?.length ?? 0) > 0) {
      return geminiModelsQuery.data!.map((m) => ({
        value: m.name,
        label: m.display_name || m.name,
      }));
    }
    return MODEL_OPTIONS[form.provider];
  }, [form.provider, geminiModelsQuery.data]);

  const handleEdit = (key: UserAPIKey) => {
    setEditingKey(key);
    setForm({
      provider: key.provider,
      apiKey: '',
      modelName: key.modelName,
    });
    setShowForm(true);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (editingKey) {
      updateMutation.mutate({
        id: editingKey.id,
        data: {
          api_key: form.apiKey || undefined,
          model_name: form.modelName || undefined,
        },
      });
    } else {
      if (!form.apiKey) {
        notificationService.error('API key is required');
        return;
      }
      createMutation.mutate({
        provider: form.provider,
        api_key: form.apiKey,
        model_name: form.modelName || undefined,
      });
    }
  };

  const handleCancel = () => {
    setShowForm(false);
    setEditingKey(null);
    setForm(DEFAULT_FORM);
  };

  const handleToggleActive = (key: UserAPIKey) => {
    updateMutation.mutate({
      id: key.id,
      data: { is_active: !key.isActive },
    });
  };

  const apiKeys = apiKeysQuery.data ?? [];

  return (
    <MainLayout>
      <PageHeader
        eyebrow="Account"
        title="Settings"
        subtitle="Bring your own LLM keys and tune analysis preferences."
      />

      <div className="mt-md">
        <Tabs
          variant="underline"
          active={activeTab}
          onChange={(id) => setActiveTab(id as typeof activeTab)}
          tabs={[
            { id: 'api-keys', label: 'LLM API Keys' },
            { id: 'preferences', label: 'Preferences' },
          ]}
        />
      </div>

      {activeTab === 'api-keys' && (
        <Card variant="glass" padded={false} className="p-md mt-md flex flex-col gap-md">
          <header className="flex items-baseline justify-between">
            <div>
              <h3 className="text-headline-sm text-on-surface">Your LLM API keys</h3>
              <p className="text-body-sm text-on-surface-variant">
                Keys are stored encrypted. They override the system Anthropic fallback when
                you run an analysis.
              </p>
            </div>
            {!showForm && (
              <Button
                variant="primary"
                leadingIcon="add"
                onClick={() => {
                  setEditingKey(null);
                  setForm(DEFAULT_FORM);
                  setShowForm(true);
                }}
              >
                Add key
              </Button>
            )}
          </header>

          {showForm && (
            <form
              onSubmit={handleSubmit}
              className="rounded-xl border border-outline-variant p-md flex flex-col gap-sm bg-surface-container-low"
            >
              <p className="text-headline-sm text-on-surface">
                {editingKey ? `Edit ${PROVIDER_LABELS[editingKey.provider]} key` : 'Add new key'}
              </p>

              {!editingKey && (
                <FormField label="Provider" htmlFor="provider">
                  {() => (
                    <Select
                      id="provider"
                      value={form.provider}
                      onChange={(e) =>
                        setForm({ ...form, provider: e.target.value as LLMProvider })
                      }
                    >
                      <option value={LLMProvider.ANTHROPIC}>{PROVIDER_LABELS.anthropic}</option>
                      <option value={LLMProvider.OPENAI}>{PROVIDER_LABELS.openai}</option>
                      <option value={LLMProvider.GEMINI}>{PROVIDER_LABELS.gemini}</option>
                    </Select>
                  )}
                </FormField>
              )}

              <FormField
                label={editingKey ? 'New API key (leave blank to keep current)' : 'API key'}
                htmlFor="api-key"
                hint="We never display this back to you after save — store a copy elsewhere if needed."
              >
                {() => (
                  <Input
                    id="api-key"
                    type="password"
                    autoComplete="off"
                    value={form.apiKey}
                    onChange={(e) => setForm({ ...form, apiKey: e.target.value })}
                    placeholder={editingKey ? '••••••••' : 'sk-...'}
                  />
                )}
              </FormField>

              <FormField label="Model" htmlFor="model-name">
                {() => (
                  <Select
                    id="model-name"
                    value={form.modelName}
                    onChange={(e) => setForm({ ...form, modelName: e.target.value })}
                  >
                    {modelOptions.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </Select>
                )}
              </FormField>

              <div className="flex justify-end gap-sm mt-sm">
                <Button type="button" variant="ghost" onClick={handleCancel}>
                  Cancel
                </Button>
                <Button
                  type="submit"
                  variant="primary"
                  leadingIcon={editingKey ? 'save' : 'add'}
                  loading={createMutation.isPending || updateMutation.isPending}
                >
                  {editingKey ? 'Save changes' : 'Add key'}
                </Button>
              </div>
            </form>
          )}

          {apiKeysQuery.isLoading ? (
            <Skeleton className="h-32 w-full" />
          ) : apiKeys.length > 0 ? (
            <Table>
              <THead>
                <TR>
                  <TH>Provider</TH>
                  <TH>Model</TH>
                  <TH>Status</TH>
                  <TH className="text-right">Actions</TH>
                </TR>
              </THead>
              <TBody>
                {apiKeys.map((key) => (
                  <TR key={key.id}>
                    <TD className="text-on-surface font-semibold">
                      {PROVIDER_LABELS[key.provider]}
                    </TD>
                    <TD className="text-on-surface-variant font-mono text-body-sm">
                      {key.modelName || '—'}
                    </TD>
                    <TD>
                      <Badge tone={key.isActive ? 'success' : 'neutral'} filled>
                        {key.isActive ? 'Active' : 'Inactive'}
                      </Badge>
                    </TD>
                    <TD className="text-right">
                      <div className="inline-flex gap-1">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleToggleActive(key)}
                          loading={updateMutation.isPending && updateMutation.variables?.id === key.id}
                        >
                          {key.isActive ? 'Disable' : 'Enable'}
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          leadingIcon="edit"
                          onClick={() => handleEdit(key)}
                        >
                          Edit
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          leadingIcon="delete"
                          onClick={() => {
                            if (confirm(`Remove ${PROVIDER_LABELS[key.provider]} key?`)) {
                              deleteMutation.mutate(key.id);
                            }
                          }}
                          loading={deleteMutation.isPending && deleteMutation.variables === key.id}
                        >
                          Delete
                        </Button>
                      </div>
                    </TD>
                  </TR>
                ))}
              </TBody>
            </Table>
          ) : (
            <EmptyState
              icon="vpn_key"
              title="No API keys yet"
              description="The system runs on its default Anthropic key. Add your own to override per request."
            />
          )}

          <div className="bg-surface-container-low border border-outline-variant rounded-xl p-md">
            <p className="text-label-md text-on-surface-variant uppercase tracking-wider mb-1">
              System default
            </p>
            <p className="text-body-sm text-on-surface">
              Anthropic <span className="font-mono">claude-sonnet-4-6</span> — used when you
              have no active key for the requested provider.
            </p>
          </div>
        </Card>
      )}

      {activeTab === 'preferences' && (
        <Card variant="glass" padded={false} className="p-md mt-md">
          <EmptyState
            icon="tune"
            title="Preferences"
            description="Coming soon — theme, notification cadence, and analysis defaults."
          />
        </Card>
      )}
    </MainLayout>
  );
}

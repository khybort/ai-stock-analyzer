/**
 * Login — composed from design-system AuthShell + form primitives.
 */
import { useState, type FormEvent } from 'react';
import { useRouter } from 'next/router';
import Link from 'next/link';
import { useAuthStore } from '@/application/stores/authStore';
import AuthLayout from '@/presentation/layouts/AuthLayout';
import { notificationService } from '@/infrastructure/services/NotificationService';
import { Alert, Button, FormField, Input, Switch } from '@/design-system';

export default function LoginPage() {
  const router = useRouter();
  const { login, isLoading, error, clearError } = useAuthStore();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    clearError();
    try {
      await login(email, password, rememberMe);
      notificationService.success('Login successful · redirecting');
      setTimeout(() => router.push('/dashboard'), 400);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Login failed';
      notificationService.error(message);
    }
  };

  return (
    <AuthLayout title="Sign in" subtitle="Access your AI-driven trading intelligence">
      <form className="flex flex-col gap-md" onSubmit={handleSubmit} noValidate>
        {error ? <Alert tone="danger" title="Authentication failed">{error}</Alert> : null}

        <FormField label="Email address" required>
          {({ id }) => (
            <Input
              id={id}
              type="email"
              autoComplete="email"
              required
              leadingIcon="mail"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />
          )}
        </FormField>

        <FormField label="Password" required>
          {({ id }) => (
            <Input
              id={id}
              type="password"
              autoComplete="current-password"
              required
              leadingIcon="lock"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
            />
          )}
        </FormField>

        <div className="flex items-center justify-between">
          <Switch
            checked={rememberMe}
            onChange={(e) => setRememberMe(e.target.checked)}
            label="Remember me"
          />
          <Link href="/forgot-password" className="text-body-sm text-primary hover:underline">
            Forgot password?
          </Link>
        </div>

        <Button variant="primary" size="lg" type="submit" loading={isLoading} fullWidth>
          Sign in
        </Button>
      </form>
    </AuthLayout>
  );
}

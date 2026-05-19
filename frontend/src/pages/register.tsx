/**
 * Register — composed from design-system AuthShell + form primitives.
 */
import { useState, type FormEvent } from 'react';
import { useRouter } from 'next/router';
import { useAuthStore } from '@/application/stores/authStore';
import AuthLayout from '@/presentation/layouts/AuthLayout';
import { notificationService } from '@/infrastructure/services/NotificationService';
import { Alert, Button, FormField, Input } from '@/design-system';

export default function RegisterPage() {
  const router = useRouter();
  const { register, isLoading, error, clearError } = useAuthStore();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');

  const passwordsMatch = password === confirmPassword;
  const tooShort = password.length > 0 && password.length < 8;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    clearError();
    if (!passwordsMatch) {
      notificationService.error('Passwords do not match.');
      return;
    }
    if (password.length < 8) {
      notificationService.error('Password must be at least 8 characters.');
      return;
    }
    try {
      await register(email, password);
      notificationService.success('Registration successful · redirecting');
      setTimeout(() => router.push('/dashboard'), 400);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Registration failed';
      notificationService.error(message);
    }
  };

  return (
    <AuthLayout title="Create account" subtitle="Start analyzing stocks with AI-powered insights">
      <form className="flex flex-col gap-md" onSubmit={handleSubmit} noValidate>
        {error ? <Alert tone="danger" title="Registration failed">{error}</Alert> : null}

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

        <FormField
          label="Password"
          description="At least 8 characters with upper, lower, number, and symbol."
          error={tooShort ? 'Password must be at least 8 characters' : undefined}
          required
        >
          {({ id, invalid }) => (
            <Input
              id={id}
              type="password"
              autoComplete="new-password"
              required
              invalid={invalid}
              leadingIcon="lock"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
            />
          )}
        </FormField>

        <FormField
          label="Confirm password"
          error={confirmPassword && !passwordsMatch ? 'Passwords do not match' : undefined}
          required
        >
          {({ id, invalid }) => (
            <Input
              id={id}
              type="password"
              autoComplete="new-password"
              required
              invalid={invalid}
              leadingIcon="lock_reset"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Repeat your password"
            />
          )}
        </FormField>

        <Button variant="primary" size="lg" type="submit" loading={isLoading} fullWidth>
          Create account
        </Button>
      </form>
    </AuthLayout>
  );
}

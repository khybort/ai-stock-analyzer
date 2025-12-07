/**
 * GraphQL Auth Repository Implementation
 * Clean Architecture - Infrastructure Layer
 * 
 * This repository uses GraphQL client to fetch data, but still returns domain entities.
 * GraphQL is only used here in the infrastructure layer for data fetching.
 */
import { IAuthRepository } from '@/domain/repositories/IAuthRepository';
import { User, UserCredentials, AuthTokens } from '@/domain/entities/User';
import { ApolloClient } from '@apollo/client';
import {
  REGISTER_MUTATION,
  LOGIN_MUTATION,
  REFRESH_TOKEN_MUTATION,
  ME_QUERY,
} from '../queries/auth';

export class GraphQLAuthRepository implements IAuthRepository {
  constructor(private apolloClient: ApolloClient<any>) {}

  async login(credentials: UserCredentials): Promise<{ user: User; tokens: AuthTokens }> {
    const { data } = await this.apolloClient.mutate({
      mutation: LOGIN_MUTATION,
      variables: {
        input: {
          email: credentials.email,
          password: credentials.password,
        },
      },
    });

    const { login } = data;

    return {
      user: {
        id: 0, // Will be fetched from me query
        email: credentials.email,
        role: 'free' as const,
        createdAt: new Date(),
      },
      tokens: {
        accessToken: login.access_token,
        refreshToken: login.refresh_token,
        expiresIn: login.expires_in,
      },
    };
  }

  async register(credentials: UserCredentials): Promise<{ user: User; tokens: AuthTokens }> {
    const { data } = await this.apolloClient.mutate({
      mutation: REGISTER_MUTATION,
      variables: {
        input: {
          email: credentials.email,
          password: credentials.password,
          confirmPassword: credentials.password, // Assuming same for registration
        },
      },
    });

    const { register } = data;

    // After registration, login to get tokens
    const loginResult = await this.login(credentials);

    return {
      user: {
        id: register.id,
        email: register.email,
        role: register.role.toLowerCase() as 'admin' | 'premium' | 'free',
        createdAt: new Date(register.created_at),
      },
      tokens: loginResult.tokens,
    };
  }

  async refreshToken(refreshToken: string): Promise<AuthTokens> {
    const { data } = await this.apolloClient.mutate({
      mutation: REFRESH_TOKEN_MUTATION,
      variables: {
        input: {
          refreshToken,
        },
      },
    });

    const { refreshToken: result } = data;

    return {
      accessToken: result.refreshToken.access_token,
      refreshToken: result.refreshToken.refresh_token,
      expiresIn: result.refreshToken.expires_in,
    };
  }

  async logout(): Promise<void> {
    // GraphQL doesn't typically have logout mutation
    // Just clear tokens on client side
    // This would be handled by AuthService
  }

  async getCurrentUser(): Promise<User> {
    const { data } = await this.apolloClient.query({
      query: ME_QUERY,
      fetchPolicy: 'network-only', // Always fetch fresh data
    });

    if (!data.me) {
      throw new Error('User not authenticated');
    }

    const { me } = data;
    return {
      id: me.id,
      email: me.email,
      role: me.role.toLowerCase() as 'admin' | 'premium' | 'free',
      createdAt: new Date(me.created_at),
    };
  }
}


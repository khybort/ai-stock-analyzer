/**
 * Apollo Client Setup
 * Clean Architecture - Infrastructure Layer
 */
import { ApolloClient, InMemoryCache, createHttpLink, from, split } from '@apollo/client';
import { setContext } from '@apollo/client/link/context';
import { getMainDefinition } from '@apollo/client/utilities';
import { GraphQLWsLink } from '@apollo/client/link/subscriptions';
import { createClient } from 'graphql-ws';
import { IAuthService } from '@/domain/services/IAuthService';

const API_URL = process.env.NEXT_PUBLIC_API_URL || process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';
const GRAPHQL_URL = `${API_URL}/api/v1/graphql`; // Backend GraphQL is at /api/v1/graphql
const WS_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';

export function createApolloClient(authService: IAuthService) {
  // HTTP Link
  const httpLink = createHttpLink({
    uri: GRAPHQL_URL,
  });

  // Auth Link
  const authLink = setContext(async (_, { headers }) => {
    const token = await authService.getAccessToken();
    return {
      headers: {
        ...headers,
        authorization: token ? `Bearer ${token}` : '',
      },
    };
  });

  // WebSocket Link for Subscriptions
  const wsLink = typeof window !== 'undefined'
    ? new GraphQLWsLink(
        createClient({
          url: WS_URL.replace('http://', 'ws://').replace('https://', 'wss://') + '/api/v1/graphql',
          connectionParams: async () => {
            const token = await authService.getAccessToken();
            return {
              authorization: token ? `Bearer ${token}` : '',
            };
          },
        })
      )
    : null;

  // Split link: use WebSocket for subscriptions, HTTP for queries/mutations
  const splitLink =
    typeof window !== 'undefined' && wsLink
      ? split(
          ({ query }) => {
            const definition = getMainDefinition(query);
            return definition.kind === 'OperationDefinition' && definition.operation === 'subscription';
          },
          wsLink,
          authLink.concat(httpLink)
        )
      : authLink.concat(httpLink);

  // Apollo Client
  const client = new ApolloClient({
    link: splitLink,
    cache: new InMemoryCache({
      typePolicies: {
        Query: {
          fields: {
            analyses: {
              merge(existing = [], incoming) {
                return incoming;
              },
            },
            schedules: {
              merge(existing = [], incoming) {
                return incoming;
              },
            },
            widgets: {
              merge(existing = [], incoming) {
                return incoming;
              },
            },
            recommendations: {
              merge(existing = [], incoming) {
                return incoming;
              },
            },
          },
        },
      },
    }),
    defaultOptions: {
      watchQuery: {
        errorPolicy: 'all',
      },
      query: {
        errorPolicy: 'all',
      },
      mutate: {
        errorPolicy: 'all',
      },
    },
  });

  return client;
}


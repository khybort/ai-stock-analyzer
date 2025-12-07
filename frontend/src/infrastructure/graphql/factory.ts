/**
 * GraphQL Repository Factory
 * Clean Architecture - Infrastructure Layer
 * 
 * Creates GraphQL-based repositories that implement domain interfaces.
 * This keeps GraphQL isolated to the infrastructure layer.
 */
import { ApolloClient } from '@apollo/client';
import { IStockRepository } from '@/domain/repositories/IStockRepository';
import { IAuthRepository } from '@/domain/repositories/IAuthRepository';
import { IAnalysisRepository } from '@/domain/repositories/IAnalysisRepository';
import { IScheduleRepository } from '@/domain/repositories/IScheduleRepository';
import { IWidgetRepository } from '@/domain/repositories/IWidgetRepository';
import { IMonitoringRepository } from '@/domain/repositories/IMonitoringRepository';
import { GraphQLStockRepository } from './repositories/GraphQLStockRepository';
import { GraphQLAuthRepository } from './repositories/GraphQLAuthRepository';
import { GraphQLAnalysisRepository } from './repositories/GraphQLAnalysisRepository';
import { GraphQLScheduleRepository } from './repositories/GraphQLScheduleRepository';
import { GraphQLWidgetRepository } from './repositories/GraphQLWidgetRepository';
import { GraphQLMonitoringRepository } from './repositories/GraphQLMonitoringRepository';

export class GraphQLRepositoryFactory {
  constructor(private apolloClient: ApolloClient<any>) {}

  createStockRepository(): IStockRepository {
    return new GraphQLStockRepository(this.apolloClient);
  }

  createAuthRepository(): IAuthRepository {
    return new GraphQLAuthRepository(this.apolloClient);
  }

  createAnalysisRepository(): IAnalysisRepository {
    return new GraphQLAnalysisRepository(this.apolloClient);
  }

  createScheduleRepository(): IScheduleRepository {
    return new GraphQLScheduleRepository(this.apolloClient);
  }

  createWidgetRepository(): IWidgetRepository {
    return new GraphQLWidgetRepository(this.apolloClient);
  }

  createMonitoringRepository(): IMonitoringRepository {
    return new GraphQLMonitoringRepository(this.apolloClient);
  }
}


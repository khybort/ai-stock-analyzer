/**
 * GraphQL Schedule Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { IScheduleRepository, CreateScheduleRequest } from '@/domain/repositories/IScheduleRepository';
import { Schedule } from '@/domain/entities/Schedule';
import { ApolloClient } from '@apollo/client';
import {
  SCHEDULE_QUERY,
  SCHEDULES_QUERY,
  CREATE_SCHEDULE_MUTATION,
  UPDATE_SCHEDULE_MUTATION,
  DELETE_SCHEDULE_MUTATION,
  TOGGLE_SCHEDULE_MUTATION,
} from '../queries/schedule';

export class GraphQLScheduleRepository implements IScheduleRepository {
  constructor(private apolloClient: ApolloClient<any>) {}

  async create(data: CreateScheduleRequest): Promise<Schedule> {
    const { data: result } = await this.apolloClient.mutate({
      mutation: CREATE_SCHEDULE_MUTATION,
      variables: {
        input: {
          stock_id: data.stockId,
          analysis_type: data.analysisType,
          frequency: data.frequency.toUpperCase(),
        },
      },
    });

    const gqlSchedule = result.createSchedule;
    return this.mapToEntity(gqlSchedule);
  }

  async getById(scheduleId: number): Promise<Schedule> {
    const { data } = await this.apolloClient.query({
      query: SCHEDULE_QUERY,
      variables: { id: scheduleId },
      fetchPolicy: 'network-only',
    });

    if (!data.schedule) {
      throw new Error(`Schedule with id ${scheduleId} not found`);
    }

    return this.mapToEntity(data.schedule);
  }

  async getByUserId(userId: number): Promise<Schedule[]> {
    const { data } = await this.apolloClient.query({
      query: SCHEDULES_QUERY,
      variables: {
        limit: 100,
        offset: 0,
      },
    });

    // Filter by user_id on client side (or backend should handle this)
    return (data.schedules || [])
      .filter((s: any) => s.user_id === userId)
      .map((s: any) => this.mapToEntity(s));
  }

  async update(scheduleId: number, data: Partial<Schedule>): Promise<Schedule> {
    const { data: result } = await this.apolloClient.mutate({
      mutation: UPDATE_SCHEDULE_MUTATION,
      variables: {
        id: scheduleId,
        input: {
          frequency: data.frequency?.toUpperCase(),
          status: data.status?.toUpperCase(),
        },
      },
    });

    return this.mapToEntity(result.updateSchedule);
  }

  async delete(scheduleId: number): Promise<void> {
    await this.apolloClient.mutate({
      mutation: DELETE_SCHEDULE_MUTATION,
      variables: { id: scheduleId },
    });
  }

  private mapToEntity(gqlSchedule: any): Schedule {
    return {
      id: gqlSchedule.id,
      userId: gqlSchedule.user_id,
      stockId: gqlSchedule.stock_id,
      analysisType: gqlSchedule.analysis_type,
      frequency: gqlSchedule.frequency.toLowerCase() as 'daily' | 'weekly' | 'monthly' | 'hourly',
      status: gqlSchedule.status.toLowerCase() as 'active' | 'inactive' | 'completed' | 'failed',
      nextRun: gqlSchedule.next_run_at ? new Date(gqlSchedule.next_run_at) : undefined,
      lastRun: gqlSchedule.last_run_at ? new Date(gqlSchedule.last_run_at) : undefined,
      createdAt: new Date(gqlSchedule.created_at),
    };
  }
}


/**
 * GraphQL Widget Repository Implementation
 * Clean Architecture - Infrastructure Layer
 */
import { IWidgetRepository, CreateWidgetRequest } from '@/domain/repositories/IWidgetRepository';
import { Widget } from '@/domain/entities/Widget';
import { ApolloClient } from '@apollo/client';
import {
  WIDGET_QUERY,
  WIDGETS_QUERY,
  CREATE_WIDGET_MUTATION,
  UPDATE_WIDGET_MUTATION,
  DELETE_WIDGET_MUTATION,
} from '../queries/widget';

export class GraphQLWidgetRepository implements IWidgetRepository {
  constructor(private apolloClient: ApolloClient<any>) {}

  async create(data: CreateWidgetRequest): Promise<Widget> {
    const { data: result } = await this.apolloClient.mutate({
      mutation: CREATE_WIDGET_MUTATION,
      variables: {
        input: {
          widget_type: data.widgetType,
          title: data.title,
          config: data.config,
          position_x: data.position?.x || 0,
          position_y: data.position?.y || 0,
          width: data.size?.width || 200,
          height: data.size?.height || 200,
        },
      },
    });

    const gqlWidget = result.createWidget;
    return this.mapToEntity(gqlWidget);
  }

  async getById(widgetId: number): Promise<Widget> {
    const { data } = await this.apolloClient.query({
      query: WIDGET_QUERY,
      variables: { id: widgetId },
      fetchPolicy: 'network-only',
    });

    if (!data.widget) {
      throw new Error(`Widget with id ${widgetId} not found`);
    }

    return this.mapToEntity(data.widget);
  }

  async getByUserId(userId: number): Promise<Widget[]> {
    const { data } = await this.apolloClient.query({
      query: WIDGETS_QUERY,
      variables: {
        limit: 100,
        offset: 0,
      },
      fetchPolicy: 'network-only',
    });

    // Backend should filter by current user, but we filter client-side as fallback
    return (data.widgets || [])
      .filter((w: any) => w.userId === userId || w.user_id === userId)
      .map((w: any) => this.mapToEntity(w));
  }

  async update(widgetId: number, data: Partial<Widget>): Promise<Widget> {
    const { data: result } = await this.apolloClient.mutate({
      mutation: UPDATE_WIDGET_MUTATION,
      variables: {
        id: widgetId,
        input: {
          title: data.title,
          config: data.config,
          position_x: data.position?.x,
          position_y: data.position?.y,
          width: data.size?.width,
          height: data.size?.height,
        },
      },
    });

    return this.mapToEntity(result.updateWidget);
  }

  async delete(widgetId: number): Promise<void> {
    await this.apolloClient.mutate({
      mutation: DELETE_WIDGET_MUTATION,
      variables: { id: widgetId },
    });
  }

  private mapToEntity(gqlWidget: any): Widget {
    // Handle both snake_case (from backend) and camelCase (if converted)
    const userId = gqlWidget.userId || gqlWidget.user_id;
    const widgetType = (gqlWidget.widgetType || gqlWidget.widget_type || '').toLowerCase();
    const positionX = gqlWidget.positionX ?? gqlWidget.position_x ?? 0;
    const positionY = gqlWidget.positionY ?? gqlWidget.position_y ?? 0;
    const createdAt = gqlWidget.createdAt || gqlWidget.created_at;
    const updatedAt = gqlWidget.updatedAt || gqlWidget.updated_at;

    return {
      id: gqlWidget.id,
      userId,
      widgetType: widgetType as 'stock_price' | 'analysis_summary' | 'recommendations' | 'price_chart',
      title: gqlWidget.title,
      config: gqlWidget.config,
      position: {
        x: positionX,
        y: positionY,
      },
      size: {
        width: gqlWidget.width,
        height: gqlWidget.height,
      },
      createdAt: new Date(createdAt),
      updatedAt: updatedAt ? new Date(updatedAt) : undefined,
    };
  }
}


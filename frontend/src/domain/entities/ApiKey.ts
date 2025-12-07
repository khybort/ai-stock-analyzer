/**
 * Domain Entity: API Key
 * Clean Architecture - Domain Layer
 */
export enum LLMProvider {
  OPENAI = 'openai',
  ANTHROPIC = 'anthropic',
  GEMINI = 'gemini',
  LOCAL = 'local',
}

export interface UserAPIKey {
  id: number;
  userId: number;
  provider: LLMProvider;
  modelName: string;
  isActive: boolean;
  createdAt: string;
  updatedAt: string;
}


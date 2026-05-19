/**
 * Domain Entity: API Key
 * Clean Architecture - Domain Layer
 */
export enum LLMProvider {
  ANTHROPIC = 'anthropic',
  OPENAI = 'openai',
  GEMINI = 'gemini',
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


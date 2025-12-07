/**
 * Use Case: Login
 * Clean Architecture - Application Layer
 */
import { User, AuthTokens, UserCredentials } from '@/domain/entities/User';
import { IAuthRepository } from '@/domain/repositories/IAuthRepository';
import { IAuthService } from '@/domain/services/IAuthService';

export class LoginUseCase {
  constructor(
    private authRepository: IAuthRepository,
    private authService: IAuthService
  ) {}

  async execute(credentials: UserCredentials): Promise<{ user: User; tokens: AuthTokens }> {
    // Validate credentials
    if (!credentials.email || !credentials.password) {
      throw new Error('Email and password are required');
    }

    // Authenticate user
    const { user, tokens } = await this.authRepository.login(credentials);

    // Store tokens
    await this.authService.storeTokens(tokens);

    return { user, tokens };
  }
}


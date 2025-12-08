/**
 * Use Case: Login
 * Clean Architecture - Application Layer
 */
import { User, AuthTokens, UserCredentials } from '@/domain/entities/User';
import { IAuthRepository } from '@/domain/repositories/IAuthRepository';
import { IAuthService } from '@/domain/services/IAuthService';

interface LoginParams extends UserCredentials {
  rememberMe?: boolean;
}

export class LoginUseCase {
  constructor(
    private authRepository: IAuthRepository,
    private authService: IAuthService
  ) {}

  async execute(params: LoginParams): Promise<{ user: User; tokens: AuthTokens }> {
    const { email, password, rememberMe = false } = params;
    
    // Validate credentials
    if (!email || !password) {
      throw new Error('Email and password are required');
    }

    // Authenticate user
    const { user, tokens } = await this.authRepository.login({ email, password });

    // Store tokens with remember me preference
    await this.authService.storeTokens(tokens, rememberMe);

    return { user, tokens };
  }
}


"""Risk Profile API - AI-powered investment profiling"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List
from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime
from src.infrastructure.database.base import get_db
from src.infrastructure.database.models.risk_profile import RiskProfileModel
from src.infrastructure.external.llm_factory import LLMFactory
from src.infrastructure.external.market_screener import market_screener
from src.domain.entities.user_api_key import LLMProvider
from src.infrastructure.database.repositories.user_api_key_repository import UserAPIKeyRepository
from src.presentation.api.auth import get_current_user

router = APIRouter(prefix="/risk-profile", tags=["Risk Profile"])


class RiskProfileCreate(BaseModel):
    """Create/Update risk profile"""
    risk_tolerance: str = Field(..., description="very_conservative, conservative, moderate, aggressive, very_aggressive")
    investment_goal: str = Field(..., description="capital_preservation, income, balanced, growth, aggressive_growth, speculation")
    time_horizon: str = Field(..., description="short, medium, long, very_long")
    experience_level: str = Field(..., description="beginner, intermediate, advanced, expert")
    
    annual_income: Optional[float] = None
    net_worth: Optional[float] = None
    liquid_assets: Optional[float] = None
    monthly_savings: Optional[float] = None
    
    preferred_sectors: Optional[str] = None
    avoid_sectors: Optional[str] = None
    esg_preference: bool = False
    dividend_preference: bool = False
    
    max_loss_tolerance: Optional[float] = Field(None, ge=0, le=100)
    volatility_comfort: Optional[int] = Field(None, ge=1, le=10)


class RiskProfileResponse(BaseModel):
    id: int
    user_id: int
    risk_tolerance: str
    investment_goal: str
    time_horizon: str
    experience_level: str
    annual_income: Optional[float]
    net_worth: Optional[float]
    liquid_assets: Optional[float]
    monthly_savings: Optional[float]
    preferred_sectors: Optional[str]
    avoid_sectors: Optional[str]
    esg_preference: bool
    dividend_preference: bool
    max_loss_tolerance: Optional[float]
    volatility_comfort: Optional[int]
    ai_risk_score: Optional[float]
    ai_recommendation: Optional[str]
    ai_portfolio_suggestion: Optional[str]
    created_at: datetime
    updated_at: datetime


class AIAnalysisRequest(BaseModel):
    """Request AI analysis of risk profile"""
    include_stock_recommendations: bool = True
    include_portfolio_allocation: bool = True


class AIAnalysisResponse(BaseModel):
    risk_score: float
    risk_category: str
    ai_recommendation: str
    portfolio_allocation: dict
    recommended_stocks: List[dict]
    screeners_for_you: List[str]


@router.get("/", response_model=Optional[RiskProfileResponse])
async def get_risk_profile(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current user's risk profile"""
    user_id = current_user["user_id"]
    
    result = await db.execute(
        select(RiskProfileModel).where(RiskProfileModel.user_id == user_id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        return None
    
    return RiskProfileResponse(
        id=profile.id,
        user_id=profile.user_id,
        risk_tolerance=profile.risk_tolerance,
        investment_goal=profile.investment_goal,
        time_horizon=profile.time_horizon,
        experience_level=profile.experience_level,
        annual_income=float(profile.annual_income) if profile.annual_income else None,
        net_worth=float(profile.net_worth) if profile.net_worth else None,
        liquid_assets=float(profile.liquid_assets) if profile.liquid_assets else None,
        monthly_savings=float(profile.monthly_savings) if profile.monthly_savings else None,
        preferred_sectors=profile.preferred_sectors,
        avoid_sectors=profile.avoid_sectors,
        esg_preference=profile.esg_preference,
        dividend_preference=profile.dividend_preference,
        max_loss_tolerance=float(profile.max_loss_tolerance) if profile.max_loss_tolerance else None,
        volatility_comfort=profile.volatility_comfort,
        ai_risk_score=float(profile.ai_risk_score) if profile.ai_risk_score else None,
        ai_recommendation=profile.ai_recommendation,
        ai_portfolio_suggestion=profile.ai_portfolio_suggestion,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.post("/", response_model=RiskProfileResponse)
async def create_or_update_risk_profile(
    data: RiskProfileCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create or update user's risk profile"""
    user_id = current_user["user_id"]
    
    # Check if profile exists
    result = await db.execute(
        select(RiskProfileModel).where(RiskProfileModel.user_id == user_id)
    )
    profile = result.scalar_one_or_none()
    
    if profile:
        # Update existing
        profile.risk_tolerance = data.risk_tolerance
        profile.investment_goal = data.investment_goal
        profile.time_horizon = data.time_horizon
        profile.experience_level = data.experience_level
        profile.annual_income = Decimal(str(data.annual_income)) if data.annual_income else None
        profile.net_worth = Decimal(str(data.net_worth)) if data.net_worth else None
        profile.liquid_assets = Decimal(str(data.liquid_assets)) if data.liquid_assets else None
        profile.monthly_savings = Decimal(str(data.monthly_savings)) if data.monthly_savings else None
        profile.preferred_sectors = data.preferred_sectors
        profile.avoid_sectors = data.avoid_sectors
        profile.esg_preference = data.esg_preference
        profile.dividend_preference = data.dividend_preference
        profile.max_loss_tolerance = Decimal(str(data.max_loss_tolerance)) if data.max_loss_tolerance else None
        profile.volatility_comfort = data.volatility_comfort
    else:
        # Create new
        profile = RiskProfileModel(
            user_id=user_id,
            risk_tolerance=data.risk_tolerance,
            investment_goal=data.investment_goal,
            time_horizon=data.time_horizon,
            experience_level=data.experience_level,
            annual_income=Decimal(str(data.annual_income)) if data.annual_income else None,
            net_worth=Decimal(str(data.net_worth)) if data.net_worth else None,
            liquid_assets=Decimal(str(data.liquid_assets)) if data.liquid_assets else None,
            monthly_savings=Decimal(str(data.monthly_savings)) if data.monthly_savings else None,
            preferred_sectors=data.preferred_sectors,
            avoid_sectors=data.avoid_sectors,
            esg_preference=data.esg_preference,
            dividend_preference=data.dividend_preference,
            max_loss_tolerance=Decimal(str(data.max_loss_tolerance)) if data.max_loss_tolerance else None,
            volatility_comfort=data.volatility_comfort,
        )
        db.add(profile)
    
    await db.commit()
    await db.refresh(profile)
    
    return RiskProfileResponse(
        id=profile.id,
        user_id=profile.user_id,
        risk_tolerance=profile.risk_tolerance,
        investment_goal=profile.investment_goal,
        time_horizon=profile.time_horizon,
        experience_level=profile.experience_level,
        annual_income=float(profile.annual_income) if profile.annual_income else None,
        net_worth=float(profile.net_worth) if profile.net_worth else None,
        liquid_assets=float(profile.liquid_assets) if profile.liquid_assets else None,
        monthly_savings=float(profile.monthly_savings) if profile.monthly_savings else None,
        preferred_sectors=profile.preferred_sectors,
        avoid_sectors=profile.avoid_sectors,
        esg_preference=profile.esg_preference,
        dividend_preference=profile.dividend_preference,
        max_loss_tolerance=float(profile.max_loss_tolerance) if profile.max_loss_tolerance else None,
        volatility_comfort=profile.volatility_comfort,
        ai_risk_score=float(profile.ai_risk_score) if profile.ai_risk_score else None,
        ai_recommendation=profile.ai_recommendation,
        ai_portfolio_suggestion=profile.ai_portfolio_suggestion,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.post("/analyze", response_model=AIAnalysisResponse)
async def analyze_with_ai(
    request: AIAnalysisRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get AI-powered analysis of your risk profile
    
    Uses your profile data to:
    1. Calculate a risk score
    2. Provide personalized investment advice
    3. Suggest portfolio allocation
    4. Recommend stocks matching your profile
    """
    user_id = current_user["user_id"]
    
    # Get profile
    result = await db.execute(
        select(RiskProfileModel).where(RiskProfileModel.user_id == user_id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Risk profile not found. Please create one first."
        )
    
    # Build AI prompt
    prompt = f"""
Analyze this investor's profile and provide personalized recommendations:

INVESTOR PROFILE:
- Risk Tolerance: {profile.risk_tolerance}
- Investment Goal: {profile.investment_goal}
- Time Horizon: {profile.time_horizon}
- Experience Level: {profile.experience_level}
- Annual Income: ${profile.annual_income or 'Not specified'}
- Net Worth: ${profile.net_worth or 'Not specified'}
- Liquid Assets: ${profile.liquid_assets or 'Not specified'}
- Monthly Savings: ${profile.monthly_savings or 'Not specified'}
- Maximum Loss Tolerance: {profile.max_loss_tolerance}%
- Volatility Comfort (1-10): {profile.volatility_comfort}
- Preferred Sectors: {profile.preferred_sectors or 'No preference'}
- Sectors to Avoid: {profile.avoid_sectors or 'None'}
- ESG Preference: {'Yes' if profile.esg_preference else 'No'}
- Dividend Preference: {'Yes' if profile.dividend_preference else 'No'}

Provide:
1. A risk score (1-100)
2. Risk category (Conservative, Moderate, Aggressive)
3. Personalized investment advice (2-3 paragraphs)
4. Suggested portfolio allocation (percentages for: bonds, large_cap, mid_cap, small_cap, international, alternatives, cash)

Format as JSON.
"""
    
    # Get user's API key for AI
    api_key_repo = UserAPIKeyRepository(db)
    provider = LLMProvider.LOCAL
    api_key = None
    
    for p in [LLMProvider.GEMINI, LLMProvider.OPENAI, LLMProvider.ANTHROPIC]:
        key = await api_key_repo.get_by_user_and_provider(user_id, p)
        if key:
            provider = p
            api_key = key.api_key
            break
    
    # Get AI analysis
    try:
        ai_result = await LLMFactory.analyze_with_provider(
            provider=provider,
            symbol="PROFILE",
            stock_data={"type": "risk_profile_analysis"},
            analysis_type="risk_profile",
            api_key=api_key,
            prompt=prompt,
        )
    except Exception as e:
        # Fallback to rule-based analysis
        ai_result = None
    
    # Calculate risk score based on profile
    risk_scores = {
        "very_conservative": 15,
        "conservative": 30,
        "moderate": 50,
        "aggressive": 70,
        "very_aggressive": 85,
    }
    
    base_score = risk_scores.get(profile.risk_tolerance, 50)
    
    # Adjust based on other factors
    if profile.experience_level == "beginner":
        base_score -= 10
    elif profile.experience_level == "expert":
        base_score += 10
    
    if profile.time_horizon == "short":
        base_score -= 15
    elif profile.time_horizon == "very_long":
        base_score += 10
    
    risk_score = max(10, min(95, base_score))
    
    # Determine risk category
    if risk_score < 30:
        risk_category = "Conservative"
    elif risk_score < 60:
        risk_category = "Moderate"
    else:
        risk_category = "Aggressive"
    
    # Get portfolio allocation
    allocations = {
        "very_conservative": {"bonds": 60, "large_cap": 25, "mid_cap": 5, "small_cap": 0, "international": 5, "alternatives": 0, "cash": 5},
        "conservative": {"bonds": 40, "large_cap": 30, "mid_cap": 10, "small_cap": 5, "international": 10, "alternatives": 0, "cash": 5},
        "moderate": {"bonds": 25, "large_cap": 30, "mid_cap": 15, "small_cap": 10, "international": 15, "alternatives": 0, "cash": 5},
        "aggressive": {"bonds": 10, "large_cap": 25, "mid_cap": 20, "small_cap": 20, "international": 15, "alternatives": 5, "cash": 5},
        "very_aggressive": {"bonds": 0, "large_cap": 15, "mid_cap": 25, "small_cap": 30, "international": 15, "alternatives": 10, "cash": 5},
    }
    portfolio = allocations.get(profile.risk_tolerance, allocations["moderate"])
    
    # Get recommended stocks based on profile
    recommended_stocks = []
    if request.include_stock_recommendations:
        risk_level = profile.risk_tolerance.replace("very_", "")
        if profile.risk_tolerance in ["very_conservative", "conservative"]:
            risk_level = "conservative"
        elif profile.risk_tolerance == "very_aggressive":
            risk_level = "very_aggressive"
        
        stock_results = await market_screener.get_by_risk_profile(risk_level, 5)
        for screener_type, stocks in stock_results.items():
            for stock in stocks[:3]:
                stock['match_reason'] = f"From {screener_type} screener"
                recommended_stocks.append(stock)
    
    # Get screener recommendations
    screener_map = {
        "very_conservative": ["portfolio_anchors", "high_yield_bond"],
        "conservative": ["portfolio_anchors", "undervalued_large_caps"],
        "moderate": ["undervalued_growth_stocks", "most_actives"],
        "aggressive": ["growth_technology_stocks", "small_cap_gainers"],
        "very_aggressive": ["aggressive_small_caps", "day_gainers"],
    }
    screeners_for_you = screener_map.get(profile.risk_tolerance, ["most_actives"])
    
    # Build AI recommendation text
    if ai_result and isinstance(ai_result, dict):
        ai_recommendation = ai_result.get("analysis", str(ai_result))
    else:
        # Generate recommendation based on profile
        goal_advice = {
            "capital_preservation": "Focus on preserving your capital with low-risk investments like bonds and blue-chip stocks.",
            "income": "Consider dividend-paying stocks and bond funds for regular income.",
            "balanced": "A mix of growth stocks and income-generating assets suits your balanced approach.",
            "growth": "Focus on growth stocks across various sectors for long-term capital appreciation.",
            "aggressive_growth": "Tech and small-cap growth stocks align with your aggressive growth goals.",
            "speculation": "High-risk trades may suit you, but manage position sizes carefully.",
        }
        
        ai_recommendation = f"""
Based on your {profile.risk_tolerance} risk tolerance and {profile.investment_goal} investment goal, here are my recommendations:

{goal_advice.get(profile.investment_goal, "Diversify across asset classes based on your goals.")}

With a {profile.time_horizon} time horizon, you {'have time to ride out market volatility' if profile.time_horizon in ['long', 'very_long'] else 'should focus on more stable investments'}.

{'As a beginner investor, start with broad market ETFs before individual stocks.' if profile.experience_level == 'beginner' else 'Your experience level allows for more sophisticated investment strategies.'}

{'Consider ESG-focused funds that align with your values.' if profile.esg_preference else ''}
{'Dividend-paying stocks can provide steady income.' if profile.dividend_preference else ''}
"""
    
    # Save AI results to profile
    profile.ai_risk_score = Decimal(str(risk_score))
    profile.ai_recommendation = ai_recommendation
    profile.ai_portfolio_suggestion = str(portfolio)
    await db.commit()
    
    return AIAnalysisResponse(
        risk_score=risk_score,
        risk_category=risk_category,
        ai_recommendation=ai_recommendation,
        portfolio_allocation=portfolio,
        recommended_stocks=recommended_stocks[:10],
        screeners_for_you=screeners_for_you,
    )


@router.get("/recommended-stocks")
async def get_recommended_stocks(
    limit: int = 10,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get stock recommendations based on your risk profile"""
    user_id = current_user["user_id"]
    
    # Get profile
    result = await db.execute(
        select(RiskProfileModel).where(RiskProfileModel.user_id == user_id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        # Default to moderate if no profile
        stocks = await market_screener.get_by_risk_profile("moderate", limit)
    else:
        risk_level = profile.risk_tolerance.replace("very_", "")
        if profile.risk_tolerance in ["very_conservative", "conservative"]:
            risk_level = "conservative"
        elif profile.risk_tolerance == "very_aggressive":
            risk_level = "very_aggressive"
        
        stocks = await market_screener.get_by_risk_profile(risk_level, limit)
    
    # Flatten and return
    all_stocks = []
    for screener_type, stock_list in stocks.items():
        for stock in stock_list:
            stock['source'] = screener_type
            all_stocks.append(stock)
    
    return {
        "profile_risk_level": profile.risk_tolerance if profile else "moderate",
        "total": len(all_stocks),
        "stocks": all_stocks[:limit],
    }


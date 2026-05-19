"""Risk Profile API - AI-powered investment profiling"""
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities.user_api_key import LLMProvider
from src.infrastructure.database.base import get_db
from src.infrastructure.database.models.risk_profile import RiskProfileModel
from src.infrastructure.database.repositories.user_api_key_repository import UserAPIKeyRepository
from src.infrastructure.external.llm_factory import LLMFactory
from src.infrastructure.external.market_screener import market_screener
from src.presentation.api.auth import get_current_user

router = APIRouter(prefix="/risk-profile", tags=["Risk Profile"])


class RiskProfileCreate(BaseModel):
    """Create/Update risk profile"""

    risk_tolerance: str = Field(
        ..., description="very_conservative, conservative, moderate, aggressive, very_aggressive"
    )
    investment_goal: str = Field(
        ...,
        description="capital_preservation, income, balanced, growth, aggressive_growth, speculation",
    )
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
    force_regenerate: bool = False
    include_stock_recommendations: bool = True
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

    result = await db.execute(select(RiskProfileModel).where(RiskProfileModel.user_id == user_id))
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
        max_loss_tolerance=float(profile.max_loss_tolerance)
        if profile.max_loss_tolerance
        else None,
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
    result = await db.execute(select(RiskProfileModel).where(RiskProfileModel.user_id == user_id))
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
        profile.monthly_savings = (
            Decimal(str(data.monthly_savings)) if data.monthly_savings else None
        )
        profile.preferred_sectors = data.preferred_sectors
        profile.avoid_sectors = data.avoid_sectors
        profile.esg_preference = data.esg_preference
        profile.dividend_preference = data.dividend_preference
        profile.max_loss_tolerance = (
            Decimal(str(data.max_loss_tolerance)) if data.max_loss_tolerance else None
        )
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
            max_loss_tolerance=Decimal(str(data.max_loss_tolerance))
            if data.max_loss_tolerance
            else None,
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
        max_loss_tolerance=float(profile.max_loss_tolerance)
        if profile.max_loss_tolerance
        else None,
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
    result = await db.execute(select(RiskProfileModel).where(RiskProfileModel.user_id == user_id))
    profile = result.scalar_one_or_none()

    if not profile:
        raise HTTPException(
            status_code=404, detail="Risk profile not found. Please create one first."
        )

    # Build comprehensive AI prompt that considers ALL profile values
    financial_situation = ""
    if profile.annual_income or profile.net_worth:
        income_str = f"${profile.annual_income:,.0f}" if profile.annual_income else "Not disclosed"
        worth_str = f"${profile.net_worth:,.0f}" if profile.net_worth else "Not disclosed"
        liquid_str = f"${profile.liquid_assets:,.0f}" if profile.liquid_assets else "Not disclosed"
        savings_str = (
            f"${profile.monthly_savings:,.0f}/month" if profile.monthly_savings else "Not disclosed"
        )

        financial_situation = f"""
FINANCIAL SITUATION (IMPORTANT - affects investment capacity):
- Annual Income: {income_str}
- Net Worth: {worth_str}
- Liquid Assets Available: {liquid_str}
- Monthly Savings Capacity: {savings_str}
{"- HIGH EARNER: Can afford more aggressive strategies" if profile.annual_income and profile.annual_income > 200000 else ""}
{"- LIMITED LIQUIDITY: Should prioritize liquid investments" if profile.liquid_assets and profile.liquid_assets < 50000 else ""}
"""

    risk_constraints = f"""
RISK CONSTRAINTS (CRITICAL - must be respected):
- Maximum Acceptable Loss: {profile.max_loss_tolerance}% of portfolio
- Volatility Comfort Level: {profile.volatility_comfort}/10 {"(LOW - prefers stable investments)" if profile.volatility_comfort and profile.volatility_comfort <= 3 else "(MODERATE)" if profile.volatility_comfort and profile.volatility_comfort <= 6 else "(HIGH - can handle volatility)"}
"""

    sector_preferences = ""
    if profile.preferred_sectors or profile.avoid_sectors:
        sector_preferences = f"""
SECTOR PREFERENCES (filter recommendations accordingly):
- PREFERRED SECTORS: {profile.preferred_sectors or 'No specific preference - include diverse sectors'}
- SECTORS TO AVOID: {profile.avoid_sectors or 'None - all sectors acceptable'}
"""

    special_preferences = ""
    if profile.esg_preference or profile.dividend_preference:
        special_preferences = f"""
SPECIAL INVESTMENT PREFERENCES:
{"- ESG/SUSTAINABLE INVESTING: Yes - prioritize environmentally and socially responsible companies" if profile.esg_preference else ""}
{"- DIVIDEND INCOME: Yes - include dividend-paying stocks for passive income" if profile.dividend_preference else ""}
"""

    time_horizon_guidance = {
        "short": "1-3 years - Focus on capital preservation, low volatility, high liquidity",
        "medium": "3-7 years - Balanced approach, mix of growth and stability",
        "long": "7-15 years - Can take more risk for higher returns",
        "very_long": "15+ years - Maximum growth potential, can weather market cycles",
    }

    experience_guidance = {
        "beginner": "NEW INVESTOR: Recommend simple, diversified ETFs and blue-chip stocks. Avoid complex strategies.",
        "intermediate": "INTERMEDIATE: Can handle individual stocks and sector ETFs. Explain rationale clearly.",
        "advanced": "ADVANCED: Comfortable with individual stock picking and sector rotation strategies.",
        "expert": "EXPERT: Can handle sophisticated strategies including options, alternatives, and tactical allocation.",
    }

    prompt = f"""
You are a professional financial advisor analyzing an investor's profile to provide PERSONALIZED investment recommendations.
IMPORTANT: Every recommendation must be tailored to THIS SPECIFIC investor's profile. Do NOT give generic advice.

========== INVESTOR PROFILE ==========

CORE INVESTMENT PARAMETERS:
- Risk Tolerance: {profile.risk_tolerance.upper()}
- Investment Goal: {profile.investment_goal.replace('_', ' ').upper()}
- Time Horizon: {profile.time_horizon.upper()} - {time_horizon_guidance.get(profile.time_horizon, '')}
- Experience Level: {profile.experience_level.upper()} - {experience_guidance.get(profile.experience_level, '')}
{financial_situation}
{risk_constraints}
{sector_preferences}
{special_preferences}

========== ANALYSIS REQUIRED ==========

Based on EXACTLY this profile, provide:

1. RISK SCORE (1-100): Calculate based on:
   - Risk tolerance setting (primary factor)
   - Time horizon (longer = higher score allowed)
   - Experience level (beginners should score lower)
   - Max loss tolerance (hard limit)
   - Volatility comfort (adjustment factor)

2. RISK CATEGORY: Conservative / Moderate / Aggressive
   Based on the calculated risk score

3. PERSONALIZED INVESTMENT ADVICE (3-4 detailed paragraphs):
   - First paragraph: Summary of their investor profile and what it means
   - Second paragraph: Specific strategy recommendations based on their goals
   - Third paragraph: Risk management considering their max loss tolerance and volatility comfort
   - Fourth paragraph: Actionable next steps based on their experience level
   {"- Include ESG considerations in recommendations" if profile.esg_preference else ""}
   {"- Emphasize dividend-paying investments" if profile.dividend_preference else ""}
   {"- Focus on their preferred sectors: " + profile.preferred_sectors if profile.preferred_sectors else ""}

4. PORTFOLIO ALLOCATION (percentages must sum to 100):
   Adjust based on their specific risk tolerance, time horizon, and goals:
   - bonds: X%
   - large_cap: X%
   - mid_cap: X%
   - small_cap: X%
   - international: X%
   - alternatives: X%
   - cash: X%

Respond in JSON format with keys: risk_score, risk_category, recommendation, portfolio_allocation
"""

    # Get user's API key for AI (default: system Anthropic key)
    api_key_repo = UserAPIKeyRepository(db)
    provider = LLMProvider.ANTHROPIC
    api_key = None

    for p in [LLMProvider.ANTHROPIC, LLMProvider.OPENAI, LLMProvider.GEMINI]:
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
        "very_conservative": {
            "bonds": 60,
            "large_cap": 25,
            "mid_cap": 5,
            "small_cap": 0,
            "international": 5,
            "alternatives": 0,
            "cash": 5,
        },
        "conservative": {
            "bonds": 40,
            "large_cap": 30,
            "mid_cap": 10,
            "small_cap": 5,
            "international": 10,
            "alternatives": 0,
            "cash": 5,
        },
        "moderate": {
            "bonds": 25,
            "large_cap": 30,
            "mid_cap": 15,
            "small_cap": 10,
            "international": 15,
            "alternatives": 0,
            "cash": 5,
        },
        "aggressive": {
            "bonds": 10,
            "large_cap": 25,
            "mid_cap": 20,
            "small_cap": 20,
            "international": 15,
            "alternatives": 5,
            "cash": 5,
        },
        "very_aggressive": {
            "bonds": 0,
            "large_cap": 15,
            "mid_cap": 25,
            "small_cap": 30,
            "international": 15,
            "alternatives": 10,
            "cash": 5,
        },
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
                stock["match_reason"] = f"From {screener_type} screener"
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

    # Check if profile has changed since last analysis
    # Create a hash of profile values to detect changes
    import hashlib
    import json

    profile_hash_data = {
        "risk_tolerance": profile.risk_tolerance,
        "investment_goal": profile.investment_goal,
        "time_horizon": profile.time_horizon,
        "experience_level": profile.experience_level,
        "annual_income": str(profile.annual_income) if profile.annual_income else None,
        "net_worth": str(profile.net_worth) if profile.net_worth else None,
        "liquid_assets": str(profile.liquid_assets) if profile.liquid_assets else None,
        "monthly_savings": str(profile.monthly_savings) if profile.monthly_savings else None,
        "max_loss_tolerance": str(profile.max_loss_tolerance)
        if profile.max_loss_tolerance
        else None,
        "volatility_comfort": profile.volatility_comfort,
        "preferred_sectors": profile.preferred_sectors,
        "avoid_sectors": profile.avoid_sectors,
        "esg_preference": profile.esg_preference,
        "dividend_preference": profile.dividend_preference,
    }
    profile_hash = hashlib.md5(json.dumps(profile_hash_data, sort_keys=True).encode()).hexdigest()

    # Check if we need to regenerate analysis (profile changed or no existing analysis)
    should_regenerate = True
    if profile.ai_risk_score is not None and profile.ai_recommendation:
        # Check if profile hash changed (stored in ai_portfolio_suggestion as JSON with hash)
        try:
            stored_data = json.loads(profile.ai_portfolio_suggestion or "{}")
            if isinstance(stored_data, dict) and stored_data.get("profile_hash") == profile_hash:
                should_regenerate = False
        except:
            pass

    # Only regenerate if profile changed or forced
    if should_regenerate or request.force_regenerate:
        # Save AI results to profile with hash
        profile.ai_risk_score = Decimal(str(risk_score))
        profile.ai_recommendation = ai_recommendation
        profile.ai_portfolio_suggestion = json.dumps(
            {
                "portfolio": portfolio,
                "profile_hash": profile_hash,
                "generated_at": datetime.utcnow().isoformat(),
            }
        )
        await db.commit()
    else:
        # Use existing analysis
        try:
            stored_data = json.loads(profile.ai_portfolio_suggestion or "{}")
            if isinstance(stored_data, dict) and "portfolio" in stored_data:
                portfolio = stored_data["portfolio"]
        except:
            pass
        risk_score = float(profile.ai_risk_score) if profile.ai_risk_score else risk_score
        ai_recommendation = profile.ai_recommendation or ai_recommendation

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
    result = await db.execute(select(RiskProfileModel).where(RiskProfileModel.user_id == user_id))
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
            stock["source"] = screener_type
            all_stocks.append(stock)

    return {
        "profile_risk_level": profile.risk_tolerance if profile else "moderate",
        "total": len(all_stocks),
        "stocks": all_stocks[:limit],
    }

"""Risk Profile Entity - User investment profile for AI recommendations"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional
from decimal import Decimal


class RiskTolerance(str, Enum):
    """User's risk tolerance level"""

    VERY_CONSERVATIVE = "very_conservative"  # Minimal risk, stable returns
    CONSERVATIVE = "conservative"  # Low risk, steady growth
    MODERATE = "moderate"  # Balanced risk/reward
    AGGRESSIVE = "aggressive"  # Higher risk for higher returns
    VERY_AGGRESSIVE = "very_aggressive"  # Maximum risk tolerance


class InvestmentGoal(str, Enum):
    """User's primary investment goal"""

    CAPITAL_PRESERVATION = "capital_preservation"  # Protect principal
    INCOME = "income"  # Generate regular income (dividends)
    BALANCED = "balanced"  # Mix of growth and income
    GROWTH = "growth"  # Long-term capital appreciation
    AGGRESSIVE_GROWTH = "aggressive_growth"  # Maximum growth
    SPECULATION = "speculation"  # Short-term trading


class TimeHorizon(str, Enum):
    """User's investment time horizon"""

    SHORT = "short"  # Less than 1 year
    MEDIUM = "medium"  # 1-5 years
    LONG = "long"  # 5-10 years
    VERY_LONG = "very_long"  # 10+ years


class ExperienceLevel(str, Enum):
    """User's investment experience"""

    BEGINNER = "beginner"  # New to investing
    INTERMEDIATE = "intermediate"  # Some experience
    ADVANCED = "advanced"  # Experienced investor
    EXPERT = "expert"  # Professional level


@dataclass
class RiskProfile:
    """
    User's complete investment risk profile
    Used by AI to personalize recommendations
    """

    id: Optional[int]
    user_id: int

    # Risk Assessment
    risk_tolerance: RiskTolerance
    investment_goal: InvestmentGoal
    time_horizon: TimeHorizon
    experience_level: ExperienceLevel

    # Financial Situation
    annual_income: Optional[Decimal] = None  # User's annual income
    net_worth: Optional[Decimal] = None  # Total net worth
    liquid_assets: Optional[Decimal] = None  # Cash and easily sold assets
    monthly_savings: Optional[Decimal] = None  # How much they can invest monthly

    # Investment Preferences
    preferred_sectors: Optional[str] = None  # Comma-separated sectors
    avoid_sectors: Optional[str] = None  # Sectors to avoid
    esg_preference: bool = False  # Environmental/Social/Governance preference
    dividend_preference: bool = False  # Prefer dividend stocks

    # Risk Scenarios
    max_loss_tolerance: Optional[Decimal] = None  # Max % loss before selling
    volatility_comfort: Optional[int] = None  # 1-10 scale

    # AI Analysis Results
    ai_risk_score: Optional[Decimal] = None  # AI calculated risk score (1-100)
    ai_recommendation: Optional[str] = None  # AI personalized advice
    ai_portfolio_suggestion: Optional[str] = None  # Suggested portfolio allocation

    # Timestamps
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def get_screener_types(self) -> list:
        """Get recommended Yahoo screener types based on profile"""
        screener_map = {
            RiskTolerance.VERY_CONSERVATIVE: ["portfolio_anchors", "high_yield_bond"],
            RiskTolerance.CONSERVATIVE: ["portfolio_anchors", "undervalued_large_caps"],
            RiskTolerance.MODERATE: ["undervalued_growth_stocks", "most_actives"],
            RiskTolerance.AGGRESSIVE: ["growth_technology_stocks", "small_cap_gainers"],
            RiskTolerance.VERY_AGGRESSIVE: ["aggressive_small_caps", "day_gainers"],
        }
        return screener_map.get(self.risk_tolerance, ["most_actives"])

    def get_allocation_suggestion(self) -> dict:
        """Get suggested portfolio allocation percentages"""
        allocations = {
            RiskTolerance.VERY_CONSERVATIVE: {
                "bonds": 60,
                "large_cap": 25,
                "mid_cap": 10,
                "small_cap": 0,
                "cash": 5,
            },
            RiskTolerance.CONSERVATIVE: {
                "bonds": 40,
                "large_cap": 35,
                "mid_cap": 15,
                "small_cap": 5,
                "cash": 5,
            },
            RiskTolerance.MODERATE: {
                "bonds": 25,
                "large_cap": 35,
                "mid_cap": 25,
                "small_cap": 10,
                "cash": 5,
            },
            RiskTolerance.AGGRESSIVE: {
                "bonds": 10,
                "large_cap": 30,
                "mid_cap": 30,
                "small_cap": 25,
                "cash": 5,
            },
            RiskTolerance.VERY_AGGRESSIVE: {
                "bonds": 0,
                "large_cap": 20,
                "mid_cap": 35,
                "small_cap": 40,
                "cash": 5,
            },
        }
        return allocations.get(self.risk_tolerance, allocations[RiskTolerance.MODERATE])

    def to_ai_prompt(self) -> str:
        """Generate AI prompt describing user's profile"""
        return f"""
User Investment Profile:
- Risk Tolerance: {self.risk_tolerance.value}
- Investment Goal: {self.investment_goal.value}
- Time Horizon: {self.time_horizon.value}
- Experience Level: {self.experience_level.value}
- Annual Income: ${self.annual_income or 'Not specified'}
- Monthly Savings Capacity: ${self.monthly_savings or 'Not specified'}
- Maximum Loss Tolerance: {self.max_loss_tolerance}%
- Volatility Comfort (1-10): {self.volatility_comfort}
- Preferred Sectors: {self.preferred_sectors or 'No preference'}
- Sectors to Avoid: {self.avoid_sectors or 'None'}
- ESG Preference: {'Yes' if self.esg_preference else 'No'}
- Dividend Preference: {'Yes' if self.dividend_preference else 'No'}

Based on this profile, provide personalized investment recommendations.
"""

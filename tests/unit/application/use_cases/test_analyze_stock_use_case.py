"""Unit tests for AnalyzeStockUseCase"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from decimal import Decimal
from src.application.use_cases.analyze_stock_use_case import AnalyzeStockUseCase
from src.domain.entities.analysis import Analysis, AnalysisType, AnalysisStatus
from src.domain.entities.stock import Stock
from src.domain.entities.user_api_key import LLMProvider
from src.domain.repositories.analysis_repository import IAnalysisRepository
from src.domain.repositories.stock_repository import IStockRepository
from src.domain.services.stock_analysis_service import StockAnalysisService
from src.infrastructure.services.llm_rate_limiter import LLMRateLimiter


class TestAnalyzeStockUseCase:
    """Test AnalyzeStockUseCase"""
    
    @pytest.fixture
    def mock_analysis_repository(self):
        """Mock analysis repository"""
        repo = AsyncMock(spec=IAnalysisRepository)
        return repo
    
    @pytest.fixture
    def mock_stock_repository(self):
        """Mock stock repository"""
        repo = AsyncMock(spec=IStockRepository)
        stock = Stock(
            id=1,
            symbol="AAPL",
            name="Apple Inc.",
            exchange="NASDAQ",
            sector="Technology",
            industry="Consumer Electronics",
        )
        repo.get_by_id = AsyncMock(return_value=stock)
        return repo
    
    @pytest.fixture
    def mock_analysis_service(self):
        """Mock analysis service"""
        service = MagicMock(spec=StockAnalysisService)
        service._get_default_prompt = MagicMock(return_value="Analyze AAPL")
        return service
    
    @pytest.fixture
    def use_case(self, mock_analysis_repository, mock_stock_repository, mock_analysis_service):
        """Create use case instance"""
        return AnalyzeStockUseCase(
            analysis_repository=mock_analysis_repository,
            stock_repository=mock_stock_repository,
            analysis_service=mock_analysis_service,
        )
    
    @pytest.mark.asyncio
    async def test_create_analysis_success(self, use_case, mock_analysis_repository, mock_stock_repository):
        """Test successful analysis creation"""
        # Setup
        created_analysis = Analysis(
            id=1,
            stock_id=1,
            user_id=1,
            analysis_type=AnalysisType.COMPREHENSIVE,
            prompt="Analyze AAPL",
            status=AnalysisStatus.PENDING,
        )
        mock_analysis_repository.create = AsyncMock(return_value=created_analysis)
        
        # Execute
        result = await use_case.create_analysis(
            stock_id=1,
            user_id=1,
            analysis_type="comprehensive",
        )
        
        # Assert
        assert result.id == 1
        assert result.stock_id == 1
        assert result.user_id == 1
        assert result.analysis_type == AnalysisType.COMPREHENSIVE
        assert result.status == AnalysisStatus.PENDING
        mock_stock_repository.get_by_id.assert_called_once_with(1)
        mock_analysis_repository.create.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_create_analysis_stock_not_found(self, use_case, mock_stock_repository):
        """Test analysis creation with non-existent stock"""
        # Setup
        mock_stock_repository.get_by_id = AsyncMock(return_value=None)
        
        # Execute & Assert
        with pytest.raises(ValueError, match="Stock with id 999 not found"):
            await use_case.create_analysis(
                stock_id=999,
                user_id=1,
                analysis_type="comprehensive",
            )
    
    @pytest.mark.asyncio
    async def test_create_analysis_with_custom_prompt(self, use_case, mock_analysis_repository):
        """Test analysis creation with custom prompt"""
        # Setup
        created_analysis = Analysis(
            id=1,
            stock_id=1,
            user_id=1,
            analysis_type=AnalysisType.COMPREHENSIVE,
            prompt="Custom prompt",
            status=AnalysisStatus.PENDING,
        )
        mock_analysis_repository.create = AsyncMock(return_value=created_analysis)
        
        # Execute
        result = await use_case.create_analysis(
            stock_id=1,
            user_id=1,
            analysis_type="comprehensive",
            custom_prompt="Custom prompt",
        )
        
        # Assert
        assert result.prompt == "Custom prompt"
        call_args = mock_analysis_repository.create.call_args[0][0]
        assert call_args.prompt == "Custom prompt"
    
    @pytest.mark.asyncio
    async def test_complete_analysis(self, use_case, mock_analysis_repository):
        """Test completing an analysis"""
        # Setup
        analysis = Analysis(
            id=1,
            stock_id=1,
            user_id=1,
            analysis_type=AnalysisType.COMPREHENSIVE,
            prompt="Analyze AAPL",
            status=AnalysisStatus.IN_PROGRESS,
        )
        
        result_data = {
            "overall_score": 75,
            "recommendation": "buy",
            "confidence": 0.85,
        }
        confidence = Decimal("0.85")
        
        updated_analysis = Analysis(
            id=1,
            stock_id=1,
            user_id=1,
            analysis_type=AnalysisType.COMPREHENSIVE,
            prompt="Analyze AAPL",
            status=AnalysisStatus.COMPLETED,
            result=result_data,
            confidence=confidence,
        )
        
        mock_analysis_repository.get_by_id = AsyncMock(return_value=analysis)
        mock_analysis_repository.update = AsyncMock(return_value=updated_analysis)
        
        # Execute
        result = await use_case.complete_analysis(1, result_data, confidence)
        
        # Assert
        assert result.status == AnalysisStatus.COMPLETED
        assert result.result == result_data
        assert result.confidence == confidence
        mock_analysis_repository.update.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_fail_analysis(self, use_case, mock_analysis_repository):
        """Test failing an analysis"""
        # Setup
        analysis = Analysis(
            id=1,
            stock_id=1,
            user_id=1,
            analysis_type=AnalysisType.COMPREHENSIVE,
            prompt="Analyze AAPL",
            status=AnalysisStatus.IN_PROGRESS,
        )
        
        updated_analysis = Analysis(
            id=1,
            stock_id=1,
            user_id=1,
            analysis_type=AnalysisType.COMPREHENSIVE,
            prompt="Analyze AAPL",
            status=AnalysisStatus.FAILED,
        )
        
        mock_analysis_repository.get_by_id = AsyncMock(return_value=analysis)
        mock_analysis_repository.update = AsyncMock(return_value=updated_analysis)
        
        # Execute
        result = await use_case.fail_analysis(1)
        
        # Assert
        assert result.status == AnalysisStatus.FAILED
        mock_analysis_repository.update.assert_called_once()


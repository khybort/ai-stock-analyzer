# Testing Guide

## Test Structure

```
tests/
├── unit/                    # Unit tests (isolated, fast)
│   ├── domain/
│   │   ├── entities/       # Entity tests
│   │   └── value_objects/   # Value object tests
│   └── application/
│       └── use_cases/       # Use case tests
├── integration/              # Integration tests
│   ├── api/                 # API endpoint tests
│   ├── database/            # Database integration tests
│   ├── kafka/               # Kafka integration tests
│   └── redis/               # Redis integration tests
└── e2e/                     # End-to-end tests
    ├── auth_flow/           # Authentication flow
    ├── analysis_flow/       # Analysis creation flow
    └── realtime_flow/       # Real-time updates flow
```

## Running Tests

### All Tests
```bash
pytest
```

### Unit Tests Only
```bash
pytest tests/unit/ -v
```

### Integration Tests Only
```bash
pytest tests/integration/ -v
```

### E2E Tests Only
```bash
pytest tests/e2e/ -v
```

### With Coverage
```bash
pytest --cov=src --cov-report=html
```

### Specific Test File
```bash
pytest tests/unit/domain/entities/test_user.py -v
```

### Specific Test Function
```bash
pytest tests/unit/domain/entities/test_user.py::TestUser::test_user_creation -v
```

### With Markers
```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Skip slow tests
pytest -m "not slow"
```

## Test Fixtures

### Database Fixtures
- `db_session`: Async database session (in-memory SQLite)
- `test_engine`: Test database engine

### User Fixtures
- `test_user`: Regular user (FREE role)
- `test_admin_user`: Admin user
- `test_premium_user`: Premium user

## Writing Tests

### Unit Test Example
```python
def test_user_creation():
    """Test user creation"""
    user = User(
        id=1,
        email="test@example.com",
        password_hash="hash",
        role=UserRole.FREE,
    )
    assert user.id == 1
    assert user.email == "test@example.com"
```

### Integration Test Example
```python
@pytest.mark.integration
async def test_create_analysis_endpoint(db_session, test_user):
    """Test analysis creation endpoint"""
    # Test implementation
    ...
```

### E2E Test Example
```python
@pytest.mark.e2e
async def test_analysis_flow(client, test_user):
    """Test complete analysis flow"""
    # 1. Login
    # 2. Create analysis
    # 3. Check status
    # 4. Get results
    ...
```

## Test Coverage Goals

- **Domain Layer**: 90%+
- **Application Layer**: 85%+
- **Infrastructure Layer**: 80%+
- **API Layer**: 75%+

## Best Practices

1. **Isolation**: Each test should be independent
2. **Fast**: Unit tests should run quickly
3. **Clear Names**: Test names should describe what they test
4. **Arrange-Act-Assert**: Follow AAA pattern
5. **Mock External Dependencies**: Don't call real APIs in unit tests
6. **Use Fixtures**: Reuse common setup code
7. **Test Edge Cases**: Test both happy path and error cases

## Continuous Integration

Tests run automatically on:
- Pull requests
- Pushes to main branch
- Scheduled nightly runs

## Debugging Tests

### Run with Print Statements
```bash
pytest -s
```

### Run with PDB (Python Debugger)
```bash
pytest --pdb
```

### Run with Verbose Output
```bash
pytest -vv
```

### Show Local Variables on Failure
```bash
pytest -l
```


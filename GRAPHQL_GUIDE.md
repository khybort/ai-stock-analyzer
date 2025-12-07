# GraphQL API Guide

Comprehensive guide for using the GraphQL API in AI Stock Analyzer.

## 📋 Table of Contents

1. [Overview](#overview)
2. [Getting Started](#getting-started)
3. [Authentication](#authentication)
4. [Queries](#queries)
5. [Mutations](#mutations)
6. [Subscriptions](#subscriptions)
7. [Error Handling](#error-handling)
8. [Best Practices](#best-practices)

## 🚀 Overview

The GraphQL API provides a flexible, type-safe way to interact with the backend. It allows you to:

- Request exactly the data you need
- Get multiple resources in a single request
- Subscribe to real-time updates
- Benefit from strong typing and introspection

**GraphQL Endpoint**: `http://localhost:8000/graphql`

**GraphQL Playground**: Available at the same endpoint (in development mode)

## 🔐 Authentication

GraphQL uses the same JWT authentication as REST API.

### Getting an Access Token

```graphql
mutation Login {
  login(input: {
    email: "user@example.com"
    password: "password123"
  }) {
    accessToken
    refreshToken
    expiresIn
  }
}
```

### Using the Token

Include the token in the `Authorization` header:

```http
Authorization: Bearer <access_token>
```

### Refresh Token

```graphql
mutation RefreshToken {
  refreshToken(input: {
    refreshToken: "<refresh_token>"
  }) {
    accessToken
    refreshToken
    expiresIn
  }
}
```

## 📊 Queries

### Get Current User

```graphql
query Me {
  me {
    id
    email
    role
    createdAt
  }
}
```

### Search Stocks

```graphql
query SearchStocks($query: String!, $limit: Int) {
  searchStocks(query: $query, limit: $limit) {
    id
    symbol
    name
    exchange
    sector
    industry
    currentPrice {
      price
      volume
      timestamp
      changePercent
    }
  }
}
```

**Variables:**
```json
{
  "query": "AAPL",
  "limit": 10
}
```

### Get Stock Detail

```graphql
query StockDetail($symbol: String!) {
  stockDetail(symbol: $symbol) {
    id
    symbol
    name
    exchange
    currentPrice {
      price
      volume
      timestamp
      openPrice
      highPrice
      lowPrice
      closePrice
      changePercent
    }
    priceHistory {
      price
      volume
      timestamp
    }
    latestAnalysis {
      id
      analysisType
      status
      confidence
      result
      createdAt
    }
    recommendations {
      id
      recommendation
      confidence
      reasoning
      createdAt
    }
  }
}
```

### List Analyses

```graphql
query Analyses($stockId: Int, $limit: Int, $offset: Int) {
  analyses(stockId: $stockId, limit: $limit, offset: $offset) {
    id
    stockId
    analysisType
    status
    confidence
    result
    provider
    modelName
    createdAt
    completedAt
  }
}
```

### List Schedules

```graphql
query Schedules($status: String, $limit: Int, $offset: Int) {
  schedules(status: $status, limit: $limit, offset: $offset) {
    id
    stockId
    analysisType
    frequency
    status
    nextRunAt
    lastRunAt
    createdAt
  }
}
```

### List Widgets

```graphql
query Widgets($widgetType: String, $limit: Int, $offset: Int) {
  widgets(widgetType: $widgetType, limit: $limit, offset: $offset) {
    id
    widgetType
    title
    config
    positionX
    positionY
    width
    height
    createdAt
  }
}
```

### Get Dashboard Summary

```graphql
query DashboardSummary {
  dashboardSummary {
    totalAnalyses
    activeSchedules
    totalWidgets
    recentAnalyses {
      id
      stockId
      analysisType
      status
      createdAt
    }
    topRecommendations {
      id
      stockId
      recommendation
      confidence
    }
  }
}
```

## ✏️ Mutations

### Register User

```graphql
mutation Register($input: RegisterInput!) {
  register(input: $input) {
    id
    email
    role
    createdAt
  }
}
```

**Variables:**
```json
{
  "input": {
    "email": "user@example.com",
    "password": "password123",
    "confirmPassword": "password123"
  }
}
```

### Create Analysis

```graphql
mutation CreateAnalysis($input: CreateAnalysisWithProviderInput!) {
  createAnalysisWithProvider(input: $input) {
    id
    stockId
    analysisType
    status
    provider
    modelName
    createdAt
  }
}
```

**Variables:**
```json
{
  "input": {
    "stockId": 1,
    "analysisType": "comprehensive",
    "provider": "openai",
    "modelName": "gpt-4",
    "prompt": "Analyze this stock"
  }
}
```

### Create Schedule

```graphql
mutation CreateSchedule($input: CreateScheduleInput!) {
  createSchedule(input: $input) {
    id
    stockId
    analysisType
    frequency
    status
    nextRunAt
    createdAt
  }
}
```

### Create Widget

```graphql
mutation CreateWidget($input: CreateWidgetInput!) {
  createWidget(input: $input) {
    id
    widgetType
    title
    config
    positionX
    positionY
    width
    height
    createdAt
  }
}
```

### Create API Key

```graphql
mutation CreateAPIKey($input: CreateAPIKeyInput!) {
  createApiKey(input: $input) {
    id
    provider
    modelName
    isActive
    createdAt
  }
}
```

**Variables:**
```json
{
  "input": {
    "provider": "openai",
    "apiKey": "sk-...",
    "modelName": "gpt-4"
  }
}
```

## 📡 Subscriptions

### Stock Price Updates

```graphql
subscription StockPriceUpdates($symbol: String!) {
  stockPriceUpdates(symbol: $symbol) {
    price
    volume
    timestamp
    changePercent
  }
}
```

### Analysis Updates

```graphql
subscription AnalysisUpdates($analysisId: Int!) {
  analysisUpdates(analysisId: $analysisId) {
    id
    status
    confidence
    result
    completedAt
  }
}
```

### Dashboard Updates

```graphql
subscription DashboardUpdates {
  dashboardUpdates {
    totalAnalyses
    activeSchedules
    recentAnalyses {
      id
      status
    }
    topRecommendations {
      id
      recommendation
      confidence
    }
  }
}
```

## ⚠️ Error Handling

GraphQL returns errors in a standardized format:

```json
{
  "errors": [
    {
      "message": "Invalid email or password",
      "extensions": {
        "code": "AUTHENTICATION_ERROR",
        "field": "email"
      }
    }
  ],
  "data": null
}
```

### Common Error Codes

- `AUTHENTICATION_ERROR`: Invalid or missing token
- `AUTHORIZATION_ERROR`: Insufficient permissions
- `VALIDATION_ERROR`: Invalid input data
- `NOT_FOUND`: Resource not found
- `RATE_LIMIT_EXCEEDED`: Too many requests
- `INTERNAL_ERROR`: Server error

## 💡 Best Practices

### 1. Request Only Needed Fields

**Bad:**
```graphql
query Stock {
  stock(symbol: "AAPL") {
    id
    symbol
    name
    exchange
    sector
    industry
    createdAt
    # But we only need symbol and name
  }
}
```

**Good:**
```graphql
query Stock {
  stock(symbol: "AAPL") {
    symbol
    name
  }
}
```

### 2. Use Fragments for Reusable Fields

```graphql
fragment StockPriceFields on StockPriceType {
  price
  volume
  timestamp
  changePercent
}

query StockDetail($symbol: String!) {
  stockDetail(symbol: $symbol) {
    currentPrice {
      ...StockPriceFields
    }
    priceHistory {
      ...StockPriceFields
    }
  }
}
```

### 3. Use Variables for Dynamic Values

**Bad:**
```graphql
query {
  searchStocks(query: "AAPL", limit: 10)
}
```

**Good:**
```graphql
query SearchStocks($query: String!, $limit: Int) {
  searchStocks(query: $query, limit: $limit)
}
```

### 4. Handle Loading and Error States

```typescript
const { data, loading, error } = useQuery(SEARCH_STOCKS_QUERY, {
  variables: { query: "AAPL" },
});

if (loading) return <LoadingSpinner />;
if (error) return <ErrorMessage error={error} />;
return <StockList stocks={data.searchStocks} />;
```

### 5. Use Subscriptions for Real-time Data

For data that changes frequently (stock prices, analysis status), use subscriptions instead of polling:

```typescript
const { data } = useSubscription(STOCK_PRICE_UPDATES_SUBSCRIPTION, {
  variables: { symbol: "AAPL" },
});
```

## 🔍 Schema Introspection

You can query the schema itself:

```graphql
query IntrospectionQuery {
  __schema {
    types {
      name
      fields {
        name
        type {
          name
        }
      }
    }
  }
}
```

## 📚 Additional Resources

- [GraphQL Documentation](https://graphql.org/learn/)
- [Strawberry GraphQL](https://strawberry.rocks/)
- [Apollo Client](https://www.apollographql.com/docs/react/)


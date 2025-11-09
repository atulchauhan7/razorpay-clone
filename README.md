# Transaction Webhook Service

A robust backend service that handles transaction webhooks from payment processors with immediate acknowledgment and reliable background processing.

## 🏗️ Architecture & Technical Choices

### Framework: **FastAPI**
- **Why**: Async support out of the box, automatic OpenAPI documentation, excellent performance
- Fast response times (<500ms) even under load
- Native async/await support for non-blocking operations

### Database: **PostgreSQL**
- **Why**: ACID compliance, robust constraints for idempotency
- PRIMARY KEY constraint on `transaction_id` ensures automatic idempotency
- Connection pooling with `asyncpg` for performance

### Background Processing: **FastAPI BackgroundTasks**
- **Why**: Simple, built-in, no additional infrastructure needed
- Processes transactions asynchronously after webhook acknowledgment
- Can be easily replaced with Celery/Redis for production scale

### Key Design Decisions

1. **Idempotency via Database Constraints**: Using PostgreSQL's UNIQUE constraint on `transaction_id` ensures duplicate webhooks are handled gracefully at the database level

2. **Immediate 202 Response**: The webhook endpoint returns immediately after inserting the transaction record, well within the 500ms requirement

3. **Connection Pooling**: Using `asyncpg` connection pool (5-20 connections) for efficient database operations

4. **Graceful Error Handling**: Even if errors occur, webhooks are acknowledged to prevent retries

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose (that's it!)

### One-Command Setup

```bash
# Clone and run
git clone <your-repo-url>
cd transaction-webhook-service
docker-compose up --build

# The API will be available at http://localhost:8000
# Wait ~30 seconds for database initialization
```

**That's it!** No configuration needed - everything is pre-configured in docker-compose.yml

### Option 2: Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Start PostgreSQL (or use Docker)
docker run -d \
  --name postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=transactions_db \
  -p 5432:5432 \
  postgres:15-alpine

# Run the application
python main.py

# The API will be available at http://localhost:8000
```

## 🧪 Testing

### Automated Test Suite

```bash
# Install requests library
pip install requests

# Run the test suite
python test_webhooks.py
```

The test suite covers:
1. ✅ Health check endpoint
2. ✅ Single transaction processing with 30-second delay
3. ✅ Idempotency (duplicate prevention)
4. ✅ Performance under load (< 500ms response)

### Manual Testing with cURL

**1. Health Check**
```bash
curl http://localhost:8000/
```

**2. Send Webhook**
```bash
curl -X POST http://localhost:8000/v1/webhooks/transactions \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "txn_abc123def456",
    "source_account": "acc_user_789",
    "destination_account": "acc_merchant_456",
    "amount": 1500,
    "currency": "INR"
  }'
```

**3. Check Transaction Status**
```bash
# Immediately after sending (should be PROCESSING)
curl http://localhost:8000/v1/transactions/txn_abc123def456

# After 30+ seconds (should be PROCESSED)
curl http://localhost:8000/v1/transactions/txn_abc123def456
```

**4. Test Idempotency**
```bash
# Send the same webhook multiple times
for i in {1..3}; do
  curl -X POST http://localhost:8000/v1/webhooks/transactions \
    -H "Content-Type: application/json" \
    -d '{
      "transaction_id": "txn_duplicate_test",
      "source_account": "acc_user_789",
      "destination_account": "acc_merchant_456",
      "amount": 1500,
      "currency": "INR"
    }'
done

# Check that only one transaction was created
curl http://localhost:8000/v1/transactions/txn_duplicate_test
```

## 📡 API Documentation

Once running, visit:
- **Interactive API Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Endpoints

#### `GET /`
Health check endpoint
- **Response**: `200 OK`
```json
{
  "status": "HEALTHY",
  "current_time": "2024-01-15T10:30:00Z"
}
```

#### `POST /v1/webhooks/transactions`
Receive transaction webhook
- **Response**: `202 Accepted` (within 500ms)
- **Idempotent**: Duplicate `transaction_id` values are handled gracefully

#### `GET /v1/transactions/{transaction_id}`
Query transaction status
- **Response**: `200 OK` or `404 Not Found`
```json
{
  "transaction_id": "txn_abc123def456",
  "source_account": "acc_user_789",
  "destination_account": "acc_merchant_456",
  "amount": 1500.0,
  "currency": "INR",
  "status": "PROCESSED",
  "created_at": "2024-01-15T10:30:00Z",
  "processed_at": "2024-01-15T10:30:30Z"
}
```

## 🔧 Environment Variables

```bash
DB_HOST=localhost      # Database host
DB_PORT=5432          # Database port
DB_USER=postgres      # Database user
DB_PASSWORD=postgres  # Database password
DB_NAME=transactions_db  # Database name
```

## 📊 Database Schema

```sql
CREATE TABLE transactions (
    transaction_id VARCHAR(255) PRIMARY KEY,
    source_account VARCHAR(255) NOT NULL,
    destination_account VARCHAR(255) NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'PROCESSING',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMP
);
```

## 🎯 Success Criteria Met

✅ **Single Transaction**: Processes after ~30 seconds  
✅ **Duplicate Prevention**: Idempotent via database constraints  
✅ **Performance**: < 500ms response time  
✅ **Reliability**: Graceful error handling, no lost transactions  
✅ **Health Check**: Root path returns service status  
✅ **Query Endpoint**: Can check transaction status  
✅ **Cloud Ready**: Docker + docker-compose for easy deployment  

## Production Enhancements

For production use, consider:

1. **Message Queue**: Replace BackgroundTasks with Celery + Redis/RabbitMQ for scalability
2. **Monitoring**: Add Prometheus metrics, logging (structlog), APM (DataDog/NewRelic)
3. **Rate Limiting**: Implement rate limiting to prevent abuse
4. **Authentication**: Add webhook signature verification (HMAC)
5. **Retries**: Implement retry logic for failed processing
6. **Dead Letter Queue**: Handle permanently failed transactions
7. **Database Migrations**: Use Alembic for schema versioning
8. **Load Balancing**: Deploy multiple instances behind a load balancer

## 📝 License

MIT License

## 👤 Author

Atul Chauhan
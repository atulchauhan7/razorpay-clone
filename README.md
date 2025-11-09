🎯 Solution OverviewTech Stack:

FastAPI - Fast, modern Python framework with async support
PostgreSQL - Reliable database with ACID guarantees
asyncpg - High-performance async PostgreSQL driver
Docker - For easy deployment

✨ Key Features
Fast Response - Webhook endpoint responds in <500ms by acknowledging immediately and processing in background
Idempotency - Database PRIMARY KEY constraint prevents duplicate processing
Background Processing - 30-second delay simulates external API calls
All Endpoints - Health check, webhook receiver, and transaction query
Production Ready - Docker setup, connection pooling, error handling

📁 Files Created
main.py - Complete FastAPI application
requirements.txt - Python dependencies
Dockerfile - Container configuration
docker-compose.yml - Local development setup with PostgreSQL
.env.example - Environment variables template
test_webhooks.py - Automated test suite

// Quick Start

# Start everything with Docker
docker-compose up --build

# Run tests (in another terminal)
pip install requests
python test_webhooks.py
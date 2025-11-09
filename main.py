from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from datetime import datetime
from typing import Optional
import asyncio
import asyncpg
import os
from contextlib import asynccontextmanager

# Database connection pool
db_pool = None

class TransactionWebhook(BaseModel):
    transaction_id: str
    source_account: str
    destination_account: str
    amount: float
    currency: str

class TransactionResponse(BaseModel):
    transaction_id: str
    source_account: str
    destination_account: str
    amount: float
    currency: str
    status: str
    created_at: datetime
    processed_at: Optional[datetime] = None

class HealthResponse(BaseModel):
    status: str
    current_time: str

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create database connection pool
    global db_pool
    db_pool = await asyncpg.create_pool(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
        database=os.getenv("DB_NAME", "transactions_db"),
        min_size=5,
        max_size=20
    )
    
    # Create table if it doesn't exist
    async with db_pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                transaction_id VARCHAR(255) PRIMARY KEY,
                source_account VARCHAR(255) NOT NULL,
                destination_account VARCHAR(255) NOT NULL,
                amount DECIMAL(10, 2) NOT NULL,
                currency VARCHAR(10) NOT NULL,
                status VARCHAR(20) NOT NULL DEFAULT 'PROCESSING',
                created_at TIMESTAMP NOT NULL DEFAULT NOW(),
                processed_at TIMESTAMP
            )
        """)
    
    yield
    
    # Shutdown: Close database connection pool
    await db_pool.close()

app = FastAPI(title="Transaction Webhook Service", lifespan=lifespan)

async def process_transaction(transaction_id: str):
    """Background task to process transaction with 30-second delay"""
    try:
        # Simulate external API call with 30-second delay
        await asyncio.sleep(30)
        
        # Update transaction status to PROCESSED
        async with db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE transactions 
                SET status = 'PROCESSED', processed_at = NOW()
                WHERE transaction_id = $1
            """, transaction_id)
            
    except Exception as e:
        # Handle errors gracefully - mark as failed
        async with db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE transactions 
                SET status = 'FAILED', processed_at = NOW()
                WHERE transaction_id = $1
            """, transaction_id)

@app.get("/", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return {
        "status": "HEALTHY",
        "current_time": datetime.utcnow().isoformat() + "Z"
    }

@app.post("/v1/webhooks/transactions", status_code=202)
async def receive_webhook(
    webhook: TransactionWebhook,
    background_tasks: BackgroundTasks
):
    """
    Receive transaction webhook and process asynchronously.
    Returns 202 Accepted immediately, processes in background.
    Implements idempotency - duplicate transaction_ids are handled gracefully.
    """
    try:
        # Attempt to insert transaction (idempotency via PRIMARY KEY constraint)
        async with db_pool.acquire() as conn:
            try:
                await conn.execute("""
                    INSERT INTO transactions 
                    (transaction_id, source_account, destination_account, amount, currency, status, created_at)
                    VALUES ($1, $2, $3, $4, $5, 'PROCESSING', NOW())
                """, 
                    webhook.transaction_id,
                    webhook.source_account,
                    webhook.destination_account,
                    webhook.amount,
                    webhook.currency
                )
                
                # Only schedule background processing for new transactions
                background_tasks.add_task(process_transaction, webhook.transaction_id)
                
            except asyncpg.UniqueViolationError:
                # Transaction already exists - idempotency check passed
                # Don't process again, just acknowledge
                pass
        
        # Return 202 Accepted immediately (within 500ms)
        return {"message": "Webhook received"}
        
    except Exception as e:
        # Even on error, return 202 to acknowledge receipt
        # Log error for monitoring in production
        return {"message": "Webhook received"}

@app.get("/v1/transactions/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(transaction_id: str):
    """Query endpoint to retrieve transaction status"""
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT transaction_id, source_account, destination_account, 
                   amount, currency, status, created_at, processed_at
            FROM transactions
            WHERE transaction_id = $1
        """, transaction_id)
        
        if not row:
            raise HTTPException(status_code=404, detail="Transaction not found")
        
        return {
            "transaction_id": row["transaction_id"],
            "source_account": row["source_account"],
            "destination_account": row["destination_account"],
            "amount": float(row["amount"]),
            "currency": row["currency"],
            "status": row["status"],
            "created_at": row["created_at"],
            "processed_at": row["processed_at"]
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
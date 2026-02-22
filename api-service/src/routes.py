from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .database import get_db
from .models import Order, OrderStatus
from .services.event_publisher import publisher
from pydantic import BaseModel, condecimal
from typing import List
import uuid

router = APIRouter()

class OrderItem(BaseModel):
    product_id: str
    quantity: int
    price: float

class OrderCreate(BaseModel):
    customer_id: uuid.UUID
    items: List[OrderItem]
    total_amount: float
    idempotency_key: str

@router.post("/orders", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_order(order_in: OrderCreate, db: AsyncSession = Depends(get_db)):
    # Check for existing idempotency_key
    stmt = select(Order).where(Order.idempotency_key == order_in.idempotency_key)
    result = await db.execute(stmt)
    existing_order = result.scalar_one_or_none()
    
    if existing_order:
        # Return the existing order if it already exists (Idempotency)
        return {
            "order_id": str(existing_order.id),
            "status": existing_order.status,
            "message": "Order already exists."
        }

    # Create new order
    new_order = Order(
        customer_id=order_in.customer_id,
        items=[item.model_dump() for item in order_in.items],
        total_amount=order_in.total_amount,
        status=OrderStatus.PENDING,
        idempotency_key=order_in.idempotency_key
    )
    
    db.add(new_order)
    try:
        await db.commit()
        await db.refresh(new_order)
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

    # Publish event
    order_data = {
        "id": str(new_order.id),
        "customer_id": str(new_order.customer_id),
        "items": new_order.items,
        "total_amount": new_order.total_amount,
        "idempotency_key": new_order.idempotency_key
    }
    
    try:
        await publisher.publish_order_created(order_data)
    except Exception as e:
        # In a real system, we might want to use the Transactional Outbox pattern
        # For now, we'll just log any publishing error
        print(f"Failed to publish event: {e}")
        # Note: The order is still PENDING in DB, so consumer won't pick it up
        # but the user gets a 201. Improved error handling would be better.

    return {
        "order_id": str(new_order.id),
        "status": new_order.status,
        "message": "Order received and processing initiated."
    }

@router.get("/orders/{order_id}")
async def get_order(order_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    stmt = select(Order).where(Order.id == order_id)
    result = await db.execute(stmt)
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    return {
        "order_id": str(order.id),
        "status": order.status,
        "customer_id": str(order.customer_id),
        "total_amount": float(order.total_amount),
        "items": order.items,
        "created_at": order.created_at.isoformat()
    }

@router.get("/health")
async def health_check():
    return {"status": "healthy"}

"""
Price Alerts API — VogueVector
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
POST /api/v1/alerts         — Create alert
GET  /api/v1/alerts?email=  — List alerts for email
DELETE /api/v1/alerts/{id}  — Delete alert
"""
from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from pydantic import BaseModel, EmailStr
from datetime import datetime, timezone
from loguru import logger
from bson import ObjectId

router = APIRouter()


class AlertCreate(BaseModel):
    user_email: str
    product_id: str
    product_title: str
    target_price: float
    platform: str = "Any"
    product_link: str = ""
    current_price: float = 0.0


class AlertOut(BaseModel):
    id: str
    user_email: str
    product_id: str
    product_title: str
    target_price: float
    platform: str
    current_price: float
    product_link: str
    is_active: bool
    created_at: str
    last_triggered_at: str | None


def _doc_to_out(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "user_email": doc.get("user_email", ""),
        "product_id": doc.get("product_id", ""),
        "product_title": doc.get("product_title", ""),
        "target_price": doc.get("target_price", 0),
        "platform": doc.get("platform", "Any"),
        "current_price": doc.get("current_price", 0),
        "product_link": doc.get("product_link", ""),
        "is_active": doc.get("is_active", True),
        "created_at": doc.get("created_at", ""),
        "last_triggered_at": doc.get("last_triggered_at"),
    }


@router.post("/", status_code=201)
async def create_alert(payload: AlertCreate):
    """Create a new price drop alert."""
    try:
        from app.core.database import get_db
        db = await get_db()

        # Check for duplicate
        existing = await db.price_alerts.find_one({
            "user_email": payload.user_email,
            "product_id": payload.product_id,
            "is_active": True,
        })
        if existing:
            return {"status": "exists", "alert": _doc_to_out(existing)}

        doc = {
            **payload.model_dump(),
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_triggered_at": None,
            "trigger_count": 0,
        }
        result = await db.price_alerts.insert_one(doc)
        created = await db.price_alerts.find_one({"_id": result.inserted_id})
        logger.info(f"[Alerts] Created alert for {payload.user_email} → {payload.product_title} @ ₹{payload.target_price}")
        return {"status": "created", "alert": _doc_to_out(created)}

    except Exception as e:
        logger.error(f"[Alerts] Create error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
async def list_alerts(email: str = Query(..., description="User email")):
    """List all active alerts for a given email."""
    try:
        from app.core.database import get_db
        db = await get_db()

        cursor = db.price_alerts.find({"user_email": email}).sort("created_at", -1).limit(50)
        docs = await cursor.to_list(length=50)
        return {"status": "success", "alerts": [_doc_to_out(d) for d in docs]}

    except Exception as e:
        logger.error(f"[Alerts] List error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{alert_id}")
async def delete_alert(alert_id: str):
    """Delete (deactivate) a price alert."""
    try:
        from app.core.database import get_db
        db = await get_db()

        try:
            oid = ObjectId(alert_id)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid alert ID")

        result = await db.price_alerts.update_one(
            {"_id": oid},
            {"$set": {"is_active": False}},
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Alert not found")
        return {"status": "deleted", "alert_id": alert_id}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[Alerts] Delete error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

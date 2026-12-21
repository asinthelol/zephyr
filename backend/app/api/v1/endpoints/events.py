"""
Event tracking endpoints
"""

import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models.event import Event
from app.models.api_key import APIKey
from app.schemas.event import EventCreate, EventResponse
from app.services.event_service import EventService
from app.core.security import require_admin, validate_api_key

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    event: EventCreate,
    db: Session = Depends(get_db),
    api_key: APIKey = Depends(validate_api_key)
):
    """
    Create a new event with enriched data (browser, OS, device type)
    Requires valid API key in X-API-Key header.
    """
    
    try:
        db_event = EventService.create_event(db, event)
        return db_event
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception:
        logger.exception("Error creating event")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error creating event"
        )


@router.get("/", response_model=List[EventResponse], dependencies=[Depends(require_admin)])
def get_events(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Get list of events
    """
    
    events = db.query(Event).offset(skip).limit(limit).all()
    return events


@router.get("/{event_id}", response_model=EventResponse, dependencies=[Depends(require_admin)])
def get_event(
    event_id: int,
    db: Session = Depends(get_db)
):
    """
    Get a specific event by ID
    """
    
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )
    return event

"""
Analytics data endpoints
"""

import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.analytics import AnalyticsResponse, MetricData
from app.services.analytics_service import AnalyticsService
from app.utils.time_ranges import get_time_range, get_available_ranges

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/overview")
def get_overview(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range (30m, 1h, 24h, today, yesterday, 7d, 30d, etc.)"),
    db: Session = Depends(get_db)
):
    """
    Get comprehensive overview analytics including events, sessions, users, and durations
    """
    
    try:
        # Use time_range if provided, otherwise use start_date/end_date
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        stats = AnalyticsService.get_overview_stats(db, start_date, end_date)
        return {
            "metric": "overview",
            "data": {
                "unique_users": stats["unique_visitors"],
                "pageviews": stats["page_views"],
                "sessions": stats["total_sessions"],
                "pages_per_session": round(stats["avg_pages_per_session"], 2),
                "session_duration": round(stats["avg_session_duration"], 2),
                "bounce_rate": round(stats["bounce_rate"], 2)
            },
            "start_date": start_date,
            "end_date": end_date
        }
    except Exception:
        logger.exception("Error getting overview stats")
        raise HTTPException(
            status_code=500,
            detail="Error getting overview stats"
        )


@router.get("/events")
def get_events_analytics(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get event analytics
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        stats = AnalyticsService.get_overview_stats(db, start_date, end_date)
        return {
            "metric": "events",
            "data": [{"label": "total_events", "value": stats["total_events"]}],
            "total": stats["total_events"],
            "start_date": start_date,
            "end_date": end_date
        }
    except Exception:
        logger.exception("Error getting events analytics")
        raise HTTPException(
            status_code=500,
            detail="Error getting events analytics"
        )


@router.get("/sessions")
def get_sessions_analytics(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get session analytics
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        stats = AnalyticsService.get_overview_stats(db, start_date, end_date)
        avg_duration = stats.get("avg_session_duration", 0)
        total_sessions = stats["total_sessions"]
        avg_page_views = stats.get("avg_pages_per_session", 0)
        
        return {
            "metric": "sessions",
            "data": [
                {"label": "total_sessions", "value": total_sessions},
                {"label": "avg_duration", "value": avg_duration},
                {"label": "avg_page_views", "value": avg_page_views}
            ],
            "total": total_sessions,
            "start_date": start_date,
            "end_date": end_date
        }
    except Exception:
        logger.exception("Error getting sessions analytics")
        raise HTTPException(
            status_code=500,
            detail="Error getting sessions analytics"
        )


@router.get("/events/by-type")
def get_events_by_type(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get event counts grouped by event type
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        events = AnalyticsService.get_events_by_type(db, start_date, end_date)
        return {"events": events}
    except Exception:
        logger.exception("Error getting events by type")
        raise HTTPException(
            status_code=500,
            detail="Error getting events by type"
        )


@router.get("/events/timeline")
def get_events_timeline(
    interval: str = Query("day", pattern="^(hour|day|week|month)$"),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get event counts over time grouped by interval
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        timeline = AnalyticsService.get_events_timeline(db, interval, start_date, end_date)
        return {"timeline": timeline, "interval": interval}
    except Exception:
        logger.exception("Error getting events timeline")
        raise HTTPException(
            status_code=500,
            detail="Error getting events timeline"
        )


@router.get("/pages/top")
def get_top_pages(
    limit: int = Query(10, ge=1, le=100),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get top pages by view count
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        pages = AnalyticsService.get_top_pages(db, limit, start_date, end_date)
        return {"pages": pages}
    except Exception:
        logger.exception("Error getting top pages")
        raise HTTPException(
            status_code=500,
            detail="Error getting top pages"
        )


@router.get("/traffic/device")
def get_traffic_by_device(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get traffic distribution by device type (mobile, tablet, desktop, bot)
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        traffic = AnalyticsService.get_traffic_by_device(db, start_date, end_date)
        return {"traffic": traffic}
    except Exception:
        logger.exception("Error getting traffic by device")
        raise HTTPException(
            status_code=500,
            detail="Error getting traffic by device"
        )


@router.get("/traffic/browser")
def get_traffic_by_browser(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get traffic dis
    tribution by browser (Chrome, Firefox, Safari, etc.)
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        traffic = AnalyticsService.get_traffic_by_browser(db, start_date, end_date)
        return {"traffic": traffic}
    except Exception:
        logger.exception("Error getting traffic by browser")
        raise HTTPException(
            status_code=500,
            detail="Error getting traffic by browser"
        )


@router.get("/traffic/location")
def get_traffic_by_location(
    limit: int = Query(10, ge=1, le=100),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get traffic distribution by geographic location (country/city)
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        traffic = AnalyticsService.get_traffic_by_location(db, limit, start_date, end_date)
        return {"traffic": traffic}
    except Exception:
        logger.exception("Error getting traffic by location")
        raise HTTPException(
            status_code=500,
            detail="Error getting traffic by location"
        )


@router.get("/sessions/bounce-rate")
def get_bounce_rate(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get bounce rate (percentage of sessions with only 1 page view)
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        bounce_rate = AnalyticsService.get_bounce_rate(db, start_date, end_date)
        return {
            "bounce_rate": bounce_rate,
            "description": "Percentage of sessions with only 1 page view"
        }
    except Exception:
        logger.exception("Error getting bounce rate")
        raise HTTPException(
            status_code=500,
            detail="Error getting bounce rate"
        )


@router.get("/traffic/channel")
def get_traffic_by_channel(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get traffic distribution by channel (direct, organic_search, social, referral, unknown)
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        traffic = AnalyticsService.get_traffic_by_channel(db, start_date, end_date)
        return {"traffic": traffic}
    except Exception:
        logger.exception("Error getting traffic by channel")
        raise HTTPException(
            status_code=500,
            detail="Error getting traffic by channel"
        )


@router.get("/pages/analytics")
def get_page_analytics(
    limit: int = Query(50, ge=1, le=100),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get comprehensive page analytics including views, unique users, and sessions per page
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        pages = AnalyticsService.get_page_analytics(db, limit, start_date, end_date)
        return {"pages": pages}
    except Exception:
        logger.exception("Error getting page analytics")
        raise HTTPException(
            status_code=500,
            detail="Error getting page analytics"
        )


@router.get("/pages/entry")
def get_entry_pages(
    limit: int = Query(10, ge=1, le=100),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get top entry pages (landing pages) by session count
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        pages = AnalyticsService.get_entry_pages(db, limit, start_date, end_date)
        return {"pages": pages}
    except Exception:
        logger.exception("Error getting entry pages")
        raise HTTPException(
            status_code=500,
            detail="Error getting entry pages"
        )


@router.get("/pages/exit")
def get_exit_pages(
    limit: int = Query(10, ge=1, le=100),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    time_range: Optional[str] = Query(None, description="Preset time range"),
    db: Session = Depends(get_db)
):
    """
    Get top exit pages by session count
    """
    
    try:
        if time_range:
            start_date, end_date = get_time_range(time_range)
        
        pages = AnalyticsService.get_exit_pages(db, limit, start_date, end_date)
        return {"pages": pages}
    except Exception:
        logger.exception("Error getting exit pages")
        raise HTTPException(
            status_code=500,
            detail="Error getting exit pages"
        )

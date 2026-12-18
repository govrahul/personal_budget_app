from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Response
from icalendar import Calendar, Event
from pydantic import BaseModel
from sqlmodel import Session, select
from app.config import settings
from app.database import get_session
from app.models import RecurringEvent
from app.security import require_token
from app.services.cashflow_forecast import build_month_forecast

router = APIRouter(prefix="/api/calendar", tags=["calendar"])


class RecurringEventCreate(BaseModel):
    title: str
    event_type: str  # "income", "bill", "savings_transfer", "reminder"
    amount: float
    frequency: str  # "semi_monthly", "monthly", "biweekly", "once"
    anchor_days: str
    envelope_id: int | None = None
    auto_match_plaid: bool = True


@router.get("/events", dependencies=[Depends(require_token)])
def list_events(session: Session = Depends(get_session)) -> list[RecurringEvent]:
    return list(session.exec(select(RecurringEvent).where(RecurringEvent.is_active == True)).all())


@router.post("/events", status_code=201, dependencies=[Depends(require_token)])
def create_event(payload: RecurringEventCreate, session: Session = Depends(get_session)) -> RecurringEvent:
    ev = RecurringEvent(**payload.model_dump())
    session.add(ev)
    session.commit()
    session.refresh(ev)
    return ev


@router.get("/{year}/{month}", dependencies=[Depends(require_token)])
def month_forecast(year: int, month: int, session: Session = Depends(get_session)) -> dict:
    if not 1 <= month <= 12:
        raise HTTPException(status_code=400, detail="Month must be between 1 and 12")
    return build_month_forecast(session, year, month)


@router.get("/feed.ics")
def ics_feed(token: str, session: Session = Depends(get_session)) -> Response:
    if token != settings.api_auth_token:
        raise HTTPException(status_code=401, detail="Invalid calendar token")

    cal = Calendar()
    cal.add("prodid", f"-//{settings.app_name}//EN")
    cal.add("version", "2.0")

    now = datetime.now(timezone.utc)
    events = list(session.exec(select(RecurringEvent).where(RecurringEvent.is_active == True)).all())
    for ev in events:
        if ev.frequency == "once":
            continue
        days = [d.strip() for d in ev.anchor_days.split(",") if d.strip().isdigit()]
        for d in days:
            ical_event = Event()
            ical_event.add("summary", f"{ev.title} (${abs(ev.amount):,.2f})")
            ical_event.add("dtstamp", now)
            start_dt = datetime(2027, 1, int(d), 9, 0, tzinfo=timezone.utc)
            ical_event.add("dtstart", start_dt)
            ical_event.add("rrule", {"freq": "monthly", "bymonthday": int(d)})
            cal.add_component(ical_event)

    return Response(content=cal.to_ical(), media_type="text/calendar; charset=utf-8")
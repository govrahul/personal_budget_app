from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, col, select
from app.database import get_session
from app.models import Envelope
from app.security import require_token
from app.services.paycheck_engine import apply_paycheck_allocation

router = APIRouter(prefix="/api/envelopes", tags=["envelopes"], dependencies=[Depends(require_token)])


class EnvelopeCreate(BaseModel):
    name: str
    group_name: str
    color_hex: str = "#1a73e8"
    monthly_target: float = 0.0
    current_balance: float = 0.0
    rollover_enabled: bool = True
    is_savings_bucket: bool = False
    sort_order: int = 0


class EnvelopeUpdate(BaseModel):
    monthly_target: Optional[float] = None
    current_balance: Optional[float] = None
    rollover_enabled: Optional[bool] = None
    color_hex: Optional[str] = None


class PaycheckRequest(BaseModel):
    checking_account_id: int = 1
    amount: float = 3630.00
    tx_date: Optional[date] = None
    scale_to_targets: bool = True


@router.get("")
def list_envelopes(session: Session = Depends(get_session)) -> list[Envelope]:
    return list(session.exec(select(Envelope).order_by(col(Envelope.sort_order), col(Envelope.id))).all())


@router.post("", status_code=201)
def create_envelope(payload: EnvelopeCreate, session: Session = Depends(get_session)) -> Envelope:
    env = Envelope(**payload.model_dump())
    session.add(env)
    session.commit()
    session.refresh(env)
    return env


@router.patch("/{envelope_id}")
def update_envelope(
    envelope_id: int, payload: EnvelopeUpdate, session: Session = Depends(get_session)
) -> Envelope:
    env = session.get(Envelope, envelope_id)
    if not env:
        raise HTTPException(status_code=404, detail="Envelope not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(env, field, value)
    session.add(env)
    session.commit()
    session.refresh(env)
    return env


@router.post("/paycheck-split")
def paycheck_split(payload: PaycheckRequest, session: Session = Depends(get_session)) -> dict:
    try:
        return apply_paycheck_allocation(
            session=session,
            checking_account_id=payload.checking_account_id,
            amount=payload.amount,
            tx_date=payload.tx_date,
            scale_to_targets=payload.scale_to_targets,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
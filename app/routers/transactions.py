from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, col, select
from app.database import get_session
from app.models import Account, Envelope, MerchantRule, Transaction, TransactionSplit
from app.security import require_token

router = APIRouter(prefix="/api/transactions", tags=["transactions"], dependencies=[Depends(require_token)])


class TransactionCreate(BaseModel):
    account_id: int = 1
    merchant: str
    amount: float  # Negative for outflow, positive for inflow
    tx_date: date
    notes: Optional[str] = None
    envelope_id: Optional[int] = None
    is_transfer: bool = False


class SplitLine(BaseModel):
    envelope_id: int
    amount: float
    note: Optional[str] = None


class SplitRequest(BaseModel):
    splits: list[SplitLine]


class RuleCreate(BaseModel):
    pattern: str
    envelope_id: int
    priority: int = 100


def _match_rule(session: Session, merchant: str) -> Optional[int]:
    upper = merchant.upper()
    rules = list(
        session.exec(select(MerchantRule).order_by(col(MerchantRule.priority), col(MerchantRule.id))).all()
    )
    for rule in rules:
        if rule.pattern.upper() in upper:
            return rule.envelope_id
    return None


@router.get("")
def list_transactions(limit: int = 100, session: Session = Depends(get_session)) -> list[Transaction]:
    stmt = (
        select(Transaction)
        .order_by(col(Transaction.tx_date).desc(), col(Transaction.id).desc())
        .limit(limit)
    )
    return list(session.exec(stmt).all())


@router.post("", status_code=201)
def create_transaction(payload: TransactionCreate, session: Session = Depends(get_session)) -> Transaction:
    account = session.get(Account, payload.account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    envelope_id = payload.envelope_id if payload.envelope_id is not None else _match_rule(session, payload.merchant)

    tx = Transaction(
        account_id=payload.account_id,
        merchant=payload.merchant,
        amount=payload.amount,
        tx_date=payload.tx_date,
        notes=payload.notes,
        envelope_id=envelope_id,
        is_transfer=payload.is_transfer,
        is_manual=True,
    )
    session.add(tx)

    account.current_balance = round(account.current_balance + payload.amount, 2)
    if envelope_id is not None and not payload.is_transfer:
        env = session.get(Envelope, envelope_id)
        if env:
            env.current_balance = round(env.current_balance + payload.amount, 2)

    session.commit()
    session.refresh(tx)
    return tx


@router.post("/{transaction_id}/split")
def split_transaction(
    transaction_id: int, payload: SplitRequest, session: Session = Depends(get_session)
) -> dict:
    tx = session.get(Transaction, transaction_id)
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if not payload.splits:
        raise HTTPException(status_code=400, detail="At least one split line is required")

    split_sum = round(sum(s.amount for s in payload.splits), 2)
    if abs(split_sum - round(tx.amount, 2)) > 0.01:
        raise HTTPException(
            status_code=400,
            detail=f"Splits sum ({split_sum}) must match transaction amount ({tx.amount})",
        )

    existing_splits = list(
        session.exec(select(TransactionSplit).where(TransactionSplit.transaction_id == transaction_id)).all()
    )
    for old in existing_splits:
        old_env = session.get(Envelope, old.envelope_id)
        if old_env:
            old_env.current_balance = round(old_env.current_balance - old.amount, 2)
        session.delete(old)

    created: list[TransactionSplit] = []
    for line in payload.splits:
        env = session.get(Envelope, line.envelope_id)
        if not env:
            raise HTTPException(status_code=404, detail=f"Envelope {line.envelope_id} not found")
        env.current_balance = round(env.current_balance + line.amount, 2)
        row = TransactionSplit(
            transaction_id=transaction_id,
            envelope_id=line.envelope_id,
            amount=line.amount,
            note=line.note,
        )
        session.add(row)
        created.append(row)

    tx.envelope_id = None
    session.commit()
    return {"transaction_id": transaction_id, "splits_count": len(created)}


@router.get("/rules")
def list_rules(session: Session = Depends(get_session)) -> list[MerchantRule]:
    return list(
        session.exec(select(MerchantRule).order_by(col(MerchantRule.priority), col(MerchantRule.id))).all()
    )


@router.post("/rules", status_code=201)
def create_rule(payload: RuleCreate, session: Session = Depends(get_session)) -> MerchantRule:
    rule = MerchantRule(
        pattern=payload.pattern.strip().upper(),
        envelope_id=payload.envelope_id,
        priority=payload.priority,
    )
    session.add(rule)
    session.commit()
    session.refresh(rule)
    return rule
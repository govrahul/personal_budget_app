from datetime import date, datetime, timezone
from requests import session
from sqlmodel import Session, col, select
from app.models import Account, Envelope, Transaction


def apply_paycheck_allocation(
    session: Session,
    checking_account_id: int,
    amount: float = 3630.00,
    tx_date: date | None = None,
    scale_to_targets: bool = True,
) -> dict:
    account = session.get(Account, checking_account_id)
    if not account:
        raise ValueError("Checking account not found")

    pay_date = tx_date or date.today()
    envelopes = list(
        session.exec(select(Envelope).order_by(col(Envelope.sort_order), col(Envelope.id))).all()
    )

    allocations: list[dict] = []
    half_targets = [env.monthly_target / 2.0 for env in envelopes]
    total_half_target = sum(half_targets)

    factor = 1.0
    if scale_to_targets and total_half_target > 0 and amount < total_half_target:
        factor = amount / total_half_target

    allocated_total = 0.0
    for env, half_target in zip(envelopes, half_targets):
        deposit = round(half_target * factor, 2)
        env.current_balance = round(env.current_balance + deposit, 2)
        allocated_total = round(allocated_total + deposit, 2)
        allocations.append(
            {
                "envelope_id": env.id,
                "name": env.name,
                "added": deposit,
                "new_balance": env.current_balance,
            }
        )

    account.current_balance = round(account.current_balance + amount, 2)
    account.updated_at = datetime.now(timezone.utc)

    tx = Transaction(
        account_id=account.id,  # type: ignore[arg-type]
        merchant="Paycheck Allocation",
        amount=amount,
        tx_date=pay_date,
        notes="Semi-monthly paycheck refill",
        is_manual=True,
    )
    session.add(tx)
    session.commit()

    return {
        "paycheck_amount": amount,
        "allocated_total": allocated_total,
        "unallocated_remainder": round(amount - allocated_total, 2),
        "checking_balance": account.current_balance,
        "allocations": allocations,
    }
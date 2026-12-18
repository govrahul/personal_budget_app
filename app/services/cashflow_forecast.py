import calendar
from datetime import date, timedelta
from sqlmodel import Session, select
from app.models import Account, RecurringEvent, Transaction


def _expand_event_dates(event: RecurringEvent, year: int, month: int) -> list[date]:
    _, days_in_month = calendar.monthrange(year, month)
    month_start = date(year, month, 1)
    month_end = date(year, month, days_in_month)
    dates: list[date] = []

    if event.frequency == "once":
        try:
            d = date.fromisoformat(event.anchor_days.strip())
            if month_start <= d <= month_end:
                dates.append(d)
        except ValueError:
            pass
        return dates

    if event.frequency in ("monthly", "semi_monthly"):
        for raw_day in event.anchor_days.split(","):
            raw_day = raw_day.strip()
            if not raw_day.isdigit():
                continue
            day = min(int(raw_day), days_in_month)
            dates.append(date(year, month, day))
        return dates

    if event.frequency == "biweekly":
        try:
            anchor = date.fromisoformat(event.anchor_days.strip())
        except ValueError:
            return dates
        current = anchor
        while current < month_start:
            current += timedelta(days=14)
        while current <= month_end:
            dates.append(current)
            current += timedelta(days=14)

    return dates


def build_month_forecast(session: Session, year: int, month: int) -> dict:
    _, days_in_month = calendar.monthrange(year, month)

    checking_accounts = list(
        session.exec(
            select(Account).where(Account.account_type == "checking", Account.is_active == True)
        ).all()
    )
    starting_balance = round(sum(a.current_balance for a in checking_accounts), 2)

    events = list(
        session.exec(select(RecurringEvent).where(RecurringEvent.is_active == True)).all()
    )
    month_txs = list(
        session.exec(
            select(Transaction).where(
                Transaction.tx_date >= date(year, month, 1) - timedelta(days=3),
                Transaction.tx_date <= date(year, month, days_in_month) + timedelta(days=3),
            )
        ).all()
    )

    occurrences: list[dict] = []
    delta_by_day: dict[int, float] = {d: 0.0 for d in range(1, days_in_month + 1)}

    for ev in events:
        for occ_date in _expand_event_dates(ev, year, month):
            matched = False
            if ev.auto_match_plaid:
                for tx in month_txs:
                    within_window = abs((tx.tx_date - occ_date).days) <= 3
                    same_sign = (tx.amount >= 0) == (ev.amount >= 0)
                    close_amount = abs(abs(tx.amount) - abs(ev.amount)) <= max(5.0, abs(ev.amount) * 0.05)
                    if within_window and same_sign and close_amount:
                        matched = True
                        break

            status = "paid" if matched else ("past_due" if occ_date < date.today() and ev.amount < 0 else "upcoming")
            if status != "paid":
                delta_by_day[occ_date.day] = round(delta_by_day[occ_date.day] + ev.amount, 2)

            occurrences.append(
                {
                    "event_id": ev.id,
                    "title": ev.title,
                    "event_type": ev.event_type,
                    "amount": ev.amount,
                    "date": occ_date.isoformat(),
                    "envelope_id": ev.envelope_id,
                    "status": status,
                }
            )

    occurrences.sort(key=lambda item: (item["date"], item["event_type"]))

    running = starting_balance
    daily_balances: list[dict] = []
    for day in range(1, days_in_month + 1):
        running = round(running + delta_by_day[day], 2)
        daily_balances.append(
            {
                "date": date(year, month, day).isoformat(),
                "delta": delta_by_day[day],
                "projected_balance": running,
            }
        )

    return {
        "year": year,
        "month": month,
        "starting_balance": starting_balance,
        "lowest_projected_balance": min((d["projected_balance"] for d in daily_balances), default=starting_balance),
        "events": occurrences,
        "daily_balances": daily_balances,
    }
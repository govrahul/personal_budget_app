import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlmodel import Session, select
from app.config import settings
from app.database import engine, init_db
from app.models import Account, Envelope, MerchantRule, RecurringEvent


def seed() -> None:
    init_db()
    with Session(engine) as session:
        accounts = [
            Account(name="Primary Checking", account_type="checking", current_balance=3630.00),
            Account(name="High-Yield Savings (HYSA)", account_type="hysa", current_balance=3500.00),
            Account(name="2027 401(k) (Virtual Tracker)", account_type="virtual", current_balance=0.00),
        ]
        for acc in accounts:
            exists = session.exec(select(Account).where(Account.name == acc.name)).first()
            if not exists:
                session.add(acc)
        session.commit()

        envelope_defs = [
            ("Rent", "Rent & Utilities", "#1a73e8", 1600.0, 1600.0, True, False, 1),
            ("Electric, Water & Wi-Fi", "Rent & Utilities", "#4285f4", 220.0, 220.0, True, False, 2),
            ("Car Payment & Insurance", "Car & Gas", "#ea4335", 775.0, 775.0, True, False, 3),
            ("Gas & Maintenance", "Car & Gas", "#f28b82", 200.0, 200.0, True, False, 4),
            ("Groceries", "Groceries & Dining", "#34a853", 450.0, 450.0, False, False, 5),
            ("Dining Out & Coffee", "Groceries & Dining", "#81c995", 350.0, 350.0, False, False, 6),
            ("Shopping & Personal", "Shopping & Personal", "#fbbc04", 800.0, 800.0, True, False, 7),
            ("HYSA / Emergency Fund", "Savings", "#00acc1", 2865.0, 0.0, True, True, 8),
        ]
        env_id_map: dict[str, int] = {}
        for name, group, color, target, bal, rollover, is_savings, order in envelope_defs:
            existing = session.exec(select(Envelope).where(Envelope.name == name)).first()
            if not existing:
                env = Envelope(
                    name=name,
                    group_name=group,
                    color_hex=color,
                    monthly_target=target,
                    current_balance=bal,
                    rollover_enabled=rollover,
                    is_savings_bucket=is_savings,
                    sort_order=order,
                )
                session.add(env)
                session.commit()
                session.refresh(env)
                target_env = env
            else:
                target_env = existing

            if target_env.id is not None:
                env_id_map[name] = target_env.id

        rules = [
            ("TRADER JOE", "Groceries"),
            ("HARRIS TEETER", "Groceries"),
            ("WEGMANS", "Groceries"),
            ("FOOD LION", "Groceries"),
            ("CHIPOTLE", "Dining Out & Coffee"),
            ("STARBUCKS", "Dining Out & Coffee"),
            ("SHELL OIL", "Gas & Maintenance"),
            ("EXXON", "Gas & Maintenance"),
            ("DUKE ENERGY", "Electric, Water & Wi-Fi"),
            ("GOOGLE FIBER", "Electric, Water & Wi-Fi"),
        ]
        for pattern, env_name in rules:
            exists = session.exec(select(MerchantRule).where(MerchantRule.pattern == pattern)).first()
            env_id = env_id_map.get(env_name)
            if not exists and env_id is not None:
                session.add(MerchantRule(pattern=pattern, envelope_id=env_id))

        events = [
            ("Payday", "income", 3630.00, "semi_monthly", "1,15", None),
            ("Rent Due", "bill", -1600.00, "monthly", "1", "Rent"),
            ("Electric, Water & Wi-Fi", "bill", -220.00, "monthly", "5", "Electric, Water & Wi-Fi"),
            ("Car Payment & Insurance", "bill", -775.00, "monthly", "18", "Car Payment & Insurance"),
            ("HYSA Auto-Transfer", "savings_transfer", -1432.50, "semi_monthly", "2,16", "HYSA / Emergency Fund"),
        ]
        for title, ev_type, amt, freq, days, env_name in events:
            exists = session.exec(select(RecurringEvent).where(RecurringEvent.title == title)).first()
            if not exists:
                linked_env_id = env_id_map.get(env_name) if env_name else None
                session.add(
                    RecurringEvent(
                        title=title,
                        event_type=ev_type,
                        amount=amt,
                        frequency=freq,
                        anchor_days=days,
                        envelope_id=linked_env_id,
                    )
                )

        session.commit()
        print(f"[{settings.app_name}] Database initialized and seeded.")


if __name__ == "__main__":
    seed()
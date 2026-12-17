from datetime import date, datetime, timezone
from typing import Optional
from sqlmodel import Field, Relationship, SQLModel


class Account(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    account_type: str  # "checking", "hysa", "credit", "401k", "virtual"
    plaid_account_id: Optional[str] = Field(default=None, index=True, unique=True)
    plaid_item_id: Optional[str] = Field(default=None, index=True)
    plaid_access_token: Optional[str] = Field(default=None)
    plaid_cursor: Optional[str] = Field(default=None)
    current_balance: float = 0.0
    is_active: bool = True
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    transactions: list["Transaction"] = Relationship(back_populates="account")


class Envelope(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    group_name: str  # "Rent & Utilities", "Car & Gas", "Groceries & Dining", "Shopping & Personal", "Savings"
    color_hex: str = "#1a73e8"
    monthly_target: float = 0.0
    current_balance: float = 0.0
    rollover_enabled: bool = True
    is_savings_bucket: bool = False
    sort_order: int = 0

    merchant_rules: list["MerchantRule"] = Relationship(back_populates="envelope")
    recurring_events: list["RecurringEvent"] = Relationship(back_populates="envelope")
    splits: list["TransactionSplit"] = Relationship(back_populates="envelope")


class Transaction(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    account_id: int = Field(foreign_key="account.id", index=True)
    plaid_tx_id: Optional[str] = Field(default=None, index=True, unique=True)
    merchant: str
    amount: float  # Negative = outflow/expense, Positive = inflow/paycheck
    tx_date: date = Field(index=True)
    notes: Optional[str] = None
    is_pending: bool = False
    is_transfer: bool = False
    is_manual: bool = False
    envelope_id: Optional[int] = Field(default=None, foreign_key="envelope.id")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    account: Optional[Account] = Relationship(back_populates="transactions")
    splits: list["TransactionSplit"] = Relationship(back_populates="transaction")


class TransactionSplit(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    transaction_id: int = Field(foreign_key="transaction.id", index=True)
    envelope_id: int = Field(foreign_key="envelope.id", index=True)
    amount: float
    note: Optional[str] = None

    transaction: Optional[Transaction] = Relationship(back_populates="splits")
    envelope: Optional[Envelope] = Relationship(back_populates="splits")


class MerchantRule(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    pattern: str = Field(index=True, unique=True)
    envelope_id: int = Field(foreign_key="envelope.id")
    priority: int = 100

    envelope: Optional[Envelope] = Relationship(back_populates="merchant_rules")


class RecurringEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    event_type: str  # "income", "bill", "savings_transfer", "reminder"
    amount: float
    frequency: str  # "semi_monthly", "monthly", "biweekly", "once"
    anchor_days: str  # e.g. "1,15" or "1" or "2027-05-30"
    envelope_id: Optional[int] = Field(default=None, foreign_key="envelope.id")
    auto_match_plaid: bool = True
    is_active: bool = True

    envelope: Optional[Envelope] = Relationship(back_populates="recurring_events")
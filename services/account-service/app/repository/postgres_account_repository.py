"""Repository PostgreSQL minimal pour les comptes (mêmes méthodes que InMemory)."""

from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

from app.entity.account import Account


class PostgresAccountRepository:
    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._initialized = False

    def _connect(self) -> psycopg.Connection[dict]:
        return psycopg.connect(self._dsn, row_factory=dict_row)

    def _ensure_schema(self, conn: psycopg.Connection[dict]) -> None:
        if self._initialized:
            return
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                id UUID PRIMARY KEY,
                owner TEXT NOT NULL,
                balance NUMERIC(14, 2) NOT NULL,
                currency TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL
            )
            """
        )
        self._initialized = True

    def save(self, account: Account) -> Account:
        with self._connect() as conn:
            self._ensure_schema(conn)
            conn.execute(
                """
                INSERT INTO accounts (id, owner, balance, currency, created_at)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    owner = EXCLUDED.owner,
                    balance = EXCLUDED.balance,
                    currency = EXCLUDED.currency
                """,
                (account.id, account.owner, account.balance, account.currency, account.created_at),
            )
        return account

    def get(self, account_id: UUID) -> Account | None:
        with self._connect() as conn:
            self._ensure_schema(conn)
            row = conn.execute(
                "SELECT id, owner, balance, currency, created_at FROM accounts WHERE id = %s",
                (account_id,),
            ).fetchone()
        if row is None:
            return None
        return Account(
            id=row["id"],
            owner=row["owner"],
            balance=Decimal(row["balance"]),
            currency=row["currency"],
            created_at=row["created_at"],
        )

    def list(self) -> list[Account]:
        with self._connect() as conn:
            self._ensure_schema(conn)
            rows = conn.execute(
                "SELECT id, owner, balance, currency, created_at FROM accounts ORDER BY created_at"
            ).fetchall()
        return [
            Account(
                id=row["id"],
                owner=row["owner"],
                balance=Decimal(row["balance"]),
                currency=row["currency"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

"""Repository PostgreSQL des virements (mêmes méthodes que InMemoryTransferRepository)."""

from datetime import datetime
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

from app.entity.account import Account
from app.entity.transfer import Transfer, TransferStatus
from app.exceptions import InsufficientFundsError

COLUMNS = "id, from_account_id, to_account_id, amount, status, fraud_score, created_at"


class PostgresTransferRepository:
    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._initialized = False

    def _connect(self) -> psycopg.Connection[dict]:
        # « with connexion » = une transaction : COMMIT à la sortie, ROLLBACK si une exception sort.
        return psycopg.connect(self._dsn, row_factory=dict_row)

    def _ensure_schema(self, conn: psycopg.Connection[dict]) -> None:
        if self._initialized:
            return
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transfers (
                id UUID PRIMARY KEY,
                from_account_id UUID NOT NULL,
                to_account_id UUID NOT NULL,
                amount NUMERIC(14, 2) NOT NULL,
                status TEXT NOT NULL,
                fraud_score INTEGER,
                created_at TIMESTAMPTZ NOT NULL
            )
            """
        )
        # Validé tout de suite : la création de la table ne dépend pas du virement en cours.
        conn.commit()
        self._initialized = True

    def save(self, transfer: Transfer) -> Transfer:
        """Enregistre un virement sans bouger l'argent (PENDING_REVIEW ou REJECTED)."""
        with self._connect() as conn:
            self._ensure_schema(conn)
            self._insert(conn, transfer)
        return transfer

    def execute(self, transfer: Transfer, source: Account, target: Account) -> Transfer:
        """Débit + crédit + enregistrement dans UNE transaction : tout ou rien."""
        with self._connect() as conn:
            self._ensure_schema(conn)
            # FOR UPDATE verrouille les deux lignes : deux virements simultanés passent l'un
            # après l'autre. ORDER BY id : toujours le même ordre, donc pas d'interblocage.
            rows = conn.execute(
                "SELECT id, balance FROM accounts WHERE id IN (%s, %s) ORDER BY id FOR UPDATE",
                (source.id, target.id),
            ).fetchall()
            balances = {row["id"]: row["balance"] for row in rows}

            # Le solde a pu changer pendant l'appel à fraud-service : on le revérifie ici.
            if balances[source.id] < transfer.amount:
                raise InsufficientFundsError(balances[source.id], transfer.amount)

            conn.execute(
                "UPDATE accounts SET balance = balance - %s WHERE id = %s",
                (transfer.amount, source.id),
            )
            conn.execute(
                "UPDATE accounts SET balance = balance + %s WHERE id = %s",
                (transfer.amount, target.id),
            )
            self._insert(conn, transfer)
        return transfer

    def list_for_account(self, account_id: UUID) -> list[Transfer]:
        with self._connect() as conn:
            self._ensure_schema(conn)
            rows = conn.execute(
                f"SELECT {COLUMNS} FROM transfers "
                "WHERE from_account_id = %s OR to_account_id = %s ORDER BY created_at DESC",
                (account_id, account_id),
            ).fetchall()
        return [Transfer(**{**row, "status": TransferStatus(row["status"])}) for row in rows]

    def count_sent_since(self, account_id: UUID, since: datetime) -> int:
        with self._connect() as conn:
            self._ensure_schema(conn)
            row = conn.execute(
                "SELECT count(*) AS n FROM transfers "
                "WHERE from_account_id = %s AND created_at >= %s",
                (account_id, since),
            ).fetchone()
        return row["n"]

    def has_accepted_transfer(self, from_id: UUID, to_id: UUID) -> bool:
        with self._connect() as conn:
            self._ensure_schema(conn)
            row = conn.execute(
                "SELECT EXISTS (SELECT 1 FROM transfers WHERE from_account_id = %s "
                "AND to_account_id = %s AND status = %s) AS found",
                (from_id, to_id, TransferStatus.ACCEPTED.value),
            ).fetchone()
        return row["found"]

    @staticmethod
    def _insert(conn: psycopg.Connection[dict], t: Transfer) -> None:
        conn.execute(
            f"INSERT INTO transfers ({COLUMNS}) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (
                t.id,
                t.from_account_id,
                t.to_account_id,
                t.amount,
                t.status.value,
                t.fraud_score,
                t.created_at,
            ),
        )

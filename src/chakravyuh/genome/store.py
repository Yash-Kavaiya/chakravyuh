"""``GenomeStore`` — the DuckDB-backed Attack Genome registry.

One row per attack vector: denormalised scalar columns for filtering plus the
full :class:`AttackVector` as JSON in ``doc`` (the source of truth on read). A
monotonic ``version`` counter bumps on every mutation; ``snapshot`` freezes the
whole registry to JSON so a run can be replayed and audited.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import duckdb

from chakravyuh.schema.enums import GenomeStatus, GenomeTarget, Rail, can_transition
from chakravyuh.schema.genome import AttackVector, RecallPoint

__all__ = ["GenomeStore"]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS vectors (
    vector_id      VARCHAR PRIMARY KEY,
    rail           VARCHAR,
    channel        VARCHAR,
    status         VARCHAR,
    target         VARCHAR,
    rank           DOUBLE,
    current_recall DOUBLE,
    updated_round  INTEGER,
    doc            VARCHAR
);
CREATE TABLE IF NOT EXISTS recall_history (
    vector_id     VARCHAR,
    round_id      INTEGER,
    recall_at_fpr DOUBLE,
    fpr           DOUBLE
);
CREATE TABLE IF NOT EXISTS meta (key VARCHAR PRIMARY KEY, value VARCHAR);
"""


class GenomeStore:
    """CRUD + versioning + snapshots over a single DuckDB file."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = duckdb.connect(str(self.path))
        self._conn.execute(_SCHEMA)
        if self._get_meta("version") is None:
            self._set_meta("version", "1")

    def close(self) -> None:
        self._conn.close()

    # -- meta / versioning -----------------------------------------------------

    def _scalar(self, sql: str, params: list[Any] | None = None) -> Any:
        row = self._conn.execute(sql, params or []).fetchone()
        return None if row is None else row[0]

    def _get_meta(self, key: str) -> str | None:
        value = self._scalar("SELECT value FROM meta WHERE key = ?", [key])
        return None if value is None else str(value)

    def _set_meta(self, key: str, value: str) -> None:
        self._conn.execute(
            "INSERT INTO meta VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
            [key, value],
        )

    @property
    def version(self) -> int:
        return int(self._get_meta("version") or "1")

    def _bump(self) -> None:
        self._set_meta("version", str(self.version + 1))

    # -- writes --------------------------------------------------------------

    def add_vector(self, vector: AttackVector) -> None:
        if self._conn.execute(
            "SELECT 1 FROM vectors WHERE vector_id = ?", [vector.vector_id]
        ).fetchone():
            raise ValueError(f"vector {vector.vector_id!r} is already in the genome")
        self._conn.execute(
            "INSERT INTO vectors VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                vector.vector_id,
                vector.rail.value,
                vector.channel.value,
                vector.status.value,
                vector.target.value,
                vector.rank,
                vector.current_recall,
                vector.updated_round,
                vector.model_dump_json(),
            ],
        )
        self._bump()

    def clear(self) -> None:
        """Drop every vector and its recall history (keeps the version counter)."""

        self._conn.execute("DELETE FROM recall_history")
        self._conn.execute("DELETE FROM vectors")
        self._bump()

    def update_status(self, vector_id: str, status: GenomeStatus, round_id: int) -> None:
        current = self.get(vector_id)
        if not can_transition(current.status, status):
            raise ValueError(
                f"illegal genome status transition {current.status.value} -> {status.value}"
            )
        updated = current.model_copy(update={"status": status, "updated_round": round_id})
        self._write_doc(updated)
        self._bump()

    def set_rank(self, vector_id: str, rank: float) -> None:
        current = self.get(vector_id)
        self._write_doc(current.model_copy(update={"rank": rank}))
        self._bump()

    def record_recall(
        self, vector_id: str, round_id: int, recall_at_fpr: float, fpr: float
    ) -> None:
        self.get(vector_id)  # existence check
        self._conn.execute(
            "INSERT INTO recall_history VALUES (?, ?, ?, ?)",
            [vector_id, round_id, recall_at_fpr, fpr],
        )
        latest = self._scalar(
            "SELECT recall_at_fpr FROM recall_history WHERE vector_id = ? "
            "ORDER BY round_id DESC LIMIT 1",
            [vector_id],
        )
        current = self.get(vector_id)
        self._write_doc(current.model_copy(update={"current_recall": float(latest)}))
        self._bump()

    def _write_doc(self, vector: AttackVector) -> None:
        self._conn.execute(
            "UPDATE vectors SET status = ?, target = ?, rail = ?, channel = ?, rank = ?, "
            "current_recall = ?, updated_round = ?, doc = ? WHERE vector_id = ?",
            [
                vector.status.value,
                vector.target.value,
                vector.rail.value,
                vector.channel.value,
                vector.rank,
                vector.current_recall,
                vector.updated_round,
                vector.model_dump_json(),
                vector.vector_id,
            ],
        )

    # -- reads --------------------------------------------------------------

    def get(self, vector_id: str) -> AttackVector:
        row = self._conn.execute(
            "SELECT doc FROM vectors WHERE vector_id = ?", [vector_id]
        ).fetchone()
        if row is None:
            raise KeyError(vector_id)
        return AttackVector.model_validate_json(str(row[0]))

    def count(self) -> int:
        return int(self._scalar("SELECT count(*) FROM vectors"))

    def list_vectors(
        self,
        *,
        rail: Rail | None = None,
        status: GenomeStatus | None = None,
        target: GenomeTarget | None = None,
        order_by: str = "vector_id",
    ) -> list[AttackVector]:
        clauses: list[str] = []
        params: list[Any] = []
        if rail is not None:
            clauses.append("rail = ?")
            params.append(rail.value)
        if status is not None:
            clauses.append("status = ?")
            params.append(status.value)
        if target is not None:
            clauses.append("target = ?")
            params.append(target.value)

        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        ordering = {
            "vector_id": "vector_id ASC",
            "rank": "rank DESC, vector_id ASC",
            "current_recall": "current_recall ASC NULLS FIRST, vector_id ASC",
        }.get(order_by, "vector_id ASC")

        rows = self._conn.execute(
            f"SELECT doc FROM vectors{where} ORDER BY {ordering}", params
        ).fetchall()
        return [AttackVector.model_validate_json(str(r[0])) for r in rows]

    def recall_history(self, vector_id: str) -> list[RecallPoint]:
        rows = self._conn.execute(
            "SELECT round_id, recall_at_fpr, fpr FROM recall_history WHERE vector_id = ? "
            "ORDER BY round_id ASC",
            [vector_id],
        ).fetchall()
        return [
            RecallPoint(round_id=int(r[0]), recall_at_fpr=float(r[1]), fpr=float(r[2]))
            for r in rows
        ]

    # -- snapshots ----------------------------------------------------------

    def snapshot(
        self,
        round_id: int,
        *,
        out_dir: Path | None = None,
        created_at: dt.datetime | None = None,
    ) -> Path:
        payload = {
            "round_id": round_id,
            "version": self.version,
            "created_at": (created_at or dt.datetime.now(dt.UTC)).isoformat(),
            "vectors": [v.model_dump(mode="json") for v in self.list_vectors(order_by="vector_id")],
        }
        folder = Path(out_dir) if out_dir is not None else self.path.parent / "snapshots"
        out = folder / f"round_{round_id:03d}_v{self.version:04d}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2))
        return out

    @staticmethod
    def load_snapshot(path: Path) -> list[AttackVector]:
        payload = json.loads(Path(path).read_text())
        return [AttackVector.model_validate(v) for v in payload["vectors"]]

    @staticmethod
    def read_snapshot_meta(path: Path) -> dict[str, Any]:
        payload = json.loads(Path(path).read_text())
        return {k: payload[k] for k in ("round_id", "version", "created_at")}

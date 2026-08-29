"""The canonical transaction record — the schema every producer and consumer honours.

Two forms of the same contract:

* :class:`TxnRecord` — a row-level pydantic model for the service / scoring path.
* :func:`validate_records` — a pandera schema for DataFrames, used by every
  producer (``data.unify``, ``generate.assemble``, ``redteam.curriculum``) before
  it writes canonical data.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import pandera.pandas as pa
from pandera.errors import SchemaError, SchemaErrors
from pydantic import BaseModel, ConfigDict, Field

from chakravyuh.schema.enums import (
    AttackClass,
    AuthType,
    Channel,
    Label,
    Rail,
    StrEnum,
)

__all__ = [
    "CANONICAL_COLUMNS",
    "SCHEMA_VERSION",
    "SchemaError",
    "SchemaErrors",
    "TxnRecord",
    "validate_records",
]

SCHEMA_VERSION = "1.0.0"

#: The 28 fields a real fraud detector sees, in the order documented in PRD B.1.
CANONICAL_COLUMNS: list[str] = [
    "txn_id",
    "timestamp",
    "rail",
    "channel",
    "amount",
    "payer_vpa_hash",
    "payee_vpa_hash",
    "payer_bank",
    "payee_bank",
    "mcc",
    "payer_device_id",
    "device_os",
    "ip_hash",
    "geo_lat",
    "geo_long",
    "is_new_payee",
    "payee_account_age_days",
    "txn_velocity_1h",
    "txn_velocity_24h",
    "payer_dormancy_days",
    "mandate_id",
    "auth_type",
    "threeds_flag",
    "session_behavior_score",
    "beneficiary_fanin_24h",
    "hop_index",
    "label",
    "attack_class",
]


class TxnRecord(BaseModel):
    """One transaction as the scorer receives it.

    ``label`` / ``attack_class`` are optional because the authorization path never
    sees ground truth.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, use_enum_values=False)

    txn_id: str
    timestamp: datetime
    rail: Rail
    channel: Channel
    amount: float = Field(gt=0)
    payer_vpa_hash: str | None = None
    payee_vpa_hash: str | None = None
    payer_bank: str | None = None
    payee_bank: str | None = None
    mcc: str | None = None
    payer_device_id: str | None = None
    device_os: str | None = None
    ip_hash: str | None = None
    geo_lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    geo_long: float | None = Field(default=None, ge=-180.0, le=180.0)
    is_new_payee: bool | None = None
    payee_account_age_days: int | None = Field(default=None, ge=0)
    txn_velocity_1h: int | None = Field(default=None, ge=0)
    txn_velocity_24h: int | None = Field(default=None, ge=0)
    payer_dormancy_days: int | None = Field(default=None, ge=0)
    mandate_id: str | None = None
    auth_type: AuthType | None = None
    threeds_flag: bool | None = None
    session_behavior_score: float | None = Field(default=None, ge=0.0, le=1.0)
    beneficiary_fanin_24h: int | None = Field(default=None, ge=0)
    hop_index: int | None = Field(default=None, ge=0)
    label: Label | None = None
    attack_class: AttackClass | None = None


def _enum_values(enum_cls: type[StrEnum]) -> list[str]:
    return [member.value for member in enum_cls]


def _not_in_future(series: pd.Series[pd.Timestamp]) -> pd.Series[bool]:
    return series <= pd.Timestamp.now()


def _build_schema(*, allow_unlabeled: bool) -> pa.DataFrameSchema:
    # Always-present, always-populated raw core.
    columns: dict[str, pa.Column] = {
        "txn_id": pa.Column(str, nullable=False, coerce=True),
        "timestamp": pa.Column(
            "datetime64[ns]",
            pa.Check(_not_in_future, error="timestamp is in the future"),
            coerce=True,
        ),
        "rail": pa.Column(str, pa.Check.isin(_enum_values(Rail)), coerce=True),
        "channel": pa.Column(str, pa.Check.isin(_enum_values(Channel)), coerce=True),
        "amount": pa.Column(float, pa.Check.gt(0), coerce=True),
        # Rail-/dataset-dependent raw fields — the column is required, the value may be NA.
        "payer_vpa_hash": pa.Column(str, nullable=True, coerce=True),
        "payee_vpa_hash": pa.Column(str, nullable=True, coerce=True),
        "payer_bank": pa.Column(str, nullable=True, coerce=True),
        "payee_bank": pa.Column(str, nullable=True, coerce=True),
        "mcc": pa.Column(str, nullable=True, coerce=True),
        "payer_device_id": pa.Column(str, nullable=True, coerce=True),
        "device_os": pa.Column(str, nullable=True, coerce=True),
        "ip_hash": pa.Column(str, nullable=True, coerce=True),
        "geo_lat": pa.Column(float, pa.Check.in_range(-90.0, 90.0), nullable=True, coerce=True),
        "geo_long": pa.Column(float, pa.Check.in_range(-180.0, 180.0), nullable=True, coerce=True),
        "mandate_id": pa.Column(str, nullable=True, coerce=True),
        "auth_type": pa.Column(
            str, pa.Check.isin(_enum_values(AuthType)), nullable=True, coerce=True
        ),
        "threeds_flag": pa.Column("boolean", nullable=True, coerce=True),
        # Derived features — NA in unified.parquet, populated by the features pipeline (Phase 2).
        "is_new_payee": pa.Column("boolean", nullable=True, coerce=True),
        "payee_account_age_days": pa.Column("Int64", pa.Check.ge(0), nullable=True, coerce=True),
        "txn_velocity_1h": pa.Column("Int64", pa.Check.ge(0), nullable=True, coerce=True),
        "txn_velocity_24h": pa.Column("Int64", pa.Check.ge(0), nullable=True, coerce=True),
        "payer_dormancy_days": pa.Column("Int64", pa.Check.ge(0), nullable=True, coerce=True),
        "session_behavior_score": pa.Column(
            float, pa.Check.in_range(0.0, 1.0), nullable=True, coerce=True
        ),
        "beneficiary_fanin_24h": pa.Column("Int64", pa.Check.ge(0), nullable=True, coerce=True),
        "hop_index": pa.Column("Int64", pa.Check.ge(0), nullable=True, coerce=True),
    }
    if not allow_unlabeled:
        columns["label"] = pa.Column(str, pa.Check.isin(_enum_values(Label)), coerce=True)
        columns["attack_class"] = pa.Column(
            str, pa.Check.isin(_enum_values(AttackClass)), coerce=True
        )
    return pa.DataFrameSchema(columns, strict=False, ordered=False, coerce=True)


_SCHEMA_LABELLED = _build_schema(allow_unlabeled=False)
_SCHEMA_UNLABELLED = _build_schema(allow_unlabeled=True)


def _canonical_first(df: pd.DataFrame) -> pd.DataFrame:
    head = [c for c in CANONICAL_COLUMNS if c in df.columns]
    tail = [c for c in df.columns if c not in CANONICAL_COLUMNS]
    return df.loc[:, head + tail]


def validate_records(df: pd.DataFrame, *, allow_unlabeled: bool = False) -> pd.DataFrame:
    """Validate and coerce ``df`` against the canonical schema.

    Returns the coerced frame with canonical columns first. Raises
    :class:`pandera.errors.SchemaError` on the first violation.

    Parameters
    ----------
    allow_unlabeled:
        When ``True``, ``label`` and ``attack_class`` may be absent — used for
        scoring live transactions that carry no ground truth.
    """

    schema = _SCHEMA_UNLABELLED if allow_unlabeled else _SCHEMA_LABELLED
    validated: pd.DataFrame = schema.validate(df, lazy=False)
    return _canonical_first(validated)

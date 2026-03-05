from pathlib import Path
from typing import Any, Dict

import pandas as pd

from data_pipeline.common.connection import get_db_cursor
from data_pipeline.ingest.embedding import embed_texts


TABLES_REQUIRED = [
    "services",
    "providers",
    "locations",
    "users",
    "availability",
    "bookings",
    "policies",
]


def _none_if_nan(value: Any) -> Any:
    if pd.isna(value):
        return None
    return value


def _to_bool(value: Any) -> bool:
    v = _none_if_nan(value)
    if v is None:
        return False
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in {"1", "true", "t", "yes", "y"}


def _to_int(value: Any) -> int | None:
    v = _none_if_nan(value)
    if v is None:
        return None
    return int(v)


def load_reservation_excel(excel_path: str) -> Dict[str, int]:
    """
    예약 더미 엑셀(여러 시트)을 DB 테이블에 전체 재적재합니다.
    """
    path = Path(excel_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"엑셀 파일을 찾을 수 없습니다: {path}")

    xls = pd.ExcelFile(path)

    missing = [t for t in TABLES_REQUIRED if t not in xls.sheet_names]
    if missing:
        raise ValueError(f"필수 시트가 없습니다: {missing}")

    services_df = pd.read_excel(xls, sheet_name="services")
    providers_df = pd.read_excel(xls, sheet_name="providers")
    locations_df = pd.read_excel(xls, sheet_name="locations")
    users_df = pd.read_excel(xls, sheet_name="users")
    availability_df = pd.read_excel(xls, sheet_name="availability")
    bookings_df = pd.read_excel(xls, sheet_name="bookings")
    policies_df = pd.read_excel(xls, sheet_name="policies")

    with get_db_cursor() as cur:
        cur.execute(
            """
            TRUNCATE TABLE
              knowledge_chunks,
              bookings,
              availability,
              policies,
              users,
              providers,
              services,
              locations
            RESTART IDENTITY CASCADE
            """
        )

        cur.executemany(
            """
            INSERT INTO locations (
              location_id, location_name, address, phone, open_hours
            ) VALUES (%s, %s, %s, %s, %s)
            """,
            [
                (
                    str(row["location_id"]),
                    _none_if_nan(row.get("location_name")),
                    _none_if_nan(row.get("address")),
                    _none_if_nan(row.get("phone")),
                    _none_if_nan(row.get("open_hours")),
                )
                for _, row in locations_df.iterrows()
            ],
        )

        cur.executemany(
            """
            INSERT INTO services (
              service_id, service_name, category, duration_min, price_krw, prep, eligibility
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            [
                (
                    str(row["service_id"]),
                    _none_if_nan(row.get("service_name")),
                    _none_if_nan(row.get("category")),
                    _to_int(row.get("duration_min")),
                    _to_int(row.get("price_krw")),
                    _none_if_nan(row.get("prep")),
                    _none_if_nan(row.get("eligibility")),
                )
                for _, row in services_df.iterrows()
            ],
        )

        cur.executemany(
            """
            INSERT INTO providers (
              provider_id, provider_name, specialty, location_id, location_name, timezone
            ) VALUES (%s, %s, %s, %s, %s, %s)
            """,
            [
                (
                    str(row["provider_id"]),
                    _none_if_nan(row.get("provider_name")),
                    _none_if_nan(row.get("specialty")),
                    _none_if_nan(row.get("location_id")),
                    _none_if_nan(row.get("location_name")),
                    _none_if_nan(row.get("timezone")),
                )
                for _, row in providers_df.iterrows()
            ],
        )

        cur.executemany(
            """
            INSERT INTO users (
              user_id, name, phone, email, consent_marketing, consent_privacy
            ) VALUES (%s, %s, %s, %s, %s, %s)
            """,
            [
                (
                    str(row["user_id"]),
                    _none_if_nan(row.get("name")),
                    _none_if_nan(row.get("phone")),
                    _none_if_nan(row.get("email")),
                    _to_bool(row.get("consent_marketing")),
                    _to_bool(row.get("consent_privacy")),
                )
                for _, row in users_df.iterrows()
            ],
        )

        cur.executemany(
            """
            INSERT INTO availability (
              slot_id, provider_id, location_id, date, start_at, end_at, status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            [
                (
                    str(row["slot_id"]),
                    _none_if_nan(row.get("provider_id")),
                    _none_if_nan(row.get("location_id")),
                    _none_if_nan(row.get("date")),
                    _none_if_nan(row.get("start_at")),
                    _none_if_nan(row.get("end_at")),
                    _none_if_nan(row.get("status")),
                )
                for _, row in availability_df.iterrows()
            ],
        )

        cur.executemany(
            """
            INSERT INTO bookings (
              booking_id, user_id, service_id, provider_id, location_id,
              start_at, end_at, status, channel, created_at, updated_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            [
                (
                    str(row["booking_id"]),
                    _none_if_nan(row.get("user_id")),
                    _none_if_nan(row.get("service_id")),
                    _none_if_nan(row.get("provider_id")),
                    _none_if_nan(row.get("location_id")),
                    _none_if_nan(row.get("start_at")),
                    _none_if_nan(row.get("end_at")),
                    _none_if_nan(row.get("status")),
                    _none_if_nan(row.get("channel")),
                    _none_if_nan(row.get("created_at")),
                    _none_if_nan(row.get("updated_at")),
                )
                for _, row in bookings_df.iterrows()
            ],
        )

        cur.executemany(
            """
            INSERT INTO policies (policy_id, title, content)
            VALUES (%s, %s, %s)
            """,
            [
                (
                    str(row["policy_id"]),
                    _none_if_nan(row.get("title")),
                    _none_if_nan(row.get("content")),
                )
                for _, row in policies_df.iterrows()
            ],
        )

        # services/policies 벡터 검색용 청크 생성 및 임베딩 적재
        chunk_rows = []
        for _, row in services_df.iterrows():
            sid = str(row["service_id"])
            title = str(_none_if_nan(row.get("service_name")) or sid)
            content = (
                f"service_id={sid}\n"
                f"service_name={_none_if_nan(row.get('service_name'))}\n"
                f"category={_none_if_nan(row.get('category'))}\n"
                f"duration_min={_to_int(row.get('duration_min'))}\n"
                f"price_krw={_to_int(row.get('price_krw'))}\n"
                f"prep={_none_if_nan(row.get('prep'))}\n"
                f"eligibility={_none_if_nan(row.get('eligibility'))}"
            )
            chunk_rows.append(("services", sid, title, content))

        for _, row in policies_df.iterrows():
            pid = str(row["policy_id"])
            title = str(_none_if_nan(row.get("title")) or pid)
            content = str(_none_if_nan(row.get("content")) or "")
            chunk_rows.append(("policies", pid, title, content))

        if chunk_rows:
            texts = [r[3] for r in chunk_rows]
            vectors = embed_texts(texts)
            cur.executemany(
                """
                INSERT INTO knowledge_chunks (
                  source_type, source_id, title, content, embedding
                ) VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (source_type, source_id, title, content, vector)
                    for (source_type, source_id, title, content), vector in zip(chunk_rows, vectors)
                ],
            )

    return {
        "services": len(services_df),
        "providers": len(providers_df),
        "locations": len(locations_df),
        "users": len(users_df),
        "availability": len(availability_df),
        "bookings": len(bookings_df),
        "policies": len(policies_df),
        "knowledge_chunks": len(services_df) + len(policies_df),
    }

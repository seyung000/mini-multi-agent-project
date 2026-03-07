import re
import uuid

from data_pipeline.common.connection import get_db_cursor

from .user_register import extract_profile_csv, upsert_user_profile


def _looks_like_slot_id(value: str) -> bool:
    return bool(re.fullmatch(r"SLOT\d{4,}", (value or "").upper()))


def has_required_booking_fields(query: str) -> bool:
    parts = [p.strip() for p in (query or "").split(",")]
    if len(parts) < 4:
        return False

    name, phone, email = extract_profile_csv(",".join(parts[:3]))
    slot_id = parts[3].upper()
    return bool(name and phone and email and _looks_like_slot_id(slot_id))


def register_booking_from_query(query: str) -> dict:
    parts = [p.strip() for p in (query or "").split(",")]
    if len(parts) < 4:
        return {
            "ok": False,
            "message": "예약을 진행하려면 아래 형식으로 입력해주세요. 예: 홍길동, 010-1234-5678, hong@example.com, SLOT0001",
        }

    name, phone, email = extract_profile_csv(",".join(parts[:3]))
    slot_id = parts[3].upper()
    if not (name and phone and email and _looks_like_slot_id(slot_id)):
        return {
            "ok": False,
            "message": "예약 정보를 다시 확인해주세요. 형식: 이름, 전화번호, 이메일, slot_id",
        }

    user_result = upsert_user_profile(name, phone, email)
    if not user_result.get("ok"):
        return user_result

    user_id = user_result["user_id"]

    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT slot_id, start_at, end_at
            FROM availability
            WHERE slot_id = %s
              AND status = 'open'
            LIMIT 1
            """,
            (slot_id,),
        )
        slot_row = cur.fetchone()
        if not slot_row:
            return {
                "ok": False,
                "message": "해당 slot_id를 찾을 수 없거나 이미 예약되었습니다.",
            }

        booking_id = f"BKG{uuid.uuid4().hex[:6].upper()}"
        cur.execute(
            """
            INSERT INTO bookings (
              booking_id, user_id, slot_id, start_at, end_at, created_at, updated_at
            ) VALUES (%s, %s, %s, %s, %s, NOW(), NOW())
            """,
            (booking_id, user_id, slot_id, slot_row[1], slot_row[2]),
        )
        cur.execute(
            """
            UPDATE availability
            SET status = 'booked'
            WHERE slot_id = %s
            """,
            (slot_id,),
        )

    return {
        "ok": True,
        "booking_id": booking_id,
        "user_id": user_id,
        "message": f"예약이 완료되었습니다. booking_id={booking_id}",
    }

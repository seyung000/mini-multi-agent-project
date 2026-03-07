import re
import uuid

from data_pipeline.common.connection import get_db_cursor


def _extract_email(text: str) -> str:
    m = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text or "")
    return m.group(0) if m else ""


def _extract_phone(text: str) -> str:
    m = re.search(r"01[0-9][-\s]?\d{3,4}[-\s]?\d{4}", text or "")
    if not m:
        return ""
    digits = re.sub(r"\D", "", m.group(0))
    if len(digits) == 11:
        return f"{digits[:3]}-{digits[3:7]}-{digits[7:]}"
    if len(digits) == 10:
        return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
    return m.group(0)


def extract_profile_csv(text: str) -> tuple[str, str, str]:
    query = (text or "").strip()
    if "," not in query:
        return "", "", ""

    parts = [p.strip() for p in query.split(",")]
    if len(parts) < 3:
        return "", "", ""

    name_raw, phone_raw, email_raw = parts[0], parts[1], parts[2]
    name = name_raw if re.fullmatch(r"[가-힣A-Za-z]{2,20}", name_raw) else ""
    phone = _extract_phone(phone_raw)
    email = _extract_email(email_raw)
    return name, phone, email


def has_required_profile_fields(query: str) -> bool:
    name, phone, email = extract_profile_csv(query)
    return bool(name and phone and email)


def upsert_user_profile(name: str, phone: str, email: str) -> dict:
    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT user_id
            FROM users
            WHERE email = %s OR phone = %s
            LIMIT 1
            """,
            (email, phone),
        )
        row = cur.fetchone()

        if row:
            user_id = row[0]
            cur.execute(
                """
                UPDATE users
                SET name = %s, phone = %s, email = %s
                WHERE user_id = %s
                """,
                (name, phone, email, user_id),
            )
            return {
                "ok": True,
                "user_id": user_id,
                "message": f"사용자 정보가 업데이트되었습니다. user_id={user_id}",
            }

        user_id = f"USRNEW{uuid.uuid4().hex[:8].upper()}"
        cur.execute(
            """
            INSERT INTO users (user_id, name, phone, email)
            VALUES (%s, %s, %s, %s)
            """,
            (user_id, name, phone, email),
        )
        return {
            "ok": True,
            "user_id": user_id,
            "message": f"사용자 정보가 등록되었습니다. user_id={user_id}",
        }


def register_user_from_query(query: str) -> dict:
    name, phone, email = extract_profile_csv(query)

    if not (name and phone and email):
        return {
            "ok": False,
            "message": "회원 등록을 진행하려면 이름, 전화번호, 이메일을 함께 알려주세요. 예: 홍길동, 010-1234-5678, hong@example.com",
        }

    return upsert_user_profile(name, phone, email)

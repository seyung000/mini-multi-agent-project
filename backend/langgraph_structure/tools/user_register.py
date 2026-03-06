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


def _extract_name(text: str) -> str:
    query = (text or "").strip()

    # 쉼표 구분 형식 우선 처리: "박땡땡, 010-..., park@..."
    if "," in query:
        first = query.split(",", 1)[0].strip()
        first = re.sub(r"^(예약해줘|예약하고 싶어|예약하고 싶어요|예약 신청)\s*", "", first)
        first = re.sub(r"^(이름\s*[:=]?\s*)", "", first, flags=re.I)
        if re.fullmatch(r"[가-힣A-Za-z]{2,20}", first):
            return first

    patterns = [
        r"(?:이름(?:은|는)?\s*[:=]?\s*)([가-힣A-Za-z]{2,20})",
        r"(?:저는|나는|제가|i am)\s*([가-힣A-Za-z]{2,20})",
        r"(?:name(?: is)?\s*[:=]?\s*)([A-Za-z]{2,20})",
    ]
    for p in patterns:
        m = re.search(p, query, flags=re.I)
        if m:
            return m.group(1)

    # 이메일 앞 local-part는 이름으로 사용하지 않음
    return ""


def _extract_profile_csv(text: str) -> tuple[str, str, str]:
    query = (text or "").strip()
    if "," not in query:
        return "", "", ""

    parts = [p.strip() for p in query.split(",")]
    if len(parts) < 3:
        return "", "", ""

    name_raw, phone_raw, email_raw = parts[0], parts[1], parts[2]
    name_raw = re.sub(r"^(이름\s*[:=]?\s*)", "", name_raw, flags=re.I)

    name = name_raw if re.fullmatch(r"[가-힣A-Za-z]{2,20}", name_raw) else ""
    phone = _extract_phone(phone_raw)
    email = _extract_email(email_raw)
    return name, phone, email


def has_required_profile_fields(query: str) -> bool:
    name, phone, email = _extract_profile_csv(query)
    return bool(name and phone and email)


def register_user_from_query(query: str) -> dict:
    name, phone, email = _extract_profile_csv(query)

    if not (name and phone and email):
        return {
            "ok": False,
            "message": "예약을 진행하려면 이름, 전화번호, 이메일을 함께 알려주세요. 예: 이름 홍길동, 010-1234-5678, hong@example.com",
        }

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
                SET name = %s, phone = %s, email = %s, consent_privacy = TRUE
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
            INSERT INTO users (user_id, name, phone, email, consent_marketing, consent_privacy)
            VALUES (%s, %s, %s, %s, FALSE, TRUE)
            """,
            (user_id, name, phone, email),
        )
        return {
            "ok": True,
            "user_id": user_id,
            "message": f"사용자 정보가 등록되었습니다. user_id={user_id}",
        }

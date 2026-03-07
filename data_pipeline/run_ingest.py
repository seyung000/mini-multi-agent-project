from pathlib import Path

from data_pipeline.common.connection import execute
from data_pipeline.ingest.data_ingest import load_reservation_excel


DEFAULT_INPUT_FILE = Path(__file__).resolve().parents[1] / "data" / "reservation_dummy_data_extended.xlsx"
REQUIRED_TABLES = [
    "knowledge_chunks",
    "services",
    "providers",
    "locations",
    "users",
    "availability",
    "bookings",
    "policies",
]


def _validate_db_schema() -> None:
    for table in REQUIRED_TABLES:
        exists = execute(
            "SELECT to_regclass(%s) IS NOT NULL;",
            (f"public.{table}",),
            fetchone=True,
        )
        if not exists or not bool(exists[0]):
            raise RuntimeError(f"{table} 테이블이 없습니다. infra/init.sql을 먼저 실행하세요.")


def main() -> None:
    _validate_db_schema()

    if not DEFAULT_INPUT_FILE.exists():
        raise FileNotFoundError(f"입력 파일이 없습니다: {DEFAULT_INPUT_FILE}")

    result = load_reservation_excel(str(DEFAULT_INPUT_FILE))

    print("\n예약 더미 데이터 적재 완료")
    for key, value in result.items():
        print(f"- {key}: {value}")


if __name__ == "__main__":
    main()

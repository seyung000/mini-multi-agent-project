import os
from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv(), override=True)

# --------------------------------------
# DATABASE SETTINGS
# --------------------------------------
# PostgreSQL Info
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB")
POSTGRES_USER = os.getenv("POSTGRES_USER")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")

POSTGRES_CONN_STR = (
    f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)


# --------------------------------------
# EMBEDDING MODEL SETTINGS
# --------------------------------------
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
EMBEDDING_DIM = 1536


# --------------------------------------
# OPENAI API KEY
# --------------------------------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# 임베딩 모듈에 기존 이름을 유지하기 위한 alias
OPENAPI_API_KEY = OPENAI_API_KEY
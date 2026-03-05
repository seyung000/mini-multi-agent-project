-- Reservation platform schema + chatbot memory
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS locations (
  location_id   VARCHAR(32) PRIMARY KEY,
  location_name TEXT NOT NULL,
  address       TEXT,
  phone         TEXT,
  open_hours    TEXT
);

CREATE TABLE IF NOT EXISTS services (
  service_id    VARCHAR(32) PRIMARY KEY,
  service_name  TEXT NOT NULL,
  category      TEXT,
  duration_min  INT,
  price_krw     INT,
  prep          TEXT,
  eligibility   TEXT
);

CREATE TABLE IF NOT EXISTS providers (
  provider_id    VARCHAR(32) PRIMARY KEY,
  provider_name  TEXT NOT NULL,
  specialty      TEXT,
  location_id    VARCHAR(32) REFERENCES locations(location_id),
  location_name  TEXT,
  timezone       TEXT
);

CREATE TABLE IF NOT EXISTS users (
  user_id             VARCHAR(32) PRIMARY KEY,
  name                TEXT,
  phone               TEXT,
  email               TEXT,
  consent_marketing   BOOLEAN NOT NULL DEFAULT FALSE,
  consent_privacy     BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS availability (
  slot_id       VARCHAR(32) PRIMARY KEY,
  provider_id   VARCHAR(32) NOT NULL REFERENCES providers(provider_id),
  location_id   VARCHAR(32) NOT NULL REFERENCES locations(location_id),
  date          DATE NOT NULL,
  start_at      TIMESTAMPTZ NOT NULL,
  end_at        TIMESTAMPTZ NOT NULL,
  status        TEXT NOT NULL CHECK (status IN ('open', 'blocked', 'booked'))
);

CREATE TABLE IF NOT EXISTS bookings (
  booking_id    VARCHAR(32) PRIMARY KEY,
  user_id       VARCHAR(32) NOT NULL REFERENCES users(user_id),
  service_id    VARCHAR(32) NOT NULL REFERENCES services(service_id),
  provider_id   VARCHAR(32) NOT NULL REFERENCES providers(provider_id),
  location_id   VARCHAR(32) NOT NULL REFERENCES locations(location_id),
  start_at      TIMESTAMPTZ NOT NULL,
  end_at        TIMESTAMPTZ NOT NULL,
  status        TEXT NOT NULL CHECK (status IN ('confirmed', 'cancelled', 'no_show')),
  channel       TEXT,
  created_at    TIMESTAMPTZ,
  updated_at    TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS policies (
  policy_id     VARCHAR(32) PRIMARY KEY,
  title         TEXT NOT NULL,
  content       TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_availability_filter
  ON availability (location_id, provider_id, date, status, start_at);

CREATE INDEX IF NOT EXISTS idx_bookings_user
  ON bookings (user_id, start_at DESC);

CREATE INDEX IF NOT EXISTS idx_bookings_provider
  ON bookings (provider_id, start_at DESC);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
  chunk_id      BIGSERIAL PRIMARY KEY,
  source_type   TEXT NOT NULL CHECK (source_type IN ('services', 'policies')),
  source_id     VARCHAR(64) NOT NULL,
  title         TEXT NOT NULL,
  content       TEXT NOT NULL,
  embedding     vector(1536) NOT NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_source
  ON knowledge_chunks (source_type, source_id);

-- Chatbot memory tables
CREATE TABLE IF NOT EXISTS chatbot_chatsession (
  id                 BIGSERIAL PRIMARY KEY,
  session_id         VARCHAR(64) NOT NULL UNIQUE,
  summary            TEXT NOT NULL DEFAULT '',
  summary_updated_at TIMESTAMPTZ NULL,
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chatbot_chatmessage (
  id          BIGSERIAL PRIMARY KEY,
  session_id  BIGINT NOT NULL REFERENCES chatbot_chatsession(id) ON DELETE CASCADE,
  role        VARCHAR(16) NOT NULL CHECK (role IN ('user', 'assistant')),
  content     TEXT NOT NULL,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS chatbot_chatmessage_session_id_idx
  ON chatbot_chatmessage(session_id);

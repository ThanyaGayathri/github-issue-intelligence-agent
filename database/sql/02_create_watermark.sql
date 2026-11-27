
CREATE TABLE IF NOT EXISTS control.ingestion_watermark (
    source_name TEXT PRIMARY KEY,

    last_watermark TIMESTAMPTZ NOT NULL,

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

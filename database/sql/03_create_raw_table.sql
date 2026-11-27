
CREATE TABLE IF NOT EXISTS raw.github_issue (

    file_path TEXT NOT NULL,

    line_number INTEGER NOT NULL
        CHECK (line_number > 0),

    pulled_at TIMESTAMPTZ NOT NULL,

    record_key BIGINT NOT NULL,

    payload JSONB NOT NULL,

    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    PRIMARY KEY (file_path, line_number)
);

CREATE INDEX IF NOT EXISTS idx_github_issue_record_key
ON raw.github_issue (record_key);

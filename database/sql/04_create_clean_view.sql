
CREATE OR REPLACE VIEW clean.issue AS

WITH typed AS (

    SELECT
        record_key AS issue_id,

        (payload ->> 'number')::INTEGER
            AS issue_number,

        payload ->> 'title'
            AS title,

        payload ->> 'state'
            AS state,

        payload -> 'user' ->> 'login'
            AS author,

        (payload ->> 'created_at')::TIMESTAMPTZ
            AS created_at,

        (payload ->> 'updated_at')::TIMESTAMPTZ
            AS updated_at,

        (payload ->> 'closed_at')::TIMESTAMPTZ
            AS closed_at,

        (payload ->> 'comments')::INTEGER
            AS comments_count,

        payload ->> 'html_url'
            AS issue_url,

        pulled_at,
        loaded_at,
        file_path,
        line_number

    FROM raw.github_issue
),

ranked AS (

    SELECT
        *,

        ROW_NUMBER() OVER (

            PARTITION BY issue_id

            ORDER BY
                updated_at DESC NULLS LAST,
                pulled_at DESC,
                file_path DESC,
                line_number DESC

        ) AS rn

    FROM typed
)

SELECT
    issue_id,
    issue_number,
    title,
    state,
    author,
    created_at,
    updated_at,
    closed_at,
    comments_count,
    issue_url,
    pulled_at,
    loaded_at,
    file_path,
    line_number

FROM ranked

WHERE rn = 1;

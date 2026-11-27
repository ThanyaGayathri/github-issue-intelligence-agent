
-- ============================================================
-- SQL KPI LAYER
-- Source: clean.issue
-- All KPI calculations are performed in PostgreSQL.
-- ============================================================

BEGIN;

-- ============================================================
-- VIEW 1: WEEKLY ISSUE KPIs
-- Last 8 completed calendar weeks (Monday to Sunday, UTC)
-- ============================================================

CREATE OR REPLACE VIEW clean.weekly_issue_kpis AS

WITH boundaries AS (
    SELECT
        DATE_TRUNC(
            'week',
            NOW() AT TIME ZONE 'UTC'
        )::date AS current_week_start
),

weeks AS (
    SELECT
        GENERATE_SERIES(
            current_week_start - INTERVAL '8 weeks',
            current_week_start - INTERVAL '1 week',
            INTERVAL '1 week'
        )::date AS week_start
    FROM boundaries
),

closed_issues AS (
    SELECT
        issue_id,

        DATE_TRUNC(
            'week',
            closed_at AT TIME ZONE 'UTC'
        )::date AS week_start,

        EXTRACT(
            EPOCH FROM (closed_at - created_at)
        ) / 86400.0 AS days_to_close

    FROM clean.issue

    WHERE state = 'closed'
      AND closed_at IS NOT NULL
      AND created_at IS NOT NULL
      AND closed_at >= created_at
)

SELECT
    w.week_start,

    w.week_start + 6 AS week_end,

    COUNT(c.issue_id) AS closed_issues,

    ROUND(
        (
            PERCENTILE_CONT(0.5)
            WITHIN GROUP (
                ORDER BY c.days_to_close
            )
        )::numeric,
        2
    ) AS median_days_to_close

FROM weeks w

LEFT JOIN closed_issues c
    ON w.week_start = c.week_start

GROUP BY w.week_start

ORDER BY w.week_start;


-- ============================================================
-- VIEW 2: OVERALL KPI SUMMARY
-- ============================================================

CREATE OR REPLACE VIEW clean.issue_kpi_summary AS

WITH overall AS (
    SELECT
        COUNT(*) AS total_issues,

        COUNT(*) FILTER (
            WHERE state = 'open'
        ) AS open_issues,

        COUNT(*) FILTER (
            WHERE state = 'closed'
        ) AS closed_issues,

        ROUND(
            100.0 *
            COUNT(*) FILTER (
                WHERE state = 'closed'
            )
            / NULLIF(COUNT(*), 0),
            2
        ) AS closure_rate_pct

    FROM clean.issue
),

weekly_baseline AS (
    SELECT
        ROUND(
            (
                PERCENTILE_CONT(0.5)
                WITHIN GROUP (
                    ORDER BY closed_issues
                )
            )::numeric,
            2
        ) AS eight_week_median_closures

    FROM clean.weekly_issue_kpis
),

last_week AS (
    SELECT
        week_start,
        week_end,
        closed_issues,
        median_days_to_close

    FROM clean.weekly_issue_kpis

    ORDER BY week_start DESC
    LIMIT 1
)

SELECT
    o.total_issues,
    o.open_issues,
    o.closed_issues,
    o.closure_rate_pct,

    l.week_start AS last_week_start,
    l.week_end AS last_week_end,

    l.closed_issues AS last_week_closed_issues,

    l.median_days_to_close
        AS last_week_median_days_to_close,

    b.eight_week_median_closures,

    l.closed_issues - b.eight_week_median_closures
        AS closure_difference,

    CASE
        WHEN l.closed_issues >
             b.eight_week_median_closures
            THEN 'Above Median'

        WHEN l.closed_issues <
             b.eight_week_median_closures
            THEN 'Below Median'

        ELSE 'Equal to Median'

    END AS performance_status

FROM overall o

CROSS JOIN weekly_baseline b

CROSS JOIN last_week l;



-- ============================================================
-- VIEW 3: DAILY ISSUE KPIs
-- Last 3 calendar days, including today (UTC)
-- ============================================================

CREATE OR REPLACE VIEW clean.daily_issue_kpis AS

WITH boundaries AS (
    SELECT
        (NOW() AT TIME ZONE 'UTC')::date AS today
),

days AS (
    SELECT
        GENERATE_SERIES(
            today - INTERVAL '2 days',
            today,
            INTERVAL '1 day'
        )::date AS activity_date

    FROM boundaries
),

-- Count issues created each day
daily_created AS (
    SELECT
        (created_at AT TIME ZONE 'UTC')::date
            AS activity_date,

        COUNT(*) AS created_issues

    FROM clean.issue

    WHERE created_at IS NOT NULL

    GROUP BY 1
),

-- Count issues closed each day
-- and calculate median resolution duration
daily_closed AS (
    SELECT
        (closed_at AT TIME ZONE 'UTC')::date
            AS activity_date,

        COUNT(*) AS closed_issues,

        ROUND(
            (
                PERCENTILE_CONT(0.5)
                WITHIN GROUP (
                    ORDER BY
                        EXTRACT(
                            EPOCH FROM
                            (closed_at - created_at)
                        ) / 86400.0
                )
            )::numeric,
            2
        ) AS median_days_to_close

    FROM clean.issue

    WHERE state = 'closed'
      AND closed_at IS NOT NULL
      AND created_at IS NOT NULL
      AND closed_at >= created_at

    GROUP BY 1
),

-- Count issues whose latest update occurred each day
daily_updated AS (
    SELECT
        (updated_at AT TIME ZONE 'UTC')::date
            AS activity_date,

        COUNT(*) AS updated_issues

    FROM clean.issue

    WHERE updated_at IS NOT NULL

    GROUP BY 1
)

-- Combine all daily metrics
SELECT
    d.activity_date,

    COALESCE(c.created_issues, 0)
        AS created_issues,

    COALESCE(cl.closed_issues, 0)
        AS closed_issues,

    COALESCE(u.updated_issues, 0)
        AS updated_issues,

    cl.median_days_to_close,

    COALESCE(c.created_issues, 0)
        - COALESCE(cl.closed_issues, 0)
        AS net_issue_change,

    CASE
        WHEN d.activity_date =
             (NOW() AT TIME ZONE 'UTC')::date
            THEN FALSE
        ELSE TRUE
    END AS is_completed_day

FROM days d

LEFT JOIN daily_created c
    ON d.activity_date = c.activity_date

LEFT JOIN daily_closed cl
    ON d.activity_date = cl.activity_date

LEFT JOIN daily_updated u
    ON d.activity_date = u.activity_date

ORDER BY d.activity_date;


COMMIT;

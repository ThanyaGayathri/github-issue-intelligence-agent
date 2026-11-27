
-- Check 1: Clean issue uniqueness

SELECT
    'clean_issue_uniqueness' AS check_name,

    COUNT(*) = COUNT(DISTINCT issue_id)
        AS passed,

    COUNT(*) - COUNT(DISTINCT issue_id)
        AS violation_count

FROM clean.issue;


-- Check 2: Raw-to-clean reconciliation

SELECT
    'raw_clean_reconciliation' AS check_name,

    raw_count = clean_count AS passed,

    ABS(raw_count - clean_count)
        AS violation_count

FROM (
    SELECT
        (
            SELECT COUNT(DISTINCT record_key)
            FROM raw.github_issue
        ) AS raw_count,

        (
            SELECT COUNT(*)
            FROM clean.issue
        ) AS clean_count
) AS counts;


-- Check 3: Valid closure timestamp

SELECT
    'valid_closure_timestamp' AS check_name,

    COUNT(*) = 0 AS passed,

    COUNT(*) AS violation_count

FROM clean.issue

WHERE closed_at < created_at;

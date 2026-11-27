
# GitHub Issue Intelligence — KPI Knowledge Base

## Dataset and Business Scope

The data source is the public GitHub repository microsoft/vscode.

The pipeline retrieves GitHub issues using their updated_at timestamp.
Pull requests are excluded.

The raw.github_issue table preserves retrieved issue versions.
The clean.issue view contains the latest version of each unique issue.

All KPI values must be calculated using PostgreSQL.
The knowledge base contains definitions, not actual KPI values.

The dataset initially covers a limited ingestion period.
Results describe ingested issues, not necessarily the entire repository.

All calendar dates and time boundaries use UTC.

## Total Issues

Definition:
The total number of unique issues available in the clean dataset.

Formula:
COUNT(*) from clean.issue.

SQL view:
clean.issue_kpi_summary

Column:
total_issues

Synonyms:
Total tickets, issue count, total number of issues.

## Open Issues

Definition:
Issues whose latest state is open.

Formula:
Count issues where state = 'open'.

SQL view:
clean.issue_kpi_summary

Column:
open_issues

Synonyms:
Active issues, unresolved issues, current open backlog.

## Closed Issues

Definition:
Issues whose latest state is closed.

Formula:
Count issues where state = 'closed'.

SQL view:
clean.issue_kpi_summary

Column:
closed_issues

Synonyms:
Resolved issues, completed issues, closed tickets.

A closed issue does not necessarily mean that a bug was fixed.
GitHub issues may be closed for other reasons.

## Closure Rate

Definition:
The percentage of ingested issues whose latest state is closed.

Formula:
Closed issues / total issues * 100.

SQL view:
clean.issue_kpi_summary

Column:
closure_rate_pct

Unit:
Percentage, rounded to two decimal places.

If total issues is zero, the closure rate is NULL.

This metric is not a weekly closure rate or a resolution success rate.

## Daily Created Issues

Definition:
Number of unique ingested issues created on a specific UTC date.

Formula:
Count issues grouped by the UTC date of created_at.

SQL view:
clean.daily_issue_kpis

Columns:
activity_date, created_issues

Synonyms:
New issues, new tickets, issues raised today.

## Daily Closed Issues

Definition:
Number of currently closed issues whose closure timestamp
falls on a specific UTC date.

Formula:
Count issues where state = 'closed', grouped by closed_at date,
with valid creation and closure timestamps.

SQL view:
clean.daily_issue_kpis

Columns:
activity_date, closed_issues

Synonyms:
Daily closures, issues resolved today, tickets closed yesterday.

## Daily Updated Issues

Definition:
Number of unique issues whose latest updated_at timestamp
falls on a specific UTC date.

Formula:
Count issues grouped by the UTC date of updated_at.

SQL view:
clean.daily_issue_kpis

Columns:
activity_date, updated_issues

Synonyms:
Daily issue updates, recently modified issues, issue activity.

This metric counts issues by their latest update timestamp.
It does not count every historical update event.

## Daily Median Days to Close

Definition:
The median resolution duration of issues closed on a specific date.

Formula:
PERCENTILE_CONT(0.5) over
EXTRACT(EPOCH FROM (closed_at - created_at)) / 86400.0.

SQL view:
clean.daily_issue_kpis

Columns:
activity_date, median_days_to_close

Unit:
Days, rounded to two decimal places.

Synonyms:
Typical resolution time, median closure time,
median time to resolve, typical time to close.

If no qualifying issues were closed, the median is NULL.
NULL must not be interpreted as zero days.

## Daily Net Issue Change

Definition:
The difference between issues created and issues closed on a date.

Formula:
created_issues - closed_issues.

SQL view:
clean.daily_issue_kpis

Columns:
activity_date, net_issue_change

Interpretation:
Positive means more issues were created than closed.
Negative means more issues were closed than created.
Zero means equal counts.

This is not an exact backlog change because reopening events
and incomplete ingestion coverage are not represented.

## Daily Reporting Window

The daily KPI view contains three UTC calendar dates,
including the current date.

Today is an incomplete calendar day.

SQL view:
clean.daily_issue_kpis

Columns:
activity_date, is_completed_day

is_completed_day is TRUE for previous calendar dates
and FALSE for the current calendar date.

A completed calendar day does not guarantee complete ingestion coverage.

For today, yesterday, or the last three calendar days,
use the daily KPI view.

For dates outside this window, query clean.issue using
the appropriate timestamp and UTC date boundaries.

## Weekly Issue Closures

Definition:
Number of currently closed issues grouped by closure week.

Formula:
Count qualifying closed issues grouped by the UTC week of closed_at.

SQL view:
clean.weekly_issue_kpis

Columns:
week_start, week_end, closed_issues

Weeks start on Monday and end on Sunday.

The view contains the last eight completed calendar weeks.
The current incomplete week is excluded.

Synonyms:
Weekly resolved issues, weekly closure count,
issues closed per week.

## Weekly Median Days to Close

Definition:
The median resolution duration of qualifying issues
closed during a particular week.

Formula:
PERCENTILE_CONT(0.5) over issue resolution durations in days.

SQL view:
clean.weekly_issue_kpis

Columns:
week_start, week_end, median_days_to_close

Unit:
Days, rounded to two decimal places.

The median is NULL when there are no qualifying closures.

## Last Week Closures

Definition:
Number of qualifying issues closed during the most recent
completed Monday-to-Sunday UTC calendar week.

SQL view:
clean.issue_kpi_summary

Columns:
last_week_start, last_week_end, last_week_closed_issues

Last week does not mean the previous seven rolling days.

## Last Week Median Days to Close

Definition:
Median resolution duration of qualifying issues closed
during the previous completed calendar week.

SQL view:
clean.issue_kpi_summary

Column:
last_week_median_days_to_close

Unit:
Days.

## Eight-Week Median Closures

Definition:
Median of the eight completed weekly closure counts.

Formula:
PERCENTILE_CONT(0.5) over the eight weekly closed_issues values.

SQL view:
clean.issue_kpi_summary

Column:
eight_week_median_closures

The baseline includes the most recently completed week.

This metric is a median of weekly counts, not a median
of issue resolution durations.

The baseline is provisional until sufficient historical
data has been ingested.

## Weekly Closure Difference

Definition:
Difference between last week's closure count and the
eight-week median closure count.

Formula:
last_week_closed_issues - eight_week_median_closures.

SQL view:
clean.issue_kpi_summary

Column:
closure_difference

Positive means above the baseline.
Negative means below the baseline.
Zero means equal to the baseline.

## Weekly Performance Status

Definition:
Comparison of last week's closure count against the
eight-week median closure count.

SQL view:
clean.issue_kpi_summary

Column:
performance_status

Possible values:
Above Median
Below Median
Equal to Median

Higher closure volume does not necessarily mean better
overall engineering performance.

The comparison is provisional when historical coverage
is incomplete.

## Available SQL Views

clean.issue:
Issue-level records containing the latest version of each issue.

clean.daily_issue_kpis:
Daily created, closed and updated issue counts,
median resolution duration and net issue change.

clean.weekly_issue_kpis:
Weekly closure counts and median resolution duration
for eight completed weeks.

clean.issue_kpi_summary:
Overall issue counts, closure rate, last-week metrics,
eight-week baseline and performance comparison.

Use the existing KPI views whenever they contain the
requested metric.

## Data Coverage and Interpretation Rules

The initial ingestion uses an updated_at lookback window,
not a complete repository history.

Missing historical data must not be interpreted as
confirmed zero repository activity.

Zero-filled dates and weeks represent no matching records
in the currently ingested dataset.

Weekly and eight-week metrics must be described as
provisional until historical backfill is completed.

Today's daily counts are partial.

The latest issue state does not preserve every closure,
reopening or update event.

All numeric answers must come from the SQL tool.
Never invent KPI values or calculate them from retrieved text.

If a metric is unavailable, report that it is unavailable.
Do not replace missing values with fabricated numbers.

Always distinguish the ingested dataset from the
complete GitHub repository.

-- Ticket Status Duration Query
-- Purpose: Retrieve tickets that passed through a specific status (e.g., "SQA Post Release Testing")
-- along with the dates and comments for when they entered and exited that status.
--
-- Tables: bugs, bug_posts
-- Run against your bug-tracking database in your SQL client (SSMS, DBeaver, etc.)

SELECT
    b.bg_id,
    b.bg_short_desc,

    MAX(bp1.bp_date)                          AS [Status Change 1 Date],
    MAX(CAST(bp1.bp_comment AS NVARCHAR(MAX))) AS [Status Change 1 Comment],

    MAX(bp2.bp_date)                          AS [Status Change 2 Date],
    MAX(CAST(bp2.bp_comment AS NVARCHAR(MAX))) AS [Status Change 2 Comment]

FROM bugs b

LEFT JOIN bug_posts bp1
    ON  bp1.bp_bug  = b.bg_id
    AND bp1.bp_type = 'update'
    AND bp1.bp_comment LIKE '%to "18 - SQA Post Release Testing"%'

LEFT JOIN bug_posts bp2
    ON  bp2.bp_bug  = b.bg_id
    AND bp2.bp_type = 'update'
    AND bp2.bp_comment LIKE 'changed status from "18 - SQA Post Release Testing" to%'

WHERE (
    bp1.bp_bug IS NOT NULL
    OR bp2.bp_bug IS NOT NULL
)
-- Exclude internal/admin organizations (replace org IDs with your own values)
AND bg_org NOT IN (1, 38, 39, 40)

GROUP BY
    b.bg_id,
    b.bg_short_desc

ORDER BY b.bg_id DESC;

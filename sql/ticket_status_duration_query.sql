SELECT
b.bg_id,
b.bg_short_desc,

MAX(bp1.bp_date) AS [Status Change 1 Date],
MAX(CAST(bp1.bp_comment AS NVARCHAR(MAX))) AS [Status Change 1 Comment],

MAX(bp2.bp_date) AS [Status Change 2 Date],
MAX(CAST(bp2.bp_comment AS NVARCHAR(MAX))) AS [Status Change 2 Comment]

FROM bugs b

LEFT JOIN bug_posts bp1
ON bp1.bp_bug = b.bg_id
AND bp1.bp_type = 'update'
AND bp1.bp_comment LIKE '%to "18 - SQA Post Release Testing"%'

LEFT JOIN bug_posts bp2
ON bp2.bp_bug = b.bg_id
AND bp2.bp_type = 'update'
AND bp2.bp_comment LIKE 'changed status from "18 - SQA Post Release Testing" to%'

WHERE(
bp1.bp_bug IS NOT NULL
OR bp2.bp_bug IS NOT NULL
)
AND bg_org NOt in (1,38,39,40)

GROUP BY
b.bg_id,
b.bg_short_desc

ORDER BY b.bg_id DESC;

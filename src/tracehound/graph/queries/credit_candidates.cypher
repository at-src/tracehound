// returns: eligible candidate_ids per credit sentence and claim, restricted to documents from the credited source carrying that claim no later than the citing document
// params: $ids
// mode: read
MATCH (d:Document {counted: true})-[c:CITES]->(s:Source)
WHERE c.kind IN ['credit', 'first_credit'] AND ($ids IS NULL OR d.id IN $ids)
UNWIND c.sentence_indexes AS si
OPTIONAL MATCH (d)-[k:CARRIES]->(cl:Claim)
WHERE si IN k.sentence_indexes
WITH d, c, s, si, cl, coalesce(d.published_at, d.date + 'T23:59:59Z') AS d_ts
OPTIONAL MATCH (s)-[:PUBLISHED]->(t:Document {counted: true})-[:CARRIES]->(cl)
WHERE t <> d AND t.date IS NOT NULL AND d.date IS NOT NULL
  AND coalesce(t.published_at, t.date + 'T00:00:00Z') <= d_ts
WITH DISTINCT d, s, c, si, cl, t ORDER BY t.id
WITH d, s, c, si, cl, collect(t) AS candidates
WITH d, s, c, si, cl, candidates,
     CASE WHEN size(candidates) = 1 THEN candidates[0] ELSE null END AS target
RETURN d.id AS from_id, s.key AS source, c.kind AS kind, si AS sentence_index, cl.key AS claim,
       [candidate IN candidates | candidate.id] AS candidate_ids,
       target.id AS to_id, coalesce(target.published_at, target.date + 'T00:00:00Z') AS to_ts
ORDER BY from_id, source, kind, sentence_index

// does: restores previously inferred document credits to their original outlet before reassessing candidates, scoped to $ids
// params: $ids
// mode: write
MATCH (d:Document)-[r:CITES]->(:Document), (s:Source)
WHERE r.resolution = 'claim_date' AND s.key = r.credited_source AND ($ids IS NULL OR d.id IN $ids)
WITH d,s,r.kind AS kind,collect(r) AS inferred
MERGE (d)-[c:CITES {kind:kind}]->(s)
SET c.resolution='name', c.evidence=coalesce(c.evidence,head(inferred).evidence), c.later=false
WITH c,inferred,coalesce(c.sentence_indexes,[]) AS original
UNWIND inferred AS r
WITH c, original, r, r.sentence_indexes AS indexes
DELETE r
WITH c,original,indexes
UNWIND original + indexes AS ix
WITH DISTINCT c,ix ORDER BY ix
WITH c,collect(ix) AS indexes
SET c.sentence_indexes=indexes,c.count=size(indexes)

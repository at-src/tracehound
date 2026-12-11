// returns: one row per counted Document: id, source (the smallest key of the sources publishing it), source_name (that source's name, its key when it has no name), headline, date, copies, direct (distinct other counted documents with a CITES relationship to it), total (distinct other counted documents that reach it along CITES within 6 hops) and others (the other counted documents, the base of direct and total), ordered by total and direct descending, then id, at most $limit rows among eligible editorial records; omit $excluded document IDs from both endpoints
// params: $limit, $excluded
// mode: read
CALL () {
  OPTIONAL MATCH (n:Document {counted: true})
  WHERE NOT n.id IN $excluded
  RETURN count(n) - 1 AS others
}
MATCH (d:Document {counted: true})
WHERE NOT d.id IN $excluded
OPTIONAL MATCH (d)<-[:CITES]-(c:Document {counted: true})
WHERE c <> d AND NOT c.id IN $excluded
WITH others, d, count(DISTINCT c) AS direct
OPTIONAL MATCH ANY SHORTEST (d)<-[:CITES]-{1,6}(y:Document {counted: true})
WHERE y <> d AND NOT y.id IN $excluded
WITH others, d, direct, count(DISTINCT y) AS total
OPTIONAL MATCH (s:Source)-[:PUBLISHED]->(d)
WITH others, d, direct, total, s
ORDER BY s.key
WITH others, d, direct, total, head(collect(s)) AS src
RETURN d.id AS id, src.key AS source, coalesce(src.name, src.key) AS source_name, d.headline AS headline, d.date AS date, d.copies AS copies, direct, total, others
ORDER BY total DESC, direct DESC, id
LIMIT $limit

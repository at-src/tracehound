// returns: shortest surviving citation path per counted document within six hops when documents published by $source cannot relay citations. Both endpoints remain eligible.
// params: $id, $source
// mode: read
MATCH (:Source {key: $source})-[:PUBLISHED]->(owned:Document)
WITH collect(DISTINCT owned.id) AS blocked
MATCH p = ANY SHORTEST (target:Document {id: $id})
  ((b:Document)<-[r:CITES]-(a:Document)
    WHERE b.id = $id OR NOT b.id IN blocked
  ){1,6}(c:Document {counted: true})
WHERE c <> target
RETURN c.id AS id, c.headline AS headline, length(p) AS hops,
       [n IN nodes(p) | n.id] AS nodes, [r IN relationships(p) | r.kind] AS kinds
ORDER BY hops, id

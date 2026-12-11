// returns: one shortest eligible path per counted citing document, with ordered document IDs, citation kinds and evidence bases
// params: $id, $mode, $omit_from, $omit_to, $omit_kind
// mode: read
MATCH p = ANY SHORTEST (target:Document {id: $id})
  ((b:Document)<-[r:CITES]-(a:Document)
    WHERE ($mode <> 'documented' OR NOT coalesce(r.resolution, '') IN ['claim_date', 'name'])
      AND ($mode <> 'reliance' OR any(v IN coalesce(r.purpose, []) WHERE v IN ['methodology','result']))
      AND NOT (a.id = $omit_from AND b.id = $omit_to AND r.kind = $omit_kind)
  ){1,6}(c:Document {counted: true})
WHERE c <> target
WITH c,p WHERE $mode <> 'direct' OR length(p) = 1
RETURN c.id AS id, c.headline AS headline, length(p) AS hops,
       [n IN nodes(p) | n.id] AS nodes, [r IN relationships(p) | r.kind] AS kinds
ORDER BY hops, id

// returns: primary documents and incidental pages linked by editorial stories, with distinct direct citing stories and the editorial corpus size
// params: $excluded
// mode: read
CALL () {
  MATCH (d:Document {counted:true}) WHERE NOT d.id IN $excluded
  RETURN count(d) AS base
}
MATCH (story:Document {counted:true})-[:CITES]->(page:Document)
WHERE NOT story.id IN $excluded AND (page.id IN $excluded OR NOT coalesce(page.counted,false))
WITH page,base,count(DISTINCT story) AS citing
RETURN page.id AS id,page.headline AS headline,page.canonical_url AS url,
       CASE WHEN page.type = 'primary' THEN 'primary document' ELSE 'linked page' END AS record_class,
       citing,base
ORDER BY record_class,citing DESC,id

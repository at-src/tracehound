# Attribution benchmark

Ten cases were frozen from the shipped SpaceX and Jensen investigations before changing the credit resolver. The fixture records the citing ID, excerpt or imported evidence key, sentence position, credited outlet, candidate IDs and expected target. Two explicit URLs identify documents. Four credits have no eligible article, two have multiple candidates on different dates, and two include same-day alternatives.

From an installed checkout run `python tests/fixtures/attribution/score.py`. The scorer copies the stores into a temporary directory, reprocesses credits for the selected documents, and compares actual outgoing relationships with the labels. An outlet-only case passes when the correct source receives the credit and no article receives it.

| Reviewer | Document targets correct | Correct outlet | Correctly left at outlet | False article assignments |
|---|---:|---:|---:|---:|
| Agent | 2/2 | 8/8 | 8/8 | 0 |

The labels assess what the stored evidence identifies. The sample deliberately includes ambiguous cases and has no human-reviewed labels. Its two positive document cases are explicit links. The result measures these regression cases only. Human-reviewed additions should use a separate reviewer label and preserve this frozen set.


## Comparison against recorded hyperlinks

Run `python tests/fixtures/attribution/corroboration.py` from the checkout. This second evaluation selects every Jensen article/outlet/credit-kind/evidence combination that also has exactly one linked document published by the credited outlet. The credit resolver uses source, shared claim and date. The evaluation compares its article choice with the separately recorded hyperlink.

Across 222 cases covering 75 linked targets, the resolver assigned an article in 10 cases. Eight agreed with the link, two differed, and 212 remained at outlet level. Agreement among assignments was 8/10; assignment coverage was 10/222. A link elsewhere in the same story can refer to a different fact. These are document-level corroboration results from one imported dataset. Independent human review of the cited passage is still needed to establish attribution accuracy.

The same script compares two baselines on these cases. The recency baseline picks the latest eligible counted publication from the credited outlet, excluding the citing document and abstaining when timestamps tie. Date-only records use the resolver's day-boundary convention.

| Method | Agrees with linked article | Different article | No article assigned |
|---|---:|---:|---:|
| Shared claim, publisher and date | 8 | 2 | 212 |
| Latest eligible article | 6 | 3 | 213 |
| Retain outlet credit | 0 | 0 | 222 |

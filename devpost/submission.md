# Project name

Tracehound

## Elevator pitch

Give your agent a headline and ask who reported it first. Tracehound follows the citations in Relate so you can check the answer and challenge it.

## Inspiration

Ten headlines about the same allegation can look like ten confirmations. Before I share one, I want to know who actually reported it and what the others added. That usually means opening tabs, following links and trying to remember which “according to” led where. I wanted to hand that work to my coding agent and still be able to check its answer.

## What it does

Tracehound gives your agent tools to collect records, follow citations and show the evidence behind a connection. You ask the question. The agent chooses the queries and can give you a short answer, a sourcing memo or a path you can open yourself.

Try two questions on the included Jensen Huang news investigation:

> How many stories in this collection point directly to the New York Times report?
>
> Of those, how many actually link to it?

The first answer is **177**. The second is **57**. The saved graph includes historical article-level inferences alongside recorded hyperlinks. An editor deciding whether to describe a claim as independently confirmed now has a reason to open the source. A reader deciding whether to share the headline can ask the same question.

The same tools work on other kinds of evidence. In the court investigation, twelve rulings reach *Skidmore v. Swift & Co.* within six citation steps. Ask the agent to set aside Supreme Court opinions as intermediaries and six rulings still have a path. You can open an excluded ruling to see exactly where its path broke. The six shipped investigations cover news, research papers, US court opinions and Wikipedia citations.

## How I built it

Python adapters turn each corpus into documents, sources and citation relationships. A source publishes a document. A document can cite another document, credit an outlet by name, or carry a claim. Each citation records its basis and, when available, the supporting passage. The agent can handle language tasks such as identifying claims, then query those relationships through the CLI or Relate's read-only MCP interface.

Each investigation lives in a **single persistent Relate file**. I chose that mode so another person can open the same evidence after the agent session ends. Saved Cypher queries compute reach and return the paths behind the counts. The report also loads the exported graph into an in-memory Relate database through WebAssembly. Change which citations count and the browser reruns the traversal. Copy the evidence link and another reader with access to that report can replay your comparison.

## Challenges I ran into

“According to Reuters” names a publisher. It can leave several articles as plausible sources. The current resolver keeps the outlet credit when several candidates fit. A second challenge was deciding what belongs in each ranking: an ETF quote page can be an important link in a story while making a poor candidate for “most influential news story.” Tracehound keeps that page in the graph and ranks editorial stories separately.

## Accomplishments I'm proud of

A fresh Windows install reproduced all six saved investigations. One command checks the store hash, reruns the reach ranking and prints a citation path in reading order. I also tested collection on a fresh paper investigation: the graph connected *Mastering the game of Go with deep neural networks and tree search* to *Deep learning* and from there to *Long Short-Term Memory*.

## What I learned

The most useful answer is sometimes the outlet name. In 222 news-credit cases with a recorded hyperlink for comparison, the resolver picked a specific article ten times. Eight picks agreed with the link and two differed. Picking the latest eligible article from the outlet agreed six times and differed three times. A link elsewhere in a story can concern a different fact, so passage-level review is the next test.

## What's next for Tracehound

I want readers to judge a fresh set of attribution passages and compare their decisions with the resolver's. I also want to see what people ask their agents when they bring their own dated, linked records through the existing JSON Lines adapter.

## Try it

Open the repository in your coding agent and give it this prompt:

> Read `power/dev.kiro/INSTRUCTIONS.md`. Use the shipped `jensen-coverage` investigation under `examples`. Find the most-reaching story. How many other stories connect to it directly? Now count only direct connections backed by recorded URL links. Show me one citing story and the evidence for its connection.

For a credential-free replay from the repository root in an active Python 3.11+ virtual environment:

```sh
python -m pip install "relate-db==1.5.0" .
tracehound verify jensen-coverage --runs-dir examples --json
tracehound serve jensen-coverage --runs-dir examples
```

The store is `examples/jensen-coverage/jensen-coverage.rl`. Open **Citation evidence** in the served report to inspect the links yourself.

## Built with

Python, Relate by Neo4j, Cypher, JavaScript, WebAssembly, Model Context Protocol, OpenAlex, Semantic Scholar, CourtListener.

---

## Submission assets (outside the project story)

- Repository configured in this checkout: https://github.com/at-src/tracehound-kw
- Demo upload: `devpost/tracehound-demo.mp4`.
- Gallery lead: `devpost/images/01-claim-timeline.png` — One claim across 824 stories from 40 outlets.
- Gallery second: `devpost/images/02-arxiv-react.png` — The ReAct paper, its references and the later papers connected to it.
- Before submitting, confirm the repository opens signed out, includes the tested changes and has the required GitHub topic `relate`. Host the demo and paste its public video URL into Devpost.

# Palate

A taste engine. Name things you love from a curated catalog of movies, albums, books, and restaurants, and Palate builds a taste profile, recommends twelve new picks with specific explanations, and renders a shareable taste card with a fingerprint, an archetype, and your top taste signals.

For how the system works in detail (component map, the embedding and profile math, the recommendation and explanation pipelines, the card rules, state, tests, and how to extend it), see [ARCHITECTURE.md](ARCHITECTURE.md).

## Run it

Requirements: Python 3.10 or newer. Nothing else. No pip install, no build step, no API key.

```bash
python3 server.py
```

Then open http://127.0.0.1:8000 in a browser.

Port override:

```bash
PORT=8123 python3 server.py
```

One command demo (catalog validation, the full test suite, and one complete fixture profile printed end to end):

```bash
bash demo.sh
```

Add `--serve` to start the server after the demo passes: `bash demo.sh --serve`.

Tests on their own:

```bash
python3 -m unittest discover tests
python3 scripts/validate_catalog.py
```

## What it does

1. Pick: browse or search a hand curated catalog of 128 items (36 movies, 32 albums, 32 books, 28 restaurants) and love 5 to 15 of them.
2. Recommend: Palate builds a taste profile and returns 12 recommendations, 3 per category. Two per category are safe picks (well known, high confidence) and one is a deeper cut (a stretch pick chosen with a small novelty bonus). Every recommendation carries an explanation that names a shared theme or tag and a loved item by title.
3. Share: a taste card shows an 8 dimension fingerprint, one of 9 rule based archetypes, and your top signals. The card link encodes only your pick ids, so anyone opening it recomputes the identical card. A print stylesheet renders the card cleanly for saving to PDF.

## How it works

- Deterministic 80 dimension embeddings. Each item vector is built by hand from structured data: 36 tag dimensions, 24 theme dimensions (weighted 1.4, the strongest signal), 8 continuous attribute dimensions (intensity, warmth, complexity, darkness, playfulness, nostalgia, pace, intimacy), 6 era dimensions, and 6 setting dimensions, block weighted and L2 normalized. Every dimension has a name and a meaning, which is what makes the explanations honest.
- Taste profile: a weighted centroid of the loved item vectors, with category balancing (each pick weighted by 1 over the square root of its category count, so picking 8 movies and 2 books does not make movies count four times as much) and shrinkage toward a neutral prior for small pick counts (alpha = n / (n + 3)).
- Recommendations: brute force cosine similarity over the whole catalog (at 128 items, exact search beats an approximate index for trust), then maximal marginal relevance with a 0.75 relevance and 0.25 redundancy balance inside each category so the three picks in a row are not near duplicates.
- Explanations: ranked extraction of shared themes, shared tags, and close distinctive attributes, rendered through five named sentence templates. An explanation can only cite attributes that are actually shared, and a test (the explanation integrity test in tests/test_recommend.py) mechanically proves that for every fixture recommendation: every cited theme and tag is real data, every anchor is a real pick, and the anchor title and top reason phrase appear in the text.
- Taste card: fingerprint scores are the profile attribute means with a small consistency adjustment, archetypes are assigned by nine ordered rules (first match wins, rules are in palate/card.py), and top signals are the highest affinity themes and tags.

## Tech stack

- Python 3 standard library only, zero dependencies: http.server for the web server, unittest for tests.
- Vanilla HTML, CSS, and JavaScript for the web app. No framework, no bundler, no build step.
- Data: one hand written JSON file, data/catalog.json, validated against schema and coverage rules (every tag used at least 3 times across at least 2 categories, every theme at least 3 times, era and setting spread, attribute extremes at both ends, deep cuts and canonical anchors in every category) by scripts/validate_catalog.py.
- Design: warm gallery identity, paper and ink with an oxblood accent, Fraunces for display type, Source Sans 3 for UI text, IBM Plex Mono for exhibit numbers and data. Exhibit numbered catalog pieces, curator's-note explanations, and a double framed taste card composed like a printed exhibit label.

## What a recruiter should notice

- The embedding is interpretable by construction. There is no hidden model: any recommendation can be traced to exact vector dimensions, and the explanation layer is forbidden by test from inventing reasons.
- The eval is property based, not snapshot based. Four fixture profiles (a slow sci-fi thinker, a warm comfort seeker, a dark intense profile, a playful nostalgic) assert behavioural properties: no loved item is ever recommended, the diversity constraint holds, exactly one stretch pick lands per category, explanations cite only real attributes, and each fixture gets the fingerprint and archetype shape its taste implies.
- Determinism is total. Same picks, same profile, same recommendations in the same order, same card, offline, every time. That is what makes the share link work without any server side storage.
- The codebase is small and single purpose per file: catalog, embed, profile, recommend, explain, card, and a thin server that contains no recommendation math, so the engine is fully testable without HTTP.

## Honest limits

- The catalog is curated and finite: 128 items chosen and rated by one curator. Recommendations can only be as broad as the catalog, and a taste that lives outside it will get the closest available shape, not a true match.
- Attribute ratings are judgments. A different curator would rate some items differently, and the system is exactly as good as those ratings. Calibration anchors help; they do not remove the subjectivity.
- Cosine similarity over hand built attributes captures stated similarity (shared themes, moods, forms). It cannot capture quality, the chemistry of a specific cast or band, or why someone loves a flawed thing. The explanations are honest about the basis they use: Palate explains taste shape, not greatness.
- Restaurants are taste objects, not local search. An entry stands for a kind of meal and room. There are no maps, hours, or distances, and a restaurant recommendation reads best as "try this style of meal" rather than "travel here".
- The four fixture profiles are a small, judgment based eval appropriate for a portfolio demo. They catch incoherence; they are not a benchmark and do not prove quality for all real users.
- The diversity and novelty constants (0.75, 0.25, 0.08) are reasoned defaults chosen for interpretable behaviour, not tuned values. With no user data, tuning would be theatre.
- An optional LLM polish hook for explanation wording exists behind the PALATE_ENABLE_LLM_POLISH environment variable, off by default, with a guard that falls back to the template text if polish drops any title or reason phrase. The demo and all tests run with it off, and nothing in the product requires it.

## File layout

See ARCHITECTURE.md for the deep dive into the code as built, PLAN.md for the full specification this project was built from, including the build log at the end, and DESIGN.md for the visual specification.

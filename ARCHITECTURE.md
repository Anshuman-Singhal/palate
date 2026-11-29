# Palate: Architecture and Deep Dive

This document explains how Palate works under the surface: what each file does, how a set of picks becomes recommendations and a taste card, and why the code makes the choices it does. The README covers running the app and the short version. PLAN.md is the original build specification. DESIGN.md is the visual specification. This file is the reading guide for the code as it stands.

## What the system does

You pick 5 to 15 items you love from a fixed catalog of 128 items: 36 movies, 32 albums, 32 books, 28 restaurants. Palate turns those picks into a single 80 number vector, compares every other catalog item to that vector, picks 12 recommendations (3 per category), writes a short explanation for each one from data the two sides actually share, and builds a taste card with 8 fingerprint scores, one archetype, and a short list of top signals.

There is no learned model, no external API, and no database. The catalog is one JSON file. The embedding is built by hand from the fields in that file. The same picks always produce the same profile, the same recommendations in the same order, and the same card. That determinism is the reason the share link can carry only pick ids: anyone who opens the link recomputes the identical card on the server.

Why build it this way: a taste recommender is easy to fake with popularity and vague language. Palate takes the opposite bet. If every dimension has a name, every score can be traced, and every sentence in an explanation can be checked against the data, then the limits are visible too. The system explains taste shape (shared themes, moods, forms), not quality. That trade is stated in the README limits and it shapes every decision below.

## Component map

The Python package is `palate/`. The server is one file at the root. The browser code is in `web/`. Tests are in `tests/`. Nothing in the package imports the server, and the server contains no recommendation math, so the whole engine can be tested without HTTP.

| File | Responsibility | What it does not do |
|---|---|---|
| `data/catalog.json` | The catalog itself. One object with an `items` list. Each item carries id, title, creator, year, category, description, tags, themes, attributes, era, setting, popularity. No embedding is stored in the file. | It is data only. It has no code. |
| `palate/embed.py` | The vector space. Defines the ordered vocabularies (`TAGS` 36, `THEMES` 24, `ATTRIBUTES` 8, `ERAS` 6, `SETTINGS` 6), block weights, `embed_item(item)`, `neutral_prior_raw()`, and `cosine(a, b)`. Pure functions, no I/O. | It knows nothing about users, profiles, or files. |
| `palate/catalog.py` | Loading and validation. `CatalogStore` parses the JSON, validates each item against the schema, indexes by id, precomputes every item vector once at startup, and offers `get`, `vector`, `all_items`, `by_category`, and `search`. Also holds `validate_item`, `validate_catalog`, and `coverage_errors`. | It does not rank or recommend. |
| `palate/vocab.py` | Display language. `DISPLAY_NAMES` maps all 60 tag and theme slugs to readable phrases. `ATTRIBUTE_PHRASES` maps each (attribute, high/low) pair, 16 entries, to the phrase used in explanations. | It holds no logic beyond the maps. Both `explain.py` and `card.py` import from here so the wording cannot drift between them. |
| `palate/profile.py` | `build_profile(source, pick_ids)`. Validates the pick count (5 to 15 after deduping), resolves ids to items, computes category balancing weights, the weighted centroid, shrinkage toward a neutral prior, tag and theme affinities, and attribute means. Raises `ProfileError` with a machine readable `code`. | It does not pick recommendations or write sentences. |
| `palate/recommend.py` | `recommend(profile, catalog, per_category=3)` and `group_recommendations(recs)`. Scores candidates by cosine, selects per category with maximal marginal relevance, splits safe and stretch slots, excludes loved items. Returns items with a base score and a `kind`, no text. | It does not generate explanations or archetypes. |
| `palate/explain.py` | `extract_reasons(candidate, profile, loved_items)` and `explain(rec, profile, loved_items)`. Ranks shared themes, shared tags, close attributes, and anchor picks, then renders one of five templates. Also holds the optional LLM polish hook and its guard. | It does not change scores or ordering. It cannot invent a reason: every phrase traces to the reasons dict. |
| `palate/card.py` | `fingerprint(profile, loved_items)`, `assign_archetype(fp, profile)`, `top_signals(profile)`, and `build_card(profile, titles, loved_items)`. Holds the fingerprint order, low and high labels, and the `ARCHETYPES` copy for all 9 archetypes. Pure function of the profile, plus titles and loved items when the caller supplies them. | It does not read the catalog file. The server passes titles in. |
| `server.py` | HTTP only. Loads one global `CatalogStore` lazily, serves static files from `web/`, and implements the JSON routes in the API section below. Helpers `handle_catalog`, `handle_profile`, `handle_recommendations`, and `handle_card` are plain functions that take a store and return (status, payload), which is how `tests/test_api.py` tests the API without opening a socket. Uses `http.server.ThreadingHTTPServer`, binds `127.0.0.1`, port from `PORT` or 8000. | It contains no scoring, embedding, or card math. |
| `web/index.html`, `web/app.js`, `web/styles.css` | The main app: catalog grid with search and category filters, the pick flow, recommendations view, and card view. `app.js` holds all client state, calls the API with `fetch`, and renders what the API returns. | It does not recompute scores. Sorting and filtering in the browser are display only. |
| `web/card.html`, `web/card.js` | The standalone share page. Reads the `p` query parameter, posts those ids to `/api/card`, and renders the same card markup. | It writes nothing to local storage. |
| `web/vocab-display.js` | The browser copy of `DISPLAY_NAMES`, used for the reason chips under each recommendation. Kept in sync with `palate/vocab.py` by a test, not by a build step. | It is a copy, not a generated file. See the extension notes. |
| `scripts/validate_catalog.py` | Command line check that runs both schema validation and the coverage rules and prints counts per category. | It does not modify the catalog. |
| `scripts/demo_fixture.py` | Runs fixture F1 end to end from the command line and prints picks, all 12 recommendations with explanations, and the card summary. The fastest way to see the engine without a browser. | It does not start the server. |
| `demo.sh` | One command demo: catalog validation, the full test suite, then the fixture script. Pass `--serve` to start the server after. | - |
| `tests/fixtures.py` | Four hand picked profiles, F1 to F4, used across the test suite. See the tests section. | - |

Two deliberate duplications are worth naming because they look like mistakes. First, `renderCard()` exists by copy in both `web/app.js` and `web/card.js`. There is no bundler and no build step, so sharing the function would need one. The comments in both files say to keep the copies in sync by hand. Second, `DISPLAY_NAMES` exists in Python and in JavaScript for the same reason. That copy is checked mechanically (see tests), the card markup copy is not.

## The catalog and its schema

Each item in `data/catalog.json` has exactly 12 fields. Extra or missing fields fail validation.

- `id`: category prefix plus a lowercase slug, for example `mov-arrival`. Prefixes are `mov` for movies, `alb` for albums, `bok` for books, and `res` for restaurants. The prefix must match `category`.
- `title`, `creator`: non-empty strings. Creator means director for movies, artist for albums, author for books, and chef or neighborhood and city for restaurants.
- `year`: integer from 1900 to 2026, or null for restaurants where the opening year is not the point.
- `description`: 20 to 45 words, written to describe pace, mood, and concerns rather than plot. It may not contain the words amazing, perfect, ultimate, or iconic. `validate_item` in `catalog.py` enforces the word count and that ban.
- `tags`: 3 to 5 entries from the 36 tag list in `embed.py`, no duplicates.
- `themes`: 1 to 3 entries, each `{"name": ..., "weight": ...}` with a name from the 24 theme list. Exactly one entry has weight 1.0, the rest 0.6.
- `attributes`: exactly the 8 keys (intensity, warmth, complexity, darkness, playfulness, nostalgia, pace, intimacy), each a number from 0.0 to 1.0 in steps of 0.1. These are one curator's ratings. The plan describes a calibration habit: rate the extremes in a category first, then rate the rest against them. The code cannot check that habit, only the ranges.
- `era`: one of 6 values, from `era-pre70` to `era-2020s`. For restaurants this is the era the room evokes, not the opening year.
- `setting`: 1 to 2 entries from urban, rural, coastal, domestic, wilderness, otherworld.
- `popularity`: 0.0 to 1.0 in steps of 0.1. A curator judgment of how widely known the item is. It is used only for the safe versus stretch split in the recommender, never as a quality score and never in the profile.

Validation has two layers, and they run in different places. That split matters if you change the catalog.

1. Schema validation, `validate_item` and `validate_catalog` in `catalog.py`: per item field checks plus duplicate id detection. `CatalogStore.__init__` runs this, so the server refuses to start on bad schema. The error is a `CatalogError` naming the item id and the field.
2. Coverage rules, `coverage_errors` in `catalog.py`, labelled C1 to C7: exact counts per category (C1), every tag used by at least 3 items across at least 2 categories (C2), every theme used by at least 3 items (C3), every era and every setting on at least 8 items (C4), at least 10 items at or below 0.3 and at least 10 at or above 0.7 for each attribute (C5), at least 6 deep cuts (popularity at or below 0.4) and 6 canonical items (at or above 0.8) per category (C6), and no two items in the same category sharing the same set of themes (C7). The store does not run these at startup. `scripts/validate_catalog.py` and `tests/test_catalog.py` do. So a catalog can pass startup and still fail coverage. Run the script after any catalog edit.

Why so much coverage machinery for a demo catalog: without it, whole regions of taste have nothing to match against. If no item is both slow and dark, a slow, dark profile gets a mediocre match and a weak explanation. The rules force the catalog to span the space the embedding can express.

## The embedding

`embed_item` in `palate/embed.py` maps an item to 80 floats in five blocks, in a fixed order. The order is part of the system: indices are computed from the list positions in this file.

| Block | Dimensions | Contents | Raw value | Block weight |
|---|---|---|---|---|
| A, tags | 0 to 35 (36) | One dimension per tag | 1.0 if the item has the tag, else 0.0 | 1.0 |
| B, themes | 36 to 59 (24) | One dimension per theme | 1.0 for the primary theme, 0.6 for a secondary, else 0.0 | 1.4 |
| C, attributes | 60 to 67 (8) | The 8 continuous ratings, in the order intensity, warmth, complexity, darkness, playfulness, nostalgia, pace, intimacy | The rating itself, 0.0 to 1.0 | 0.8 |
| D, era | 68 to 73 (6) | One dimension per era | 1.0 for the item era, else 0.0 | 0.5 |
| E, setting | 74 to 79 (6) | One dimension per setting | 1.0 for the first setting, 0.7 for the second, else 0.0 | 0.5 |

Steps: build the raw vector, multiply each block by its weight, then divide by the L2 norm. Every item vector has length 1, so cosine similarity between two items, or between the profile and an item, is close to a plain dot product. `cosine()` still divides by the product of norms as a guard, so it stays correct on unnormalized test vectors.

Why these weights: themes carry the most specific taste signal and they are what explanations cite first, so block B weighs most at 1.4. Tags are broader and more numerous, at 1.0. Attributes are continuous and present on every item, so at 0.8 they shape the result without drowning the discrete matches. Era and setting are context, at 0.5 each. These are reasoned defaults, not fitted values. There is no user data to fit them against, and the README says so.

Why direct dimensions instead of hashing: the vocabularies are closed and small (60 named concepts plus attributes, era, setting). A hashed embedding, the approach the plan traces back to the vecsmith lineage, exists to handle open vocabulary text. Here it would only add collisions and hide meaning. With direct dimensions, dimension 41 is always the same theme, and an explanation can name it honestly. The cost is rigidity: adding a tag or theme means editing the list in `embed.py`, which changes the dimension count or the meaning of later indices, and rechecking coverage. That is treated as a schema change, not a data edit.

Worked intuition: a profile strong on the theme `memory` has a large value in that one block B dimension. A candidate whose primary theme is also `memory` contributes roughly 1.4 times that profile value to the dot product from that single dimension, the largest per dimension contribution available. That is why theme matches dominate both the ranking and the explanations. The math and the story agree because both read the same block.

The embedding is computed once per item when `CatalogStore` loads and held in a dict in memory. It is never written to disk. Storing it in the JSON would let a vector drift out of sync with the tags a curator edited. Recomputing at startup for 128 items is trivial.

## The taste profile

`build_profile` in `palate/profile.py` takes a store (or, for tests, a dict or list of items) and a list of pick ids, and returns a dict with `pick_ids`, `vector`, `tag_affinity`, `theme_affinity`, `attribute_means`, `category_counts`, and `pick_count`. The steps, in order:

1. Dedupe ids, preserving first occurrence. Counts and limits apply after deduping.
2. Reject fewer than 5 picks (`too_few_picks`), more than 15 (`too_many_picks`), or any unknown id (`unknown_item`). The HTTP layer maps these codes to 400 responses with the same code in the body.
3. Count picks per category. Each pick gets a category balancing weight `cat_w = 1 / sqrt(n_c)`, where `n_c` is the number of picks in that pick's category. Picking 8 movies and 2 books should not make movies count four times as much: the user may just find movies easier to name. The square root dampens the imbalance without erasing it. With equal counts per category, all weights are equal and the rule does nothing.
4. Take the weighted average of the loved item vectors using `cat_w`. That is the raw centroid.
5. Shrink toward a neutral prior. Let `n` be the pick count and `alpha = n / (n + 3)`. At 5 picks alpha is 0.625, at 12 it is 0.8, at 15 about 0.83. The prior, from `neutral_prior_raw()` in `embed.py`, is the weighted vector of a synthetic item with no tags, no themes, all 8 attributes at 0.5, and empty era and setting blocks. Before blending, the prior is rescaled so its length equals the raw centroid's length, so the blend changes direction, not magnitude. Then `blended = alpha * raw + (1 - alpha) * prior`, normalized to length 1. Because the prior is zero outside block C, in practice this pulls extreme attribute positions toward the middle when `n` is small, and leaves tag and theme direction alone. Small profiles stay broad on purpose: 5 picks is weak evidence.
6. Compute affinities with the same `cat_w`. `tag_affinity[t]` is the sum of `cat_w` over picks that carry tag `t`. `theme_affinity[h]` is the sum of `cat_w * theme weight` over picks, so a primary theme counts 1.0 and a secondary 0.6 per pick. Both are sums, not averages, so a signal in 4 picks outranks one in 1 pick. Only positive entries are kept. Explanations, signals, and parts of the card rank by these values and break ties alphabetically, which keeps output deterministic.
7. Compute `attribute_means`: for each attribute, the `cat_w` weighted mean of the raw ratings. These come from the item data directly, not from vector dimensions, so the card can be explained without mentioning block weights.

Pick order does not affect any of this math. Order is kept only for display (your picks, the card's title list) and for one tie break in anchor selection in `explain.py`.

## Recommendations

`recommend` in `palate/recommend.py` runs independently per category, in the fixed order movies, albums, books, restaurants. A loved movie never competes with a candidate book for a slot. Loved items are excluded absolutely, in every category and every slot.

For each category:

1. Base score: `base(j) = cosine(profile vector, item vector)` for every candidate `j` in the category. This is brute force over at most 36 items per category, 128 total. At this size an approximate index would be slower to trust and no faster in practice. Exact search is the deliberate choice.
2. Safe slots: the first 2 of the 3 picks come from candidates with popularity at or above 0.5, selected one at a time by maximal marginal relevance (below). If that pool runs out, the code falls back to the general pool for the remaining safe slot. Safe here means recognizable, not better.
3. Stretch slot: the last pick is selected from all remaining candidates with a novelty bonus added (below). It is labelled `kind: "stretch"` in the output and "Deeper cut" in the UI. The other two are `kind: "safe"`.

Maximal marginal relevance, applied greedily at each selection step within a category:

```
redundancy(j) = max cosine between j and any already selected item in this category, or 0 if none selected yet
mmr(j) = 0.75 * base(j) - 0.25 * redundancy(j)
```

The stretch step uses `mmr(j) + 0.08 * (1.0 - popularity(j))` instead. The 0.08 bonus is small on purpose: it tips the choice toward the less obvious item among near equals, it does not promote a weak match for being obscure.

Ties are broken by higher base score, then by item id in ascending alphabetical order. That last rule looks fussy and it is load bearing: without it, equal scores could order differently between runs or Python versions, and the share link promise breaks.

Effect of the diversity term: a candidate at 0.95 cosine to an already selected pick loses 0.2375 from its score. That is a large penalty relative to the gaps between candidates in this catalog (the fixture demo prints base scores roughly between 0.35 and 0.73), so it is usually enough to drop a near duplicate below a distinct, moderately matching item. The tests check the property form of this, not the constant: no two picks in a category should sit above 0.92 cosine unless fewer than 3 candidates existed below that threshold.

Output: a flat list of 12 dicts grouped by category, each with the full item object, `score` (the base cosine, rounded to 4 places for display only, all internal comparisons use full precision), `kind`, and `category`. `group_recommendations` reshapes the flat list into the 4 groups the API returns. If a category somehow had fewer than 3 candidates outside the loved set, the code returns as many as exist and never borrows from another category. With a 15 pick cap and the catalog sizes above, that path is defensive rather than expected.

## Explanations

`explain.py` is where the honesty claim is enforced, so it is worth reading closely.

`extract_reasons` builds four ranked lists for a candidate:

1. Shared themes: themes on the candidate where the profile `theme_affinity` is above 0. Ranked by `affinity * weight_in_candidate`, ties alphabetical, top 3 kept.
2. Shared tags: tags on the candidate where `tag_affinity` is above 0. Ranked by affinity, ties alphabetical, top 3 kept.
3. Close attributes: attribute keys where the candidate rating is within 0.2 of the profile mean, and the mean itself is distinctive, meaning at or below 0.35 or at or above 0.65. Closeness on a middle value says nothing, so middle means are never cited. Ranked by absolute difference, then by the attribute order in `embed.py`, top 2 kept.
4. Anchors: loved items that share the top shared theme. If there is no shared theme, loved items that share the top shared tag. If neither, all loved items. Ranked by cosine to the candidate, ties by pick order, top 2 kept. The first anchor's title fills the anchor slot in the sentence.

`explain` then picks a template by the strongest available reason:

- T1, theme led, strict: the top shared theme is primary (weight 1.0) in both the candidate and the anchor. "Because you love {anchor} and its take on {theme}, this pick follows the same thread: {theme} at its center."
- T2, theme led, softer: a shared theme exists but the strict condition fails. "Your picks keep returning to {theme} (think of {anchor}). {candidate} lives there too, by way of {tag}."
- T3, tag led: no shared theme, at least 2 shared tags. "You reach for {tag} work like {anchor}. {candidate} has that same quality, plus {second tag}."
- T4, attribute clause, appended when a close attribute exists: "It also matches your pace: {phrase}." if the attribute is pace, otherwise "It also matches your register: {phrase}." The phrase comes from `ATTRIBUTE_PHRASES` keyed by attribute and by whether the profile mean is high (at or above 0.5) or low. The pace versus register wording split is by attribute key in code, not a stylistic choice at render time.
- T5, stretch framing: for a non-weak stretch pick, "A deeper cut in the same direction: " is prepended and the main sentence's first letter is lowercased.

Weak path: if there is no shared theme and fewer than 2 shared tags, the code takes a separate branch. With exactly 1 shared tag it still builds a T3 shaped sentence, using the candidate's first theme name as the second quality, and it marks the result weak only when there is also no close attribute (a close attribute clause is then appended as usual). With nothing shared at all, the result is marked weak and the text is the fallback sentence naming the category and admitting it shares no single theme with the picks, and the attribute clause is suppressed. The UI renders weak explanations without reason chips. Fixture tests fail if any fixture recommendation comes out weak, so in the tested region of the catalog this path should not occur. It exists so a thin match is labelled thin instead of dressed up.

The return value is `{"text": ..., "reasons": {"themes": [...], "tags": [...], "attributes": [...], "anchors": [...]}, "weak": bool}`. The browser shows `text` as the curator note and renders `reasons` as chips, so the evidence sits next to the sentence.

LLM polish: `polish(text, reasons)` in `explain.py` is the only place a language model could touch output, behind the `PALATE_ENABLE_LLM_POLISH` environment variable. In the current code it is a stub: off, or on without `PALATE_LLM_API_KEY`, or on with a key, it returns the input unchanged, because no provider call is wired in. The surrounding machinery is real, though. `explain` calls polish only when the variable is `"1"`, and passes the result through `_polish_guard`: the polished text must be non-empty, must still contain every title that appeared in the template text, and must not drop any display phrase that appeared in it. Any failure, including an exception, falls back to the template text. The server also prints one line at startup if polish is enabled with no key set. Tests and the demo run with polish off, and no test needs the network.

## The taste card

`build_card` in `palate/card.py` is a pure function of the profile, plus two optional inputs the server supplies: `titles` (loved titles in pick order, for the summary) and `loved_items` (for the fingerprint adjustment below). It returns `fingerprint`, `archetype`, `signals`, and `pick_summary`. The server adds `share_path`.

Fingerprint: 8 scores, integers from 0 to 100, in a fixed display order that is not the embedding attribute order: Intensity, Warmth, Complexity, Nostalgia, Darkness, Playfulness, Intimacy, Pace. Each entry also carries a low label and a high label (for example Pace: "Unhurried" and "Propulsive").

```
base = attribute_means[k]
adjustment = +0.05 per loved item where k is in that item's top 2 attributes and the rating is at or above 0.5
             -0.05 per loved item where k is in that item's bottom 2 attributes and the rating is at or below 0.3
score = round(100 * clamp(base + clamp(adjustment, -0.10, +0.10), 0.0, 1.0))
```

Attribute ranking for top 2 and bottom 2 sorts by rating descending, ties by the attribute order in `embed.py`. One detail to know when calling the library directly: if `loved_items` is omitted, the adjustment is zero and the score is just the rounded mean. The HTTP path always passes loved items, so cards served by the app include the adjustment. Some unit tests call `build_card` without loved items on purpose and test the mean only path.

Archetype: `assign_archetype` checks 8 rules in a fixed order against the integer fingerprint scores, first match wins, with `The Eclectic` as the fallback. Order is part of the behavior: a profile can satisfy several rules, and the earliest one names it.

| Order | Archetype | Condition on fingerprint scores |
|---|---|---|
| 1 | The Slow Burner | Pace at or below 35, Complexity at or above 55, Intensity at or below 55 |
| 2 | The Dark Cartographer | Darkness at or above 65, Complexity at or above 55 |
| 3 | The Warm Realist | Warmth at or above 65, Intimacy at or above 55, Darkness at or below 55 |
| 4 | The Playful Maximalist | Playfulness at or above 60, Intensity at or above 55 |
| 5 | The Nostalgic Romantic | Nostalgia at or above 60, Warmth at or above 50 |
| 6 | The Cerebral Minimalist | Complexity at or above 60, Playfulness at or below 40, Intimacy at or above 45 |
| 7 | The Restless Explorer | Pace at or above 60, Nostalgia at or below 45, and picks span at least 3 categories |
| 8 | The Tender Observer | Warmth at or above 50, Intimacy at or above 60 |
| 9 | The Eclectic | No rule above matched |

Each archetype has fixed copy in the `ARCHETYPES` dict: a name, a one sentence tagline, and a two sentence description. Rule 7 is the only one that looks outside the fingerprint, at `category_counts` in the profile.

Top signals: the card's evidence list, always 6 entries in this order: top 3 themes by affinity, top 2 tags by affinity (both with alphabetical tie breaks, labels via `DISPLAY_NAMES`, scores rounded to 4 places), then one category signal of the form "Rooted in {category}" for the most picked category, ties broken by the fixed category order, with the pick count as its score.

## HTTP API and a full run

All API responses are JSON. Errors have the shape `{"error": {"code": ..., "message": ...}}`. Any other `/api/` path returns 404 with code `not_found`.

| Route | Input | Output |
|---|---|---|
| `GET /api/catalog` | Optional `category`, `q` (case insensitive substring over title, creator, description), `limit` (1 to 200, default 200) | `{"items": [...], "count": n}` ordered by category in fixed order, then title ascending. Items carry no embedding field. |
| `GET /api/catalog/{id}` | Item id in the path | `{"item": ...}`, or 404 `unknown_item` |
| `POST /api/profile` | `{"picks": [ids]}` | The profile without `vector`: pick ids, count, category counts, affinities and attribute means rounded to 4 places. Clients never receive the 80 floats. |
| `POST /api/recommendations` | `{"picks": [ids]}` | `{"recommendations": [4 groups in fixed category order, each with 3 picks]}`. Each pick has the full item, score, kind, and explanation. |
| `POST /api/card` | `{"picks": [ids]}` | The card object plus `share_path`, of the form `/card.html?p=id,id,...` in pick order. |

The POST routes rebuild the profile from pick ids on the server every time. They do not accept a client supplied profile object. That is a trust choice: a client that could post its own affinities could forge a card.

A full run, step by step:

1. Startup: `server.py` loads the catalog through the lazy global store. Validation runs, 128 vectors are computed and cached. If the catalog fails schema validation, the server does not start.
2. Page load: the browser fetches `GET /api/catalog` once, assigns exhibit numbers in the returned order (full catalog order, never renumbered when a filter is active, a number is an identity), and renders the grid. Search and category filters run locally over the already loaded list.
3. Picking: clicking Love it toggles an id in the client `picks` array, capped at 15 in the UI. Progress, counts, and the cross category nudge ("Your profile gets sharper when it crosses categories", shown when 2 or more picks sit in a single category) are all client side display.
4. Build: at 5 or more picks, "Read my palate" posts the ids to `/api/profile`, then to `/api/recommendations` with the same ids. The server rebuilds the profile each time, scores, selects, explains, and returns groups. The browser stores picks, profile, and recommendations in local storage and renders the recommendations view: numbered rows grouped by category, each with the curator note and reason chips, stretch picks badged "Deeper cut".
5. Card: "See your taste card" posts the ids to `/api/card`. The server builds the card, adds `share_path`, and the browser renders the card and fills the share field with the full URL. Copy link uses the clipboard with a select and copy fallback. Print uses the print stylesheet in `styles.css`, which shows only the card.
6. Share: a visitor opening `/card.html?p=...` triggers `card.js`, which splits the parameter, posts to `/api/card`, and renders the identical card. No account, no lookup, no stored state on the server.

## State

There is almost none, and what exists is easy to point at.

- Server memory: one `CatalogStore` per process, holding the item list, an id index, and the precomputed vectors. Read only after startup. Restarting the server loses nothing, because the catalog is rebuilt from the same JSON.
- Browser local storage: `palate.picks`, `palate.profile`, and `palate.recs`, written after a successful build in `app.js`. On load, saved picks are restored (filtered to ids that still exist) and a welcome back line is shown. Start again clears all three keys. The standalone card page writes nothing.
- The share link: pick ids joined with commas in the `p` parameter. That is the entire portable state of a card. The card page itself shows the privacy note that follows from this: the link contains only the titles picked, and anyone with the link sees the same card.
- No cookies, no sessions, no user records, no files written at runtime.

## Tests and what they establish

Run them with `python3 -m unittest discover tests` (41 tests) and `python3 scripts/validate_catalog.py`. `bash demo.sh` runs both plus the fixture printout.

The suite is property based, not snapshot based. It does not store expected recommendation lists. It asserts behavior that should hold for any valid profile, plus specific expectations for the four fixtures. Files:

- `tests/test_embed.py`: vector length is 80, norm is 1, embedding the same item 50 times gives the same vector, block positions land where the spec says, a primary theme outweighs a secondary one in its dimension, cosine properties including a hand computed value for a pair sharing only block C, and unknown vocabulary rejected by validation.
- `tests/test_catalog.py`: the catalog has 128 items, all coverage rules pass, search is case insensitive.
- `tests/test_profile.py`: the centroid, balancing, shrinkage, and attribute means are recomputed from the formulas inline in the test and compared to `build_profile` to 1e-9. Category balancing is checked with exact weights (a tag on 3 of 4 movie picks has affinity 1.5, a tag unique to a single book pick has affinity 1.0). A larger pick set from the same cluster sits farther from the neutral prior than a smaller one. Limits, unknown ids, and deduping are checked.
- `tests/test_recommend.py`: the core eval. For each fixture: no loved item is recommended, exactly 3 picks per category, the diversity property above, exactly one stretch pick per category and it is last, determinism across two runs, and the explanation integrity test: for every fixture recommendation, every cited theme is on the candidate and has positive profile affinity, every cited tag likewise, every anchor is a real pick, the anchor title appears word for word in the text, and the top reason's display phrase appears in the text. No fixture explanation may be weak. Fixture specific tests then check shape: F1 gets pace at or below 40 and complexity at or above 55 on its fingerprint and lands on The Slow Burner or The Cerebral Minimalist, F2 gets warmth at or above 60 and darkness at or below 40 with no dark safe picks, F3 gets darkness at or above 60 and no safe pick tagged comfort, F4 gets playfulness and nostalgia at or above 55 and at least 2 of its 4 stretch picks at popularity at or below 0.4.
- `tests/test_card.py`: fingerprint order, range, and integer type, each archetype rule fired by a constructed score dict, the Slow Burner pace boundary (35 matches, 36 does not), the Restless Explorer category condition, copy present for all 9 archetypes, signal shape (theme, theme, theme, tag, tag, category), and card determinism.
- `tests/test_api.py`: handler functions called directly. Catalog returns 128, search is case insensitive, a bad limit is a 400, the profile response omits `vector`, each error case returns its code, recommendations come back as 4 ordered groups of 3 with explanations, and the card share path matches the expected string exactly.
- `tests/test_vocab_sync.py`: the slug set in `web/vocab-display.js` equals the key set of `DISPLAY_NAMES` in Python. This is the one mechanical guard on the duplicated vocabulary.

The four fixtures in `tests/fixtures.py` are hand picked profiles with a stated character: F1 The Slow Sci-Fi Thinker (6 picks, movies and books), F2 The Warm Comfort Seeker (7 picks, all 4 categories), F3 The Dark Intense (6 picks, movies and albums), F4 The Playful Nostalgic (8 picks, all 4 categories). They were chosen after the catalog was curated, to sit in different regions of the taste space.

Limits of this eval, stated plainly: four profiles is a small, judgment based sample. The tests catch incoherence: invented reasons, loved items leaking into recommendations, duplicate heavy rows, a fingerprint that contradicts the picks that produced it. They do not prove the recommendations are good for real users, they do not compare against another recommender, and they do not test the browser rendering beyond the vocab sync check. The catalog validation proves the catalog spans the space, not that any single rating in it is right.

## Running it

Requirements: Python 3.10 or newer, nothing else. No pip install, no build step, no API key.

```bash
python3 server.py
```

Then open http://127.0.0.1:8000. Set `PORT` to change the port, for example `PORT=8123 python3 server.py`. The server binds `127.0.0.1` only.

Other entry points:

```bash
bash demo.sh                    # validate, test, print fixture F1 end to end
bash demo.sh --serve            # the same, then start the server
python3 -m unittest discover tests
python3 scripts/validate_catalog.py
python3 scripts/demo_fixture.py
```

## Extending it

Where each kind of change plugs in, and what else it drags with it:

- Add a catalog item: append an object to `data/catalog.json` following the schema above, then run `python3 scripts/validate_catalog.py` and the test suite. Counts are exact (36, 32, 32, 28), so adding an item without removing one in the same category fails C1 on purpose. Attribute ratings are the real work: rate against the category's existing extremes, not in isolation.
- Add a tag or theme: edit `TAGS` or `THEMES` in `palate/embed.py` (this changes the dimension layout and the total count), add a `DISPLAY_NAMES` entry in `palate/vocab.py` and the matching entry in `web/vocab-display.js`, use it on at least 3 items across the coverage rules, and update the counts in this document, the README, and PLAN.md. The vocab sync test catches a missed JavaScript entry. Treat this as a breaking change to the vector space: profiles and cards computed before and after are not comparable.
- Tune behavior: the constants live where they are used. Block weights in `embed.py` (`BLOCK_WEIGHTS`), shrinkage strength in `profile.py` (the `+ 3` in `alpha = n / (n + 3)`), MMR balance and the stretch bonus in `recommend.py` (0.75, 0.25, 0.08), the safe popularity floor in `recommend.py` (0.5), close attribute thresholds in `explain.py` (0.2 closeness, 0.35 and 0.65 distinctiveness), fingerprint adjustment size and clamp in `card.py` (0.05, 0.10). Changing any of them changes recommendations or cards for the same picks. The property tests should still pass; the fixture shape tests are the ones that will push back, and that pushback is the signal to look at.
- Add an archetype: add copy to `ARCHETYPES` in `card.py` and a rule in `assign_archetype`, placed deliberately in the order, since earlier rules win. Add a case to `tests/test_card.py`. The count of archetypes appears in the README, so update it there too.
- Change explanation wording: templates are string construction in `explain()` in `explain.py`, phrases in `palate/vocab.py`. Keep the invariant the integrity test checks: the anchor title and the top reason phrase must appear in the text exactly. Any template that paraphrases its own evidence will fail that test, correctly.
- Swap the embedding: `embed_item(item) -> list of floats` in `embed.py` is the seam. A different embedder behind that signature, plus a matching change to `cosine` use if vectors stop being unit length, leaves profile, recommend, explain, and card untouched, as long as explanations can still name shared themes and tags from the item data. A learned embedder over free text would break the interpretability property unless the reason extraction stays grounded in the structured fields, which is why the plan keeps it out of scope.
- Wire a real LLM polish call: implement the provider request inside `polish()` in `explain.py` using only the standard library, keep the guard and the fallback exactly as they are, and keep tests running with the variable off. Do not move the hook: scoring and card code have no polish path by design.
- Add an API route: add a `handle_*` function in `server.py` that takes the store and returns (status, payload), wire it in `Handler.do_GET` or `do_POST`, and add a direct handler test in `tests/test_api.py`. Keep business logic in the package; the handler should only parse, call, and shape the response, the way `handle_card` adds `share_path` and `handle_profile` strips `vector`.
- Add a category: this is the widest change. It touches `CATEGORIES` and `PREFIX` and `EXPECTED_COUNTS` in `catalog.py`, `category_counts` initialization in `profile.py`, the fixed category order used in `recommend.py` and `card.py`, labels and colors in the web code and DESIGN.md, and the catalog itself. Nothing in the embedding blocks on category, so the vector space survives it.

## Limitations and tradeoffs, collected

- The catalog is finite and single curator. A taste outside its 128 items gets the closest available shape, not a true match, and the attribute ratings are judgments another curator would make differently.
- Cosine over hand built attributes captures stated similarity: shared themes, tags, moods, forms, era, setting. It cannot capture quality, a specific performance or production chemistry, or why someone loves a flawed thing. Explanations only ever claim the shape basis.
- Restaurants stand for a kind of meal and room. There are no maps, hours, distances, or booking links, by design.
- The constants (block weights, 0.75 and 0.25, 0.08, the shrinkage `+ 3`, fingerprint 0.05 steps) are reasoned defaults chosen so behavior is easy to predict and explain. With no usage data, tuning them against anything would be theatre.
- The eval is 4 fixture profiles plus property tests. It is a coherence check appropriate for a portfolio piece, not a benchmark.
- The two hand synced copies (card markup in two JS files, display vocabulary in Python and JS) are a standing maintenance cost accepted in exchange for zero build tooling. One of the two is test guarded, the other is not.
- The server is the standard library threading HTTP server, bound to localhost, with no authentication and no persistence. That fits a local demo. It is not a deployment shape for hosting other people's profiles, and nothing in the code pretends otherwise.
- Polish is a guarded stub. The contract around it (env vars, guard, fallback) is implemented and the provider call is not. Turning the variable on today changes nothing in the output.

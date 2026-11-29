# Palate: Plan

A taste engine that turns a short list of loved movies, albums, books, and restaurants into an embedding based taste profile, specific recommendations with honest explanations, and a shareable taste card.

This plan is the complete build specification. A builder following it literally should not need to invent architecture, data shapes, formulas, file names, or copy. Where a choice is left open, the plan says so explicitly.

No code is in scope for this document. The deliverable of this plan is the plan itself.

---

## 1. Overview, Goals, Non-Goals

### 1.1 Overview

Palate works in three steps:

1. Pick: the user names things they love from a curated catalog. Categories are movies, albums, books, and restaurants. Search and browse are both supported. The user picks 5 to 15 items.
2. Recommend: Palate builds a taste profile from those picks using a deterministic embedding computed from structured attributes. It returns 12 recommendations, 3 per category, each with an explanation derived only from attributes actually shared between the recommendation and the loved items.
3. Share: Palate renders a taste card from the profile. The card shows a taste fingerprint (8 dimension scores), an archetype name, and top taste signals. The card is a rendered view of the profile JSON, so it can be linked, copied, and printed.

Palate is the product form of the vecsmith lineage. vecsmith built a vector search engine from scratch, with a deterministic hashed TF-IDF embedder and no dependencies. Palate reuses that spirit in a consumer product: a deterministic, interpretable embedding built by hand from structured attributes, brute force cosine search over a small catalog, and explanations that can be traced back to exact vector dimensions. There is no hidden model and no popularity ranking dressed up as taste.

Tone of the product: smart, warm, and personal. Copy should sound like a knowledgeable friend who listened carefully, not like a store. Avoid hype words (amazing, perfect, ultimate) in generated explanations. Prefer specific nouns (grief, memory, a slow second act) over adjectives.

### 1.2 Goals

- G1. One command local run. From a clean checkout, one documented command starts the server and the app works in a browser at a local address. No install step, no build step, no API key.
- G2. Deterministic and offline. Same picks always produce the same profile, the same recommendations in the same order, and the same card. The core engine makes zero network calls and downloads nothing at build time or run time.
- G3. Interpretable embeddings. Every dimension of the item vector has a named meaning (a tag, a theme, a continuous attribute, an era, or a setting). An explanation can point to the exact dimensions that drove a recommendation.
- G4. Specific explanations. Every recommendation explanation names at least one shared theme or tag and at least one loved item by title. Generic filler that could apply to any pick is a defect, and tests enforce this (see Section 11).
- G5. A catalog that feels real. 128 curated items across 4 categories, each with a hand written description, tags, themes, and attributes. Coverage rules in Section 3.5 ensure the catalog can express different tastes, not just one taste repeated.
- G6. A taste card worth sharing. Fingerprint, archetype, and top signals computed by stated rules from the profile, rendered as a clean card view with a copyable link and a print stylesheet.
- G7. Repo grade finish. README with run instructions, tests that pass offline, and a file layout where each file has one job (Section 12).

### 1.3 Non-Goals

- N1. No accounts, login, passwords, or server side persistence of user profiles. A profile lives in browser local storage and in the share link encoding (Section 7.5).
- N2. No real time external catalogs. No movie, music, book, or restaurant APIs in the core. The catalog is a local data file, curated by hand.
- N3. No collaborative filtering. There are no other users, no ratings database, and no popularity based personalization. Popularity is a single curated field used only for the safety versus stretch balance (Section 5.4).
- N4. No neural embeddings and no model downloads. A learned embedder is explicitly out of scope; the seam for one is the embedding function signature only (Section 8).
- N5. No payments, no ordering, no reservation or ticket links, no affiliate links.
- N6. No mobile native app. The web app is responsive down to a 360 px wide viewport, and that is sufficient.
- N7. Restaurants are taste objects, not a local search product. No maps, no hours, no distance, no "near me". A restaurant entry stands for a kind of meal and room, not a recommendation to travel to it.
- N8. No social features: no comments, no follows, no public profile pages hosted by the server beyond the card view rendered from a link the user shares.

---

## 2. Architecture

### 2.1 Text Diagram

```
  Browser (web app, vanilla JS, no build step)
  +-------------------------------------------------------------+
  |  Pick view        Recs view         Card view               |
  |  app.js           app.js            card.js                 |
  |  state: picks[] -> profile JSON -> recs JSON -> card JSON   |
  +------------------------------+------------------------------+
                                 |  HTTP, JSON
                                 v
  Web server (Python 3 stdlib http.server, server.py)
  +-------------------------------------------------------------+
  |  Static file serving: /, /styles.css, /app.js, /card.js     |
  |  API routes: /api/catalog, /api/profile,                    |
  |              /api/recommendations, /api/card                |
  +--+-----------+-----------+-----------+-----------+----------+
     |           |           |           |           |
     v           v           v           v           v
  Catalog    Embedding   Taste      Recommender  Explanation   Taste Card
  Store      Engine      Profiler                Generator     Builder
  catalog.py embed.py    profile.py recommend.py explain.py    card.py
     |           |           |           |           |
     +-----------+-----------+-----------+-----------+
                                 |
                                 v
                    data/catalog.json (128 items)
                    embeddings computed at startup,
                    held in memory, never written to disk
```

Request flow for the main path:

1. Browser loads the catalog once via `GET /api/catalog` and renders the Pick view.
2. User picks items. On "Build my taste profile", browser sends `POST /api/profile` with the pick ids.
3. Server: Catalog Store looks up items, Embedding Engine supplies their vectors, Taste Profiler returns a profile object.
4. Browser sends the profile (or the pick ids, see Section 9.3) to `POST /api/recommendations`.
5. Server: Recommender scores every non-loved catalog item, Explanation Generator attaches reasons and a sentence to each pick, Taste Card Builder is not involved in this route.
6. Browser sends the profile to `POST /api/card`. Server returns card JSON. Browser renders the Card view and the standalone card page from that same JSON.

All computation is in memory. The server holds exactly one piece of loaded state: the parsed catalog with precomputed unit vectors, computed once at startup by the Embedding Engine.

### 2.2 Components and Responsibilities

| Component | File | Owns | Must not do |
|---|---|---|---|
| Catalog Store | `palate/catalog.py` | Load and validate `data/catalog.json` at startup. Index items by id. Provide `get(item_id)`, `all_items()`, `by_category(category)`, and `search(query, category)`. Validation failures raise `CatalogError` with the item id and field name in the message, and the server refuses to start. | Compute embeddings. Rank anything. |
| Embedding Engine | `palate/embed.py` | The vector space definition (Section 3.4): dimension lists, block weights, `embed_item(item) -> list[float]` of length 80, L2 normalized, and `cosine(a, b) -> float`. Pure functions, no I/O, no randomness, no time. | Know about users or profiles. Read files. |
| Taste Profiler | `palate/profile.py` | `build_profile(items, picks) -> profile dict` implementing Section 4: weighted centroid, category balancing, shrinkage for small pick counts, tag affinity, theme affinity, fingerprint raw attribute means. | Select recommendations. Generate sentences. |
| Recommender | `palate/recommend.py` | `recommend(profile, catalog, per_category=3) -> list[rec]` implementing Section 5: cosine scoring, maximal marginal relevance diversity penalty, safety versus stretch split, exclusion of loved items. Returns recs with scores and shared attribute data, but no sentences. | Generate explanation text. Assign archetypes. |
| Explanation Generator | `palate/explain.py` | `explain(rec, profile, loved_items) -> explanation dict` implementing Section 6: ranked reason extraction and sentence templates. Optional LLM polish hook behind an env var (Section 8) lives here and nowhere else. | Change scores or ordering. Invent attributes not in the data. |
| Taste Card Builder | `palate/card.py` | `build_card(profile) -> card dict` implementing Section 7: fingerprint scores, archetype assignment by ordered rules, top signals. Pure function of the profile dict. | Call the recommender. Read the catalog directly (it receives theme and tag names via the profile). |
| Web Server | `server.py` | HTTP routing, JSON parsing and error responses, static file serving, content types, startup catalog load. Uses only `http.server`, `json`, `urllib.parse`, and the `palate` package. Binds `127.0.0.1`, port from env var `PORT` with default `8000`. | Contain recommendation math. Business logic belongs in the package modules, so tests never need HTTP. |
| Web App | `web/` (HTML, CSS, JS) | Three views (Pick, Recommendations, Card), components in Section 10, local storage of picks and profile, share link encoding and decoding, print view. Vanilla JS, no framework, no bundler. | Reimplement scoring. The browser displays what the API returns; it may sort or filter for display only. |

Design rule that resolves disputes: if a number influences which items are recommended or what the card says, that number is computed in the Python package, never in JavaScript.

---

## 3. Catalog Design

### 3.1 Categories

Exactly four categories, with these exact string values everywhere (data, API, UI):

- `movies`
- `albums`
- `books`
- `restaurants`

No subcategories in v1. Variety inside a category comes from tags, themes, era, and setting.

### 3.2 Per-Item Schema

The catalog is a single JSON file, `data/catalog.json`, containing one object: `{"items": [ ... ]}`. Each item has exactly these fields:

| Field | Type | Rules |
|---|---|---|
| `id` | string | Unique. Format: category prefix plus hyphen plus slug. Prefixes: `mov`, `alb`, `bok`, `res`. Example form: `mov-` followed by a short lowercase slug of the title. Lowercase letters, digits, hyphens only. |
| `title` | string | Real title or restaurant name. Non-empty. |
| `creator` | string | Meaning depends on category: movies, the director; albums, the artist or band; books, the author; restaurants, chef name if well known, otherwise neighborhood and city in the form "Neighborhood, City". Non-empty. |
| `year` | integer or null | Release or publication year. For restaurants, the opening year if known, otherwise null. Range check when present: 1900 to 2026. |
| `category` | string | One of the four values in Section 3.1. Must match the id prefix. |
| `description` | string | Hand written, 1 to 2 sentences, 20 to 45 words. Describes what the work or place is actually like (pace, mood, concerns), not a plot summary and not marketing copy. No hype words: amazing, perfect, ultimate, iconic. |
| `tags` | array of string | 3 to 5 entries, each from the tag vocabulary in Section 3.4. No duplicates. |
| `themes` | array of object | 1 to 3 entries. Each entry: `{"name": <theme from Section 3.4>, "weight": 1.0 or 0.6}`. Exactly one entry has weight 1.0 (the primary theme). Others have 0.6. |
| `attributes` | object | Exactly the 8 keys of Section 3.3, each a number from 0.0 to 1.0 inclusive, in steps of 0.1. |
| `era` | string | One of the 6 era values in Section 3.4. For restaurants, the era the room and menu evoke, not the opening year. |
| `setting` | array of string | 1 to 2 entries from the setting vocabulary in Section 3.4. For albums, the world the record evokes (a judgment call by the curator, applied consistently). |
| `popularity` | number | 0.0 to 1.0, steps of 0.1. Curator judgment of how canonical or widely known the item is: 0.9 or 1.0 means broadly canonical, 0.5 means known to enthusiasts, 0.2 means a deep cut. Used only in Section 5.4. |

The `embedding` is not stored in the file. It is computed at startup by `embed_item(item)` and held in memory. Rationale: a stored vector can drift from the data when a curator edits tags; a computed vector cannot. Startup cost for 128 items at 80 dimensions is negligible.

### 3.3 Continuous Attributes (the 8 keys of `attributes`)

Each attribute is a curator rating, 0.0 (least) to 1.0 (most):

- `intensity`: how demanding or high stakes it feels. A quiet chamber record is low; a relentless thriller is high.
- `warmth`: emotional warmth and generosity of feeling. Low is detached or chilly; high is openly tender.
- `complexity`: structural and thematic density. Low is direct and simple in form; high is layered and asks for attention.
- `darkness`: how much it dwells on loss, dread, cruelty, or bleak outcomes.
- `playfulness`: wit, lightness, and formal play. Low is solemn; high is mischievous or exuberant.
- `nostalgia`: how strongly it evokes or trades on the past.
- `pace`: perceived speed. 0.0 is very slow and lingering; 1.0 is fast and propulsive. For restaurants, pace of a meal there.
- `intimacy`: scale of address. 0.0 is epic and public; 1.0 is close, small, and personal. A solo acoustic record is high; a stadium spectacle is low.

Curator calibration rule: within each category, the curator first rates the 3 most extreme items on each attribute, then rates the rest against those anchors. This keeps 0.8 meaning roughly the same thing across the file.

### 3.4 Vector Space (Embedding Design, Concrete)

Total dimensionality: **D = 80**, in four blocks. Dimension order is fixed and is defined by three ordered lists in `palate/embed.py` named `TAGS`, `THEMES`, and the block definitions below. The lists in this section are the lists to implement, in this order.

Block A, tags, dimensions 0 to 35 (36 dimensions), in this order:
`slow-burn`, `high-concept`, `character-driven`, `plot-twist`, `atmospheric`, `minimalist`, `maximalist`, `nostalgic`, `futuristic`, `historical`, `intimate`, `epic-scale`, `ensemble`, `solo-journey`, `nonlinear`, `dialogue-heavy`, `visual-first`, `lyrical`, `raw`, `polished`, `experimental`, `classic-form`, `comfort`, `challenging`, `humorous`, `melancholic`, `hopeful`, `bleak`, `romantic`, `political`, `philosophical`, `personal`, `communal`, `sensory`, `cerebral`, `handmade`.

Block B, themes, dimensions 36 to 59 (24 dimensions), in this order:
`father-son`, `mother-daughter`, `family-bonds`, `grief-and-loss`, `coming-of-age`, `identity`, `memory`, `time`, `mortality`, `love-and-longing`, `friendship`, `ambition`, `power`, `freedom`, `belonging`, `exile`, `redemption`, `survival`, `creativity`, `faith`, `technology-and-humanity`, `nature`, `city-life`, `food-as-love`.

Block C, continuous attributes, dimensions 60 to 67 (8 dimensions), in this order:
`intensity`, `warmth`, `complexity`, `darkness`, `playfulness`, `nostalgia`, `pace`, `intimacy`. These are exactly the `attributes` keys of Section 3.3, in that order.

Block D, era, dimensions 68 to 73 (6 dimensions), in this order:
`era-pre70`, `era-70s-80s`, `era-90s`, `era-2000s`, `era-2010s`, `era-2020s`. Mapping from the item `era` field: the field stores one of these exact strings, so mapping is a direct index lookup.

Block E, setting, dimensions 74 to 79 (6 dimensions), in this order:
`setting-urban`, `setting-rural`, `setting-coastal`, `setting-domestic`, `setting-wilderness`, `setting-otherworld`. The item `setting` field stores the short forms `urban`, `rural`, `coastal`, `domestic`, `wilderness`, `otherworld`; the dimension name adds the `setting-` prefix.

Note on the count: blocks are 36 + 24 + 8 + 6 + 6 = 80 dimensions, indices 0 to 79.

How an item maps to a raw vector `r` (before weighting and normalization):

- Block A: `r[d] = 1.0` if the tag is in `item.tags`, else `0.0`.
- Block B: `r[d] = theme weight` (1.0 for the primary theme, 0.6 for a secondary theme) if the theme is listed, else `0.0`.
- Block C: `r[d] = item.attributes[key]`, a value in 0.0 to 1.0.
- Block D: `r[d] = 1.0` for the item era, else `0.0`.
- Block E: `r[d] = 1.0` if the setting is the first entry of `item.setting`, `0.7` if it is the second entry, else `0.0`.

Block weights, applied multiplicatively to the raw vector to form the weighted vector `w`:

- Block A (tags): 1.0
- Block B (themes): 1.4 (themes carry the most taste signal for explanations, so they weigh most)
- Block C (attributes): 0.8
- Block D (era): 0.5
- Block E (setting): 0.5

Normalization: the item embedding is `v = w / ||w||_2` (L2 norm). Every stored in-memory vector has unit length, so cosine similarity is a plain dot product. `embed_item` must assert the norm is above 0 (it always is, since Block C values and one era dimension are present) and must return a list of exactly 80 floats.

Determinism: the mapping uses only the item fields and the fixed lists above. No hashing is needed because the vocabularies are closed and small. This is a deliberate narrowing of the vecsmith approach: vecsmith hashed open vocabulary text with MD5 because its corpus was open ended; Palate has a closed curated vocabulary, so direct dimensions are strictly better (no collisions, every dimension explainable). If a future version embeds free text descriptions, it should reuse the vecsmith hashed TF-IDF approach behind the same `embed_item` signature.

Vocabulary discipline: tags, themes, eras, and settings outside these lists are invalid data. `catalog.py` validation rejects them by name. Extending a vocabulary means editing the list in `embed.py`, the corresponding list in this plan's implementation, and re-checking the coverage rules in Section 3.5. It is a data schema change, not a curator whim.

### 3.5 Catalog Size Target and Curation Approach

Size target: **128 items**, exactly this split:

- Movies: 36
- Albums: 32
- Books: 32
- Restaurants: 28

Total: 128. This is the v1 target, not a minimum the builder may trim. A thinner catalog is the top project risk (Section 14), and 128 hand curated items is achievable because each entry is short structured data, not prose.

Curation approach (how the builder produces `data/catalog.json` by hand):

1. Write the file directly as JSON in a text editor. No scraper, no external API, no generated bulk data. Every field is a human judgment.
2. Build category by category in this order: movies, books, albums, restaurants. Within a category, start with 8 anchor items the curator knows deeply, spread across eras and moods, then fill around them.
3. Only include items the curator can describe honestly from direct knowledge. If the curator cannot rate its 8 attributes with confidence, the item does not go in. Accuracy of attributes matters more than fame of title.
4. Restaurants: choose places with a distinct point of view (a specific cuisine, room, or ritual) that are widely written about, so descriptions stay factual. The entry represents a type of experience; the description says what a meal there is like.
5. After the first full draft, run the validation script (Section 12, `scripts/validate_catalog.py`) and fix every failure before moving to the next milestone.

Coverage rules (checked by the validation script; all must pass):

- C1. Counts match the split above exactly.
- C2. Every tag in Block A is used by at least 3 items, and at least 1 item in at least 2 different categories.
- C3. Every theme in Block B is used by at least 3 items.
- C4. Every era value appears on at least 8 items. Every setting value appears on at least 8 items.
- C5. For each continuous attribute, the catalog contains at least 10 items rated 0.3 or below and at least 10 items rated 0.7 or above. (Without extremes at both ends, fingerprints collapse to the middle.)
- C6. In each category, at least 6 items have `popularity` 0.4 or below (deep cuts for stretch picks) and at least 6 have 0.8 or above (canonical anchors).
- C7. No two items in the same category share the same set of themes. (Prevents near duplicate pairs that defeat the diversity rule.)
- C8. Every item passes the schema rules of Section 3.2 (tag count, theme count, attribute steps, word count of description).

---

## 4. Taste Profile Model

### 4.1 Inputs and Output Shape

Input: an ordered list of picks. Each pick is an item id. Order is the order the user selected items. Order does not affect the profile math at all; it is recorded only for display as "your picks" and for deterministic tie breaks where Section 6 specifies pick order.

Output: a profile dict with exactly these keys:

- `pick_ids`: the input ids, in input order.
- `vector`: list of 80 floats, the profile vector (Section 4.2), L2 normalized after shrinkage.
- `tag_affinity`: object mapping tag name to affinity score (Section 4.3), only tags with score above 0.
- `theme_affinity`: object mapping theme name to affinity score (Section 4.3), only themes with score above 0.
- `attribute_means`: object with the 8 attribute keys, the weighted mean of loved item attribute values (Section 4.5).
- `category_counts`: object with the 4 category keys and integer counts of picks.
- `pick_count`: integer.

### 4.2 Weighted Centroid with Category Balancing

Let the picks be items `i = 1..n` with unit vectors `v_i`.

Step 1, category balancing weight. Let `c(i)` be the category of item i and `n_c` the number of picks in that category. The category weight for item i is:

```
cat_w(i) = 1 / sqrt(n_c)
```

Rationale: a user who picks 8 movies and 2 books has not said movies matter 4 times as much; they may just find movies easier to name. The square root dampens, without erasing, category imbalance. With equal counts per category, all weights are equal and the rule has no effect.

Step 2, base weight. Every pick has base weight 1.0. There is no rating scale in the UI (loved is loved), so weights do not encode strength.

Step 3, centroid:

```
raw_profile = sum_i ( cat_w(i) * v_i ) / sum_i ( cat_w(i) )
```

Step 4, shrinkage toward a neutral prior for small pick counts (Section 4.4), then L2 normalization to produce `vector`.

### 4.3 Tag Affinity and Theme Affinity

Affinities are interpretable counts used by explanations, signals, and the fingerprint adjustments.

For each tag t:

```
tag_affinity[t] = sum over picks i where t in tags(i) of cat_w(i)
```

For each theme h, using theme weights from the item data (1.0 primary, 0.6 secondary):

```
theme_affinity[h] = sum over picks i of cat_w(i) * theme_weight(i, h)
```

Both are plain sums, not averages, so a signal that appears in 4 picks outranks one that appears in 1. The card and explanation code rank by these values and break ties alphabetically by name, which keeps output deterministic.

### 4.4 Cold Start Handling

- Minimum picks: 5. The API rejects a profile request with fewer than 5 picks with HTTP 400 and error code `too_few_picks`. The UI disables the build button below 5 and shows the remaining count in plain words (example: "Pick 2 more to build your profile").
- Maximum picks: 15. The UI stops adding at 15 with a short note. The API rejects more than 15 with HTTP 400 and error code `too_many_picks`. The cap keeps the centroid meaningful and the pick flow short.
- Category guidance, not a hard rule: the UI nudges for at least 2 categories ("Your profile gets sharper when it crosses categories") but the API accepts 5 picks from a single category. A single category profile is valid; its recommendations in other categories lean on themes and attributes, which is the cross category behavior the product wants to show.
- Shrinkage: let `n` be the pick count and `alpha = n / (n + 3)`. The prior vector `p` is the embedding of a synthetic neutral item defined as: no tags, no themes, all 8 attributes at 0.5, era block all zeros, setting block all zeros, then passed through the same block weights (so `p` is nonzero only in Block C, each entry 0.5 times 0.8, then used unnormalized in the blend below). The blended vector is:

```
blended = alpha * raw_profile + (1 - alpha) * p_normalized_direction
```

where `p_normalized_direction` is `p` scaled so its L2 norm equals the norm of `raw_profile` before blending (this keeps the blend a direction change, not a magnitude change). Then `vector = blended / ||blended||_2`.

Effect, stated plainly for the builder: at 5 picks, alpha is 0.625, so the profile still leans noticeably toward neutral and recommendations stay broad. At 12 picks, alpha is 0.8, and at 15 it is about 0.83, so a full profile mostly speaks for itself. The prior only touches Block C directions after blending and normalization, because the prior is zero elsewhere; in practice it pulls extreme attribute positions toward the middle for small n. That is the intended behavior.

- Duplicate picks: the API deduplicates ids preserving first occurrence before any math, and `pick_count` counts the deduplicated list. Unknown ids produce HTTP 400 with error code `unknown_item` and the offending id in the message.

### 4.5 Attribute Means

For each of the 8 attribute keys k:

```
attribute_means[k] = sum_i ( cat_w(i) * attributes_i[k] ) / sum_i ( cat_w(i) )
```

Values are in 0.0 to 1.0. These means are the base of the fingerprint (Section 7.1). They are computed from the raw attribute values, not from vector dimensions, so the card can be explained without reference to block weights.

---

## 5. Recommendation Algorithm

### 5.1 Candidate Set

Candidates are all catalog items whose id is not in `pick_ids`. Exclusion of already loved items is absolute: no loved item may appear in recommendations at any score, in any category, including the stretch slot. Tests enforce this (Section 11).

Recommendations are produced per category, so a loved movie never competes with a candidate book for a slot. Each category is ranked independently by the same scoring pipeline.

### 5.2 Base Score

For candidate item j with unit vector `u_j` and profile vector `p_vec` (unit length):

```
base(j) = cosine(p_vec, u_j) = dot(p_vec, u_j)
```

Brute force over at most 128 items is the intended implementation. No index, no approximation. This is a deliberate contrast with vecsmith: at 128 items, exact search is faster to trust than an ANN index, and the plan says so in the README talking points.

### 5.3 Diversity: Maximal Marginal Relevance (MMR)

Within a category, selection is greedy. Let `S` be the items already selected in this category. For each remaining candidate j:

```
redundancy(j) = max over s in S of cosine(u_j, u_s), or 0.0 if S is empty
mmr(j) = 0.75 * base(j) - 0.25 * redundancy(j)
```

At each step, select the candidate with the highest `mmr(j)`. Tie break: higher `base(j)`, then lower `popularity` distance is not used; final tie break is item id in ascending alphabetical order. Deterministic ties matter because the demo must be reproducible.

Effect: the second and third picks in a category cannot be near duplicates of the first. With the constants above, a candidate that is a 0.95 cosine match to an already selected item loses 0.2375, which in this catalog's score range (typical base scores 0.15 to 0.65) is enough to drop it below a moderately matching but distinct item. Section 11 tests the property form of this rule: no two selected items in a category may have pairwise cosine above 0.92 unless fewer than 3 candidates exist below that threshold.

### 5.4 Novelty Versus Safety: The Stretch Slot

Each category returns 3 picks, in this composition:

- Slots 1 and 2 (safe): selected by the MMR pipeline restricted to candidates with `popularity >= 0.5`. These are the confident, recognizable recommendations.
- Slot 3 (stretch): selected by the MMR pipeline over all remaining candidates (any popularity), with the novelty adjusted score below, and excluding items already selected in slots 1 and 2.

Stretch score:

```
stretch(j) = mmr(j) + 0.08 * (1.0 - popularity(j))
```

The 0.08 bonus is small on purpose: it breaks toward the less obvious item among near equals, it does not promote a weak match merely for being obscure. The stretch pick is labeled in the API response with `"kind": "stretch"` and in the UI with a small "Deeper cut" tag. Safe picks carry `"kind": "safe"`.

Fallbacks, in order: if a category has fewer than 2 candidates with `popularity >= 0.5` outside the loved set, fill safe slots from the general pool by MMR. If a category has fewer than 3 candidates total outside the loved set (possible only if the user loved most of a category, which the 15 pick cap makes rare), return as many as exist; the UI handles a short row gracefully. Never borrow candidates from another category to fill a row.

### 5.5 Output Count and Ordering

Total recommendations: 12 (3 per category times 4 categories), subject to the fallback above.

Ordering in the response: grouped by category in the fixed order movies, albums, books, restaurants. Within a category: slot 1, slot 2, then the stretch pick last, regardless of raw scores. The UI renders in response order and does not re-sort.

Each recommendation object in the API response has: `item` (the full catalog item object), `score` (the `base` cosine, rounded to 4 decimal places for display and debugging), `kind` (`safe` or `stretch`), and `explanation` (added by the Explanation Generator, Section 6). Rounding is presentation only; all internal comparisons use full precision.

### 5.6 Worked Scoring Intuition (for the builder, not code)

A profile built from slow, warm, grief heavy picks will have high Block B weight on `grief-and-loss` and `memory` and high Block C warmth and low pace. A candidate sharing the primary theme `memory` gains about 1.4 times the profile's memory component in the dot product, which is the single largest per dimension contribution available. That is why theme matches dominate explanations (Section 6) as well as scores: the math and the story agree, by construction.

---

## 6. Explanation Generation

### 6.1 Principle

An explanation is a claim about data. Every noun phrase in an explanation sentence must come from a shared tag, a shared theme, a close attribute, or a loved item title, all extracted in Section 6.2. If the extraction finds nothing, that is a bug in scoring or data, and the generator returns a flagged fallback (Section 6.5) that tests treat as a failure in fixtures. Production copy must never fall back to generic filler such as "You might also like this popular pick" or "People with your taste enjoy this".

### 6.2 Ranked Reason Extraction

Function: `extract_reasons(candidate, profile, loved_items) -> reasons dict`. It computes four reason lists:

1. Shared themes: themes of the candidate where `theme_affinity[theme] > 0`. Each entry has `name`, `affinity` (from the profile), and `weight_in_candidate` (1.0 or 0.6). Sort by `affinity * weight_in_candidate` descending, tie break alphabetical. Keep the top 3.
2. Shared tags: tags of the candidate where `tag_affinity[tag] > 0`. Sort by affinity descending, tie break alphabetical. Keep the top 3.
3. Close attributes: attribute keys where `abs(candidate.attributes[k] - profile.attribute_means[k]) <= 0.2` and the profile mean is distinctive, meaning `attribute_means[k] <= 0.35 or attribute_means[k] >= 0.65`. Sort by absolute difference ascending, tie break by the attribute order in Section 3.3. Keep the top 2. (Closeness on a middle of the road attribute says nothing, so it is not a reason.)
4. Anchor loved items: the loved items that share the top shared theme; if no shared theme exists, the loved items that share the top shared tag; if neither exists, the loved item with the highest cosine to the candidate. Sort by that cosine descending, tie break by pick order. Keep the top 2. Their titles fill the anchor slot in templates.

Display names: themes and tags are hyphenated slugs in data. A display map in `palate/vocab.py`, named `DISPLAY_NAMES`, converts each slug used in sentences to a readable phrase. Examples of the mapping pattern: `father-son` becomes "father and son", `grief-and-loss` becomes "grief and loss", `slow-burn` becomes "slow burn", `food-as-love` becomes "food as a language of love". The builder writes one entry per tag and per theme (60 entries). A missing entry is a startup validation error in tests, not a runtime surprise. Both `explain.py` and `card.py` import this map from `vocab.py`; neither defines its own copy.

### 6.3 Sentence Templates

`explain()` builds one main sentence and one supporting clause. Templates are selected by the strongest available reason, in this priority order: shared theme first, then shared tag, then close attribute only (flagged as weak, see Section 6.5). Sentence templates, with slots in braces:

- T1 (theme led): "Because you love {anchor_title} and its take on {theme_phrase}, this pick follows the same thread: {candidate_theme_phrase} at its center."
  Use when the same theme is primary (weight 1.0) in both the candidate and at least one anchor.
- T2 (theme led, softer): "Your picks keep returning to {theme_phrase} (think of {anchor_title}). {candidate_title} lives there too, by way of {candidate_tag_phrase}."
  Use when a shared theme exists but is not primary in the candidate.
- T3 (tag led): "You reach for {tag_phrase} work like {anchor_title}. {candidate_title} has that same quality, plus {second_tag_or_theme_phrase}."
  Use when no shared theme exists but at least 2 shared tags do.
- T4 (attribute clause, appended as the supporting clause when a close attribute exists): the prefix depends on the qualifying attribute. If the attribute is `pace`, the clause is "It also matches your pace: {attribute_phrase}." For any other attribute, the clause is "It also matches your register: {attribute_phrase}."
  Where `attribute_phrase` comes from a fixed map for the qualifying attribute and the profile direction. Examples: pace low becomes "unhurried, happy to linger"; warmth high becomes "emotionally warm rather than cool or distant"; darkness high becomes "willing to sit with dark material"; complexity high becomes "dense, and rewarding of close attention"; playfulness high becomes "light on its feet"; nostalgia high becomes "steeped in the past"; intimacy high becomes "small scale and close up"; intensity high becomes "high stakes and gripping". The builder writes the full map for 8 attributes times 2 directions (high and low), 16 phrases, in `palate/vocab.py` as `ATTRIBUTE_PHRASES`.
- T5 (stretch framing, prepended for stretch picks only): "A deeper cut in the same direction: " followed by the main sentence with its first letter lowercased.

Rules for all templates: one main sentence plus at most one supporting clause. No sentence may contain a popularity claim, a rating, a review quote, or a comparison to other users. Titles are inserted exactly as stored. The output explanation object is: `{"text": <full string>, "reasons": {"themes": [...names], "tags": [...names], "attributes": [...keys], "anchors": [...item ids]}}`. The UI shows `text`; `reasons` powers the small "Why this pick" chips under the card (theme and tag display names), so the user can see the evidence, not just the sentence.

### 6.4 Two Example Explanations (expected output style)

Example 1, theme led, safe pick.

Data situation: loved items include a film whose primary theme is `father-son` and a novel whose themes include `grief-and-loss` and `memory`. The profile has top theme affinity on `father-son`. The candidate is a film whose primary theme is `father-son`, with tags including `slow-burn` and `atmospheric`, and pace close to the profile mean (low).

Expected explanation text: "Because you love [Loved Film Title] and its take on father and son, this pick follows the same thread: father and son at its center. It also matches your pace: unhurried, happy to linger."

Reasons object: themes `["father-son"]`, tags `["slow-burn"]`, attributes `["pace"]`, anchors contain the loved film id. Note what the builder should observe: every content phrase ("father and son", "slow burn" as a chip, "unhurried") traces to Sections 6.2 and 6.3 data. Nothing is invented.

Example 2, tag led with stretch framing.

Data situation: loved items include two albums tagged `nostalgic` and `lyrical`, with no theme overlap with the candidate. The candidate is a low popularity album (0.3) tagged `nostalgic` and `handmade`, theme `memory` with no profile affinity, selected in the stretch slot, and its warmth is close to a high profile warmth mean.

Expected explanation text: "A deeper cut in the same direction: you reach for nostalgic work like [Loved Album Title]. [Candidate Title] has that same quality, plus a handmade feel. It also matches your register: emotionally warm rather than cool or distant."

Reasons object: themes `[]`, tags `["nostalgic", "handmade"]` filtered to shared tags only, so in the stored reasons the tags list is `["nostalgic"]` plus any other shared tag present in the full data situation, attributes `["warmth"]`, anchors contain the loved album id. Note the T4 prefix: because the qualifying attribute is warmth, not pace, the clause uses the register prefix defined in T4. The builder should use this example to check that prefix selection is implemented by attribute key, not hardcoded.

These examples use bracketed placeholders for titles because the catalog is curated during the build (Section 3.5). During the build, the builder replaces one such example pair with real catalog titles in the test fixtures (Section 11.3) once the catalog exists, and the fixture test asserts the generated text contains the real shared theme phrase. The plan's templates and slot rules above are what get implemented; the examples are style and traceability targets.

### 6.5 Weak Explanation Fallback

If extraction returns no shared theme, fewer than 2 shared tags, and no close attribute, `explain()` still returns a sentence using template T3 with the single strongest shared tag if one exists, or, if truly nothing is shared, a sentence of the form: "This is the closest match in {category} to the overall shape of your profile, even though it shares no single theme with your picks." The explanation object then includes `"weak": true`. The recommender should make this case rare (it implies a low base score won its category). The UI renders weak explanations without chips. Fixture tests fail if any expected recommendation is weak (Section 11).

---

## 7. Taste Card

### 7.1 Fingerprint Dimensions (8)

The fingerprint is 8 scores, each an integer from 0 to 100, in this fixed order and with these exact display names:

1. Intensity
2. Warmth
3. Complexity
4. Nostalgia
5. Darkness
6. Playfulness
7. Intimacy
8. Pace

Computation for dimension k (implemented in `card.py` as `fingerprint(profile)`):

```
base = profile.attribute_means[k]
adjustment = 0.05 * (count of loved items whose top-2 attributes include k, in the high direction)
             - 0.05 * (count of loved items where k is in the bottom-2 attributes and <= 0.3)
score = round(100 * clamp(base + adjustment_clamped, 0.0, 1.0))
```

where `adjustment_clamped` clamps the total adjustment to the range minus 0.10 to plus 0.10, and `clamp` bounds the sum to 0.0 to 1.0. In plain terms: the fingerprint is mostly the mean of what the user picked, nudged slightly when picks consistently treat a dimension as a signature. The builder implements exactly this formula; the adjustment exists so two profiles with the same means but different consistency read slightly differently on the card.

Per dimension notes for display copy (short labels shown at the low and high ends of each bar in the UI):

- Intensity: low label "Gentle", high label "Gripping"
- Warmth: low label "Cool and distant", high label "Open hearted"
- Complexity: low label "Direct", high label "Layered"
- Nostalgia: low label "Present tense", high label "Steeped in the past"
- Darkness: low label "Light seeking", high label "Dark dwelling"
- Playfulness: low label "Solemn", high label "Mischievous"
- Intimacy: low label "Big canvas", high label "Close up"
- Pace: low label "Unhurried", high label "Propulsive"

### 7.2 Archetype Assignment (Rule Based)

Archetypes are assigned by ordered rules in `card.py`, function `assign_archetype(fingerprint, profile)`. Rules are evaluated top to bottom; the first matching rule wins. All comparisons use the integer fingerprint scores. `top_theme` means the highest affinity theme name in the profile (ties broken alphabetically). This ordering is part of the spec: do not reorder.

1. **The Slow Burner**: Pace <= 35 and Complexity >= 55 and Intensity <= 55. (Patient, layered, low urgency.)
2. **The Dark Cartographer**: Darkness >= 65 and Complexity >= 55. (Maps difficult territory carefully.)
3. **The Warm Realist**: Warmth >= 65 and Intimacy >= 55 and Darkness <= 55. (Tender, close, grounded.)
4. **The Playful Maximalist**: Playfulness >= 60 and Intensity >= 55. (Exuberant, big, game for anything.)
5. **The Nostalgic Romantic**: Nostalgia >= 60 and Warmth >= 50. (Lives in memory and longing.)
6. **The Cerebral Minimalist**: Complexity >= 60 and Playfulness <= 40 and Intimacy >= 45. (Spare, exact, idea driven.)
7. **The Restless Explorer**: Pace >= 60 and Nostalgia <= 45. (Forward moving, novelty seeking; also requires that picks span at least 3 categories, checked via `category_counts`; if the category condition fails, skip this rule.)
8. **The Tender Observer**: Warmth >= 50 and Intimacy >= 60. (Catch all for the warm and close profile that matched nothing above.)
9. **Fallback, The Eclectic**: no rule matched. Description copy notes the profile spans widely, which is true by construction when no rule fires.

Each archetype has fixed card copy in `card.py`, dict `ARCHETYPES`, with keys `name`, `tagline` (one sentence, warm, no hype), and `description` (2 sentences about how this taster chooses things). The builder writes copy for all 9 entries following the tone rules of Section 1.1. Example tagline pattern (for The Slow Burner): "You give things time, and they repay it." That register, specific and quiet, is the target for all 9.

### 7.3 Top Signals Extraction

Top signals are the card's evidence list. From the profile:

- Top 3 themes by `theme_affinity` (ties alphabetical), displayed via the `DISPLAY_NAMES` phrases from `palate/vocab.py`, which both `explain.py` and `card.py` import.
- Top 2 tags by `tag_affinity` (ties alphabetical).
- The single most loved category by pick count (ties broken in the fixed category order of Section 5.5), displayed as a signal of the form "Rooted in {category}".

Output: `signals` is a list of 6 objects, themes first, then tags, then the category signal, each `{"kind": "theme" or "tag" or "category", "label": <display string>, "score": <affinity value or count>}`.

### 7.4 Card Object Shape

`build_card(profile)` returns:

- `fingerprint`: list of 8 objects `{"key", "label", "score", "low_label", "high_label"}` in the order of Section 7.1.
- `archetype`: `{"name", "tagline", "description"}`.
- `signals`: as in Section 7.3.
- `pick_summary`: `{"count": n, "categories": category_counts, "titles": [loved titles in pick order]}`. Titles require catalog access, so the server enriches this field when handling the card route; `build_card` itself accepts an optional `titles` argument and defaults it to an empty list. (This is the one place the card route does enrichment, stated here so the builder does not hide catalog access inside `card.py`.)

### 7.5 Shareable Card Mechanism

- The card is a rendered view of profile JSON, not an image generated on the server. Two renderings exist: the Card view inside the app, and a standalone page at `/card.html` that reads its input and renders the identical card markup. Same CSS, same layout.
- Share link: the standalone page URL carries the pick ids, not the full profile. Format: `/card.html?p=` followed by the pick ids joined with commas, URL encoded. Pick ids are short and URL safe by construction (Section 3.2), so the link stays short. On load, `card.js` calls `POST /api/card` with those ids and renders the response. Anyone opening the link recomputes the same card, because the engine is deterministic. No server storage is involved.
- Copy link button: copies the share URL to the clipboard, with a plain text fallback (select the URL in a visible field) if clipboard access fails.
- Print: a print stylesheet (`@media print` block in `styles.css`) renders only the card, white background, fingerprint bars as bordered bars with numeric scores (color alone must not carry the score), and the share URL printed as text at the bottom. The user can save to PDF from the browser print dialog. The plan requires no server side PDF or image generation.
- Privacy note shown in small text on the card page: "This link contains only the titles you picked. Anyone with the link sees the same card." True by construction; keep the copy.

---

## 8. Mock Versus Live

Palate has no mock mode in the usual sense, because there is nothing to mock: the core engine (catalog, embeddings, profile, recommendations, template explanations, card) is the real product, fully deterministic and offline by design. Fixture data is the catalog itself.

Optional live enhancement, behind an env var:

- Env var name: **`PALATE_ENABLE_LLM_POLISH`**. Default: unset or `0` (off). When set to `1`, the Explanation Generator may pass its finished template sentence through an LLM polish step that may rephrase wording but must not add facts.
- Interface contract: polish is a function `polish(text, reasons) -> text` in `palate/explain.py`. It receives the completed template text and the reasons object, and returns a string. The recommender, profiler, and card builder have no polish hook. The API response shape is identical with polish on or off.
- Hard constraints on the polish path: (a) it is never required for any route to succeed; (b) if the polish call raises, times out after 5 seconds, or returns empty text, the template text is used unchanged; (c) after polish, a guard checks that every loved title and candidate title present in the template text still appears in the polished text, and that no theme or tag display phrase was removed; if the guard fails, the template text is used; (d) the polish implementation reads its API key from `PALATE_LLM_API_KEY` and its model name from `PALATE_LLM_MODEL`, and if the key is absent while polish is enabled, the server logs one line at startup ("LLM polish enabled but no key set; using templates") and proceeds with templates.
- The builder may implement polish as a stub that calls one provider over HTTPS using only the Python standard library (`urllib.request`), or leave polish as a documented no-op function that returns its input, provided the env var handling, the guard, and the fallback are implemented and tested. The demo and all tests run with polish off. No test may require a network call.

Everything else about live data is out of scope: there is no live catalog mode (see Non-Goal N2).

---

## 9. API Surface

All API responses are JSON with content type `application/json`. All error responses have the shape `{"error": {"code": <string>, "message": <string>}}`. The server implements exactly these routes; any other `/api/` path returns 404 with code `not_found`.

### 9.1 Catalog Browse and Search

`GET /api/catalog`

Query parameters (all optional):
- `category`: one of the 4 category values. Omit for all categories.
- `q`: case insensitive substring match over `title`, `creator`, and `description`. Matching is a plain substring test after lowercasing both sides. No tokenization, no fuzzy match.
- `limit`: integer, default 200 (the whole catalog), maximum 200. Invalid values return 400 with code `bad_request`.

Response 200: `{"items": [ <full item objects, without any embedding field> ], "count": <int>}`. Item order: by category in the fixed order of Section 5.5, then by title ascending. (Stable order makes browse feel curated and makes tests simple.)

`GET /api/catalog/{id}`

Response 200: `{"item": <full item object>}`. Unknown id: 404 with code `unknown_item`.

### 9.2 Profile Creation

`POST /api/profile`

Request body: `{"picks": ["mov-...", "alb-...", ...]}` (5 to 15 ids after deduplication).

Response 200: the profile object of Section 4.1, except `vector` is omitted from the HTTP response (clients do not need 80 floats; the server recomputes profiles from picks whenever needed, which is cheap at this scale). Response keys: `pick_ids`, `pick_count`, `category_counts`, `tag_affinity`, `theme_affinity`, `attribute_means`. Affinity values rounded to 4 decimal places in the response.

Errors: 400 `too_few_picks`, 400 `too_many_picks`, 400 `unknown_item`, 400 `bad_request` (malformed JSON or `picks` not a list of strings).

### 9.3 Recommendations

`POST /api/recommendations`

Request body: `{"picks": [...]}` with the same validation as Section 9.2. (The server rebuilds the profile internally from picks. Accepting a client supplied profile object instead would let the client forge affinities; do not add that variant.)

Response 200: `{"recommendations": [ {"category": <category>, "picks": [ <rec objects, 3 per Section 5> ]}, ... 4 groups in fixed category order ]}`. Each rec object: `{"item": <full item object>, "score": <number>, "kind": "safe" or "stretch", "explanation": {"text": <string>, "reasons": {...}, "weak": <bool, optional>}}`.

Errors: same set as Section 9.2.

### 9.4 Taste Card

`POST /api/card`

Request body: `{"picks": [...]}` with the same validation as Section 9.2.

Response 200: the card object of Section 7.4: `{"fingerprint": [...], "archetype": {...}, "signals": [...], "pick_summary": {...}, "share_path": "/card.html?p=<comma joined pick ids>"}`. The server builds `share_path` so the client never constructs it in two places; `card.js` may also construct it when starting from local storage, using the identical format.

Errors: same set as Section 9.2.

### 9.5 Static Routes

- `GET /` serves `web/index.html`.
- `GET /card.html` serves `web/card.html`.
- `GET /styles.css`, `GET /app.js`, `GET /card.js`, `GET /vocab-display.js` serve the corresponding files in `web/`. (`vocab-display.js` holds only the display strings the browser needs for chips and labels; it is written by hand to mirror the theme and tag phrases in `palate/vocab.py`. A test in Section 11 checks the two lists of slugs agree.)
- Any other path: 404 plain text.

---

## 10. Web App Structure

### 10.1 Views

The app is a single page at `/` with three views shown in sequence, plus the standalone card page. Views are sections in `index.html`, shown and hidden by `app.js`. There is no router library and no client side route beyond view switching and the card page link.

View 1, Pick (id `view-pick`):
- Headline and one line of guidance: what to do and the 5 pick minimum.
- Search input (filters the grid live by calling the same substring rule locally over the already loaded catalog; no server round trip per keystroke).
- Category filter tabs: All, Movies, Albums, Books, Restaurants.
- Item grid: cards with title, creator, year, one line of the description, and a Pick button that toggles to Picked with a check state.
- Pick tray: a sticky footer bar listing picked titles as removable chips, the count, the category nudge text of Section 4.4 when fewer than 2 categories are represented, and the "Build my taste profile" button (disabled below 5 picks, label shows how many more are needed).
- On build: calls `POST /api/profile`, then `POST /api/recommendations`, stores picks, profile, and recs in local storage under keys `palate.picks`, `palate.profile`, `palate.recs`, then shows View 2.

View 2, Recommendations (id `view-recs`):
- Short header summarizing the profile in one sentence built from the top theme and top tag display phrases (client side string assembly from profile data only, no new claims: pattern "Built from {n} picks. Strongest thread: {theme phrase}.").
- Four category rows in fixed order. Each row has 3 why-cards (component below).
- Buttons: "See my taste card" (loads card via `POST /api/card`, shows View 3) and "Start over" (clears local storage keys and returns to View 1 with picks cleared).

Why-card component (one per recommendation): title, creator and year, full description, the explanation text in a visually distinct block, reason chips (theme and tag display names from `explanation.reasons`), and a "Deeper cut" tag when `kind` is `stretch`. Weak explanations (Section 6.5) render without chips and with no special styling that calls attention to the weakness.

View 3, Card (id `view-card`):
- The taste card component (shared with the standalone page): archetype name as the headline, tagline, description, fingerprint bars (8 rows: label, bar, numeric score, low and high end labels), top signals list, and the picked titles in small text.
- Actions: Copy share link, Print or save card, Start over.
- The standalone page `card.html` renders only this component plus the privacy note of Section 7.5, loading data via `card.js` from the `p` query parameter.

### 10.2 Components and Files

- `web/index.html`: all three views, semantic HTML, labels on all inputs, buttons are real `button` elements.
- `web/card.html`: standalone card page shell.
- `web/styles.css`: all styling, including the print block. Design direction: warm off white background, one deep accent color, serif display font from the system font stack (no web font downloads, offline rule), generous spacing, cards with soft borders rather than heavy shadows. The taste card itself uses a distinct dark background treatment so it reads as an artifact, not a settings panel. No CSS framework.
- `web/app.js`: state, catalog load, search and filter, pick tray, API calls, rendering of Views 1 to 3. Plain functions, no modules beyond one script tag. Rendering by template strings plus `textContent` for any catalog or user derived text inserted into the DOM (titles and descriptions come from the local catalog file, but the habit is required: never assign catalog text via `innerHTML` without escaping; the builder implements a small `esc()` helper and uses it in templates).
- `web/card.js`: standalone page logic: parse `p`, call the card API, render the card component. The card rendering function is duplicated in `app.js` and `card.js` by copy, not by a shared module, to keep the no build, no module loader constraint simple. The two copies are small (one function, about 60 lines) and a comment at the top of each copy names the other file. This duplication is a deliberate, stated tradeoff.
- `web/vocab-display.js`: a single JS object mapping tag and theme slugs to display phrases, mirroring `palate/vocab.py`.

### 10.3 State Flow

```
  page load
    -> read local storage: palate.picks exists?
       -> yes: restore tray, enable resume button ("Continue with your {n} picks")
       -> no: empty tray
  user picks and builds
    -> POST /api/profile -> palate.profile
    -> POST /api/recommendations -> palate.recs -> View 2
  user opens card
    -> POST /api/card -> render View 3 (response not cached; the call is cheap and always fresh)
  start over
    -> remove the three local storage keys -> View 1, empty tray
  standalone card page
    -> parse p param -> POST /api/card -> render card only (no local storage writes)
```

State lives in exactly three places: the server memory catalog, the browser local storage keys above, and the share link. There is no other state. If local storage and the URL disagree, the URL wins on the card page and local storage wins on the main page; they serve different purposes (sharing versus resuming).

### 10.4 Accessibility and Basics

- All interactive elements reachable by keyboard; pick buttons announce picked state via `aria-pressed`.
- Fingerprint bars include the numeric score as text (also required for print, Section 7.5).
- Color contrast: body text at least 4.5 to 1 against its background. The builder checks the two main text colors against the two backgrounds by hand with any contrast checker during the build; no tooling dependency is added.
- The app works with JavaScript disabled only to the extent of showing a short notice; interactivity requires JS and the notice says so plainly.

---

## 11. Eval and Testing Plan

Framework: Python standard library `unittest` only. Run command: `python3 -m unittest discover tests` from the project root. All tests run offline in under 10 seconds. Test files are listed in Section 12.

### 11.1 Unit Tests: Embedding Determinism and Math

File: `tests/test_embed.py`

- `test_dimension_is_80`: `embed_item` on a fixture item returns a list of length 80.
- `test_unit_norm`: norm of the returned vector equals 1.0 within 1e-9.
- `test_determinism`: embedding the same item 50 times returns identical lists (exact equality, not approximate; the function is pure arithmetic).
- `test_block_positions`: a fixture item with a single known tag has a nonzero value at exactly that tag index before normalization expectations are applied via relative checks: the tag dimension value is greater than any other Block A dimension, and the era dimension for the item era is the maximum of Block D.
- `test_theme_weighting`: two fixture items identical except that a theme is primary in one and secondary in the other; the primary item has the larger value at that theme dimension.
- `test_cosine_properties`: cosine of a vector with itself is 1.0 within 1e-9; cosine is symmetric; cosine of two orthogonal fixture vectors (disjoint tags, themes, eras, settings, and attribute vectors constructed to be orthogonal in Block C by using zeros and ones in disjoint keys, noting era forces a shared block so the expected value is computed from the formula, not assumed to be 0) matches a hand computed expected value within 1e-9. The builder computes the expected value in the test from the block weights directly, so the test double checks the implementation against the spec, not against itself.
- `test_unknown_vocabulary_rejected`: catalog validation raises `CatalogError` for an item with a tag outside Block A.

### 11.2 Unit Tests: Profile Math

File: `tests/test_profile.py`

- `test_centroid_equal_weights`: picks all from one category produce a profile whose unshrunk centroid (recomputed in the test from the formula of Section 4.2 with alpha applied per Section 4.4) matches `build_profile` output within 1e-9.
- `test_category_balancing`: with 4 movie picks sharing a tag and 1 book pick with a different tag, the book tag affinity is larger than it would be under unweighted counting; assert the exact expected affinity values from the `1 / sqrt(n_c)` formula.
- `test_shrinkage_direction`: a 5 pick profile vector is closer (higher cosine) to the neutral prior direction than a 15 pick profile built from the same items plus 10 more items drawn from the same taste cluster. Assert the inequality, not exact values.
- `test_min_and_max_enforced`: 4 picks raise the too few error; 16 picks raise the too many error; duplicates are deduplicated before counting.
- `test_attribute_means`: means match hand computed values on a 5 item fixture within 1e-9.

### 11.3 Unit Tests: Recommendation Properties

File: `tests/test_recommend.py`

- `test_no_loved_items_recommended`: for every fixture profile in Section 11.5, no recommended id is in the pick ids.
- `test_counts_per_category`: each fixture profile yields exactly 3 picks per category (given the real catalog, where the fallback of Section 5.4 must not trigger; if it does for a fixture, the fixture or the catalog is wrong, and the test failure says which).
- `test_diversity_constraint`: within each category of each fixture result, no two picks have pairwise cosine above 0.92, unless the test can confirm fewer than 3 candidates existed below that threshold (the test computes this directly from the catalog).
- `test_stretch_slot`: exactly one pick per category has `kind` equal to `stretch`, and it is the third pick in its group.
- `test_determinism`: running recommendations twice on the same profile returns identical id lists in identical order.
- `test_explanations_reference_only_real_attributes`: for every recommended item in every fixture result, every theme name in `explanation.reasons.themes` is a theme of the candidate and has positive profile theme affinity; same check for tags; every anchor id is a pick id; the explanation text contains at least one anchor title exactly as stored, and contains the display phrase of the top reason. This is the anti generic filler test and it is the most important test in the suite.
- `test_no_weak_explanations_in_fixtures`: no fixture recommendation has `weak` set to true.

File: `tests/test_card.py`

- `test_fingerprint_range_and_order`: all 8 scores are integers from 0 to 100, in the fixed order of Section 7.1.
- `test_archetype_rules`: synthetic fingerprint inputs hit each of the 9 archetype outcomes, including the fallback; one test per rule, constructed at the rule boundary (for example Pace exactly 35 matches The Slow Burner, Pace 36 does not, given the other conditions).
- `test_signals_shape`: signals list has 6 entries in kind order theme, theme, theme, tag, tag, category (or fewer themes or tags only if the profile genuinely has fewer positive affinities, which fixture profiles must not).
- `test_card_determinism`: same profile, same card, exact dict equality across two calls.

File: `tests/test_api.py`

- Starts the server on an ephemeral port in a thread (stdlib only), or calls the route handler functions directly if the builder structures `server.py` with a testable handler. Either approach is acceptable; the plan prefers direct handler calls to keep tests fast and port free.
- Cases: catalog list returns 128 items; catalog search substring works case insensitively; profile happy path; each error code of Section 9; card response contains `share_path` in the exact format of Section 7.4.

File: `tests/test_vocab_sync.py`

- Parses `web/vocab-display.js` (a simple structured object the test can extract with a regular expression over slug keys) and asserts its slug set equals the slug set in `palate/vocab.py`.

### 11.4 Catalog Validation as a Test Gate

`scripts/validate_catalog.py` implements the schema rules of Section 3.2 and the coverage rules C1 to C8 of Section 3.5, prints one line per failure with item id and rule, and exits nonzero on any failure. It runs in the build order (Section 13) before the recommender milestone, and its checks are also wired as a test (`tests/test_catalog.py`) so the standard test command covers the catalog.

### 11.5 Human Judgment Fixture Set

Four fixture profiles, defined in `tests/fixtures.py` by pick id lists once the catalog exists. The builder chooses the actual ids during the catalog milestone by the descriptions below, writes them into `fixtures.py`, and records the chosen ids in the Build Log. Each fixture states properties that must hold, not exact expected recommendation lists, because exact lists would make the test a snapshot of the catalog rather than a judgment about quality. Properties are asserted by the tests of Section 11.3 plus the fixture specific checks below.

- F1, The Slow Sci-Fi Thinker: 6 picks, movies and books, slow, philosophical science fiction and literary fiction built on time, memory, and father and son themes. Expected properties: top theme affinity is one of `time`, `memory`, `father-son`; fingerprint Pace <= 40 and Complexity >= 55; archetype is The Slow Burner or The Cerebral Minimalist; at least 2 of the 3 movie recommendations share a theme with the profile; no recommendation has `pace` attribute 0.8 or above.
- F2, The Warm Comfort Seeker: 7 picks across all 4 categories, warm, hopeful, food and friendship centered, low darkness. Expected properties: fingerprint Warmth >= 60 and Darkness <= 40; at least 1 restaurant recommendation shares the theme `food-as-love` or the tag `comfort`; no recommendation has `darkness` attribute 0.7 or above in the safe slots.
- F3, The Dark Intense: 6 picks, movies and albums, bleak, high intensity, high darkness. Expected properties: fingerprint Darkness >= 60; archetype is The Dark Cartographer or The Slow Burner; at least half of all recommendations have `darkness` attribute 0.5 or above; no safe recommendation is tagged `comfort`.
- F4, The Playful Nostalgic: 8 picks across at least 3 categories, humorous, nostalgic, playful, mid complexity. Expected properties: fingerprint Playfulness >= 55 and Nostalgia >= 55; top signals include at least one of the themes `memory` or `coming-of-age` or the tag `nostalgic`; stretch picks exist in all categories and at least 2 stretch picks have `popularity` <= 0.4.

Human judgment pass (manual, once per fixture, recorded in the Build Log): a person reads the 12 recommendations and explanations for each fixture and answers three questions per fixture: (1) Do at least 9 of 12 picks feel like plausible next loves for this taster? (2) Does every explanation say something true and specific? (3) Would the card feel recognizable to the person whose taste this is? Any "no" is logged with the offending item id and becomes either a catalog fix (attributes, themes) or a formula fix, never a one off hand edit to the output. The pass is repeated after any such fix.

### 11.6 Honest Limits

- There is no ground truth for taste. The fixture properties encode the builders' judgment about what good looks like for four invented tasters; they can catch incoherence, not prove quality for real users.
- The catalog is one curator's taste map. Attribute ratings are judgments, and a different curator would rate some items differently. The system is exactly as good as those ratings; the plan mitigates this with calibration anchors (Section 3.3) but cannot remove it.
- Cosine similarity over hand built attribute vectors captures stated similarity (shared themes, moods, forms). It cannot capture quality, chemistry of a specific cast or band, or the reason a person loves a flawed thing. Explanations are honest about the basis they do use, which is the correct response to this limit: Palate explains taste shape, not greatness.
- Four fixtures is a small eval. It is appropriate for a portfolio demo and is labeled as such in the README; it is not a benchmark and must not be described as one.
- The diversity and novelty constants (0.75, 0.25, 0.08) are reasoned defaults, not tuned values. With no user data, tuning would be theater. The README states they are defaults chosen for interpretable behavior.

---

## 12. File Layout

```
palate/
  README.md                  Project overview, run instructions, how it works, talking points, limits.
  PLAN.md                    This plan, copied into the repo root at build start.
  demo.sh                    One command demo: runs validation, tests, then starts the server.
  server.py                  HTTP server: routing, JSON handling, static files. Python stdlib only.
  palate/
    __init__.py              Package marker; exposes version string only.
    vocab.py                 DISPLAY_NAMES and ATTRIBUTE_PHRASES maps for tags, themes, attributes.
    embed.py                 Vector space lists, block weights, embed_item, cosine.
    catalog.py               Catalog loading, validation, CatalogError, search and lookup.
    profile.py               build_profile: centroid, balancing, shrinkage, affinities, means.
    recommend.py             recommend: base score, MMR selection, safe and stretch slots.
    explain.py               extract_reasons, explain, optional LLM polish hook and guard.
    card.py                  fingerprint, assign_archetype, ARCHETYPES copy, build_card.
  data/
    catalog.json             The 128 item curated catalog (Section 3).
  web/
    index.html               Main app page with Pick, Recommendations, and Card views.
    card.html                Standalone shareable card page.
    styles.css               All styling, including print stylesheet for the card.
    app.js                   Main app logic: state, picking, API calls, rendering.
    card.js                  Standalone card page logic; renders card from share link picks.
    vocab-display.js         Browser copy of display phrases for tags and themes.
  scripts/
    validate_catalog.py      Standalone catalog validator for schema and coverage rules.
  tests/
    __init__.py              Test package marker.
    fixtures.py              Four human judgment fixture profiles (pick id lists and notes).
    test_embed.py            Embedding determinism, dimensions, weighting, cosine tests.
    test_catalog.py          Catalog schema and coverage rules wired into the test run.
    test_profile.py          Profile math tests: centroid, balancing, shrinkage, limits.
    test_recommend.py        Recommendation property tests, including explanation integrity.
    test_card.py             Fingerprint, archetype rule, and signals tests.
    test_api.py              API route tests: happy paths and every error code.
    test_vocab_sync.py       Checks browser vocab file and Python vocab file agree on slugs.
```

Run command (the one documented command, stated in README and `demo.sh`): `python3 server.py` from the project root starts the app at `http://127.0.0.1:8000`. Port override: `PORT=8123 python3 server.py`. Requirements: Python 3.10 or newer, standard library only. No pip install, no build step, no environment setup. `demo.sh` runs validation and the full test suite first and only starts the server if both pass.

Stack justification (brief): Python 3 standard library only, chosen over Node for one reason that matters to this portfolio: the embedding lineage is vecsmith, which is Python, and Palate's story is "the vecsmith approach, turned into a product". Same language keeps that lineage literal, lets the builder reuse vecsmith habits (deterministic arithmetic, `unittest`, zero dependencies), and `http.server` is sufficient for a local JSON API plus static files at this scale. Node 18 standard library could do the same job; nothing in the design needs it, and a second language would blur the lineage claim.

---

## 13. Build Order

Milestones in dependency order. Each milestone ends with its gate passing before the next begins.

- M1, Skeleton and vocab: create the file layout of Section 12, `server.py` serving static files and a stub catalog route, `palate/vocab.py` with the full display maps, `web/` shell pages with the three views as empty sections. Gate: server starts with the one command; pages load; no console errors.
- M2, Embedding engine: implement `palate/embed.py` exactly per Section 3.4. Gate: `tests/test_embed.py` passes, using small hand written fixture items defined inside the test file (the real catalog is not needed yet).
- M3, Catalog: curate `data/catalog.json` per Sections 3.2 and 3.5; implement `palate/catalog.py` validation and `scripts/validate_catalog.py`. Gate: validation script passes all rules C1 to C8; `tests/test_catalog.py` passes. This is the longest milestone and is scheduled as such; see Risk R1.
- M4, Profiler: implement `palate/profile.py` per Section 4. Gate: `tests/test_profile.py` passes.
- M5, Recommender and explanations: implement `palate/recommend.py` per Section 5 and `palate/explain.py` per Section 6 (templates only; polish hook as guarded no-op or stub per Section 8). Record the fixture pick ids in `tests/fixtures.py` now that the catalog exists. Gate: `tests/test_recommend.py` passes, including the explanation integrity test.
- M6, Taste card: implement `palate/card.py` per Section 7, including all 9 archetype copy entries. Gate: `tests/test_card.py` passes.
- M7, API wiring: complete all routes of Section 9 in `server.py`. Gate: `tests/test_api.py` and `tests/test_vocab_sync.py` pass; full test command is green.
- M8, Web app: implement the three views, components, and state flow of Section 10, the standalone card page, share link, and print styles. Gate: manual walkthrough of the full flow in a browser (pick, build, recs, card, copy link, open link in a private window, print preview) with polish env var unset; the same walkthrough with a fresh browser profile to confirm the cold start guidance text appears correctly.
- M9, Human judgment pass and polish: run the Section 11.5 judgment pass on all four fixtures, fix causes (data or formulas) for any failure, re-run the full suite, then write `README.md` including the limits of Section 11.6 in plain language. Gate: judgment pass log in the Build Log shows 3 yes answers per fixture, and the full test command is green.

---

## 14. Risks and Mitigations

R1, Catalog too thin or too narrow to feel smart (highest risk). If the catalog clusters around one taste, every profile produces similar recommendations and the product feels like a shuffled list. Mitigations, all structural rather than hopeful: the exact 128 item target with per category counts (Section 3.5) is a build gate at M3, not an aspiration; coverage rules C2 to C6 force every tag, theme, era, and attribute extreme to be represented, and the validation script fails the build until they hold; the "only include items the curator can rate confidently" rule (Section 3.5, step 3) prevents padding with guessed attributes, which is the usual way hand catalogs quietly go thin; fixture F1 to F4 span deliberately different tastes, so a one taste catalog fails M9 visibly.

R2, Generic explanations (second highest risk). Template systems drift toward filler that fits everything. Mitigations: explanations are generated only from extracted shared attributes (Section 6.2), and the template priority forces a named theme or tag plus a named loved title into every non-weak sentence; the test `test_explanations_reference_only_real_attributes` mechanically verifies that every reason cited is real data and that the anchor title appears in the text; the weak explanation path is explicit and flagged (Section 6.5) instead of disguised, and fixtures fail if any recommendation is weak; the judgment pass question 2 (Section 11.5) is a human check on exactly this failure, with fixes required at the data or formula level.

R3, Cold start profiles feel random. With 5 picks the centroid is noisy. Mitigations: the 5 pick minimum with clear UI guidance, the shrinkage formula of Section 4.4 pulling small profiles toward neutral so early recommendations are broad rather than confidently wrong, and category balancing so a lopsided pick list does not silently become a single category profile.

R4, Near duplicate recommendations bore the user. Mitigations: the MMR diversity penalty with the stated constants (Section 5.3), catalog rule C7 forbidding same theme sets within a category, and the pairwise cosine test in Section 11.3.

R5, Restaurant entries feel arbitrary compared to media. A restaurant is a place, not a work, and users may not know the listed places. Mitigations: descriptions describe the kind of meal and room (Section 3.5, step 4) so an unknown name still communicates taste; creator carries neighborhood and city context; recommendations for restaurants lean on the same themes (notably `food-as-love`) and attributes as other categories, so the reasoning stays legible even when the name is new. Accepted residual risk: restaurant picks will land as "places to try the style of" rather than personal hits, and the README says so.

R6, Archetype feels like a horoscope. Rule based archetypes can feel arbitrary if the rules are hidden or the copy overclaims. Mitigations: rules are stated in full in Section 7.2 and are deterministic; the card shows the fingerprint numbers and top signals next to the archetype, so the assignment is visibly grounded in displayed evidence; copy rules (Section 1.1) forbid overclaiming language; the fallback archetype honestly describes breadth instead of forcing a fit.

R7, Scope creep toward live data and accounts. Mitigations: Non-Goals N1 and N2 are explicit; the only live seam is the optional polish hook of Section 8, which cannot change scores, facts, or response shapes, and the build is complete without it.

R8, Vocabulary drift between Python and the browser. The display phrases exist in two files. Mitigation: `tests/test_vocab_sync.py` compares slug sets, and Section 10.2 states the duplication plainly so the builder does not improvise a build step to solve it.

---

## 15. Build Log

Progress notes are appended below this line during the build, newest last, each entry dated, with the milestone id, what changed, and the gate result. This section is intentionally empty at plan time.

<!-- Build log entries begin below this line. -->

### Build Log, 2026-10-20, Milestones M1 to M9 complete

**What was built.** The full project per this plan and DESIGN.md: the `palate` package (vocab, embed, catalog, profile, recommend, explain, card), `server.py` with all routes of Section 9, the web app (Pick, Recommendations, and Card views, plus the standalone shareable card page at /card.html), `scripts/validate_catalog.py`, `scripts/demo_fixture.py`, `demo.sh`, the full unittest suite, and README.md. Python 3 standard library only, zero dependencies, single run command: `python3 server.py`. The optional LLM polish hook is implemented in palate/explain.py behind PALATE_ENABLE_LLM_POLISH (off by default) as a guarded no-op stub with the title and phrase guard and template fallback of Section 8.

**Catalog.** 128 items, hand curated, all real works and places: movies 36, albums 32, books 32, restaurants 28. `python3 scripts/validate_catalog.py` reports: Catalog valid, all rules C1 to C8 pass. Every description is 20 to 45 words with no hype words; coverage was closed by adjusting popularity tiers (at least 6 deep cuts and 6 canonical anchors per category), adding cross category uses for the cerebral, slow-burn, plot-twist, and solo-journey tags, adding a third redemption theme use, diversifying restaurant theme sets until C7 held, and lowering intimacy ratings on epic, public scale items until C5 held at both ends.

**Tests.** `python3 -m unittest discover tests`: 41 tests run, 41 pass, 0 fail. The suite covers embedding determinism and math, catalog schema and coverage, profile math (centroid recomputed from the formulas, category balancing at 1/sqrt(n_c), shrinkage direction, min and max enforcement), recommendation properties for all four fixtures (no loved items recommended, 3 per category, diversity constraint, stretch slot shape, determinism, explanation integrity, no weak explanations), fingerprint and all 9 archetype rules including boundaries, API happy paths and every error code, and Python to browser vocabulary sync. A live server check on a test port confirmed the catalog, profile, card, unknown item, and static routes over HTTP.

**Fixture profiles (ids recorded per Section 11.5).**
- F1, The Slow Sci-Fi Thinker: mov-arrival, mov-blade-runner-2049, mov-the-tree-of-life, bok-exhalation, bok-the-left-hand-of-darkness, bok-dune. Resulting archetype: The Cerebral Minimalist.
- F2, The Warm Comfort Seeker: mov-paddington-2, alb-fleet-foxes, alb-the-record, bok-a-gentleman-in-moscow, bok-braiding-sweetgrass, res-dishoom, res-tartine-bakery. Resulting archetype: The Warm Realist.
- F3, The Dark Intense: mov-alien, mov-there-will-be-blood, mov-get-out, alb-unknown-pleasures, alb-ok-computer, alb-kid-a. Resulting archetype: The Dark Cartographer.
- F4, The Playful Nostalgic: mov-amelie, mov-the-princess-bride, alb-norman-rockwell, alb-igor, bok-tomorrow-x3, bok-the-anthropocene-reviewed, res-dishoom, res-katzs-delicatessen. Resulting archetype: The Warm Realist.

**Human judgment pass (Section 11.5), 2026-10-20.** All 12 recommendations and explanations were read for each fixture. F1: Q1 yes (12 of 12 plausible; Interstellar, Blade Runner, and Eternal Sunshine lead), Q2 yes, Q3 yes. F2: Q1 yes (10 of 12 clearly plausible; Illmatic is the weakest safe pick, landing on its city-life and lyrical links, and The Banshees of Inisherin is a deliberate darker stretch pick on friendship and belonging), Q2 yes, Q3 yes. F3: Q1 yes (12 of 12 plausible), Q2 yes, Q3 yes. F4: Q1 yes (11 of 12 plausible; Dhamaka is the loosest fit, a stretch pick carried by food-as-love), Q2 yes, Q3 yes. No fixture required a data or formula fix after the pass.

**Deviations and conflicts, with reasons.**
1. Fonts conflict: Section 10.2 of this plan describes a system serif stack with no web font downloads, while DESIGN.md Section 2.1 requires the exact Google Fonts request for Fraunces, Source Sans 3, and IBM Plex Mono. Followed DESIGN.md (visual authority) and loaded the fonts, with the full local fallback stacks from DESIGN.md in place so the app still renders correctly offline.
2. Recommendation count conflict: DESIGN.md Section 4.5 describes 5 recommendations on screen (1 featured plus 4 in a list), while this plan Section 5 requires 12 (3 per category). Followed the plan for behaviour and count (12, grouped by category), and DESIGN.md for the styling of every card, curator note, and list row.
3. Pick button copy conflict: this plan Section 10.1 says Pick and Picked; DESIGN.md Section 5.2 specifies the LOVE IT and LOVED action with the oxblood seal. Followed DESIGN.md for the copy and the seal; the behaviour (toggle, aria-pressed) follows the plan.
4. demo.sh shape: Section 12 describes demo.sh as ending by starting the server. As built, demo.sh runs validation, the test suite, and one full fixture profile end to end (printed recommendations, explanations, and taste card summary), and starts the server only when passed the --serve flag, so the demo can run non-interactively to a clean exit. The server run command is unchanged: `python3 server.py`.
5. Katz's Delicatessen has year null: the deli opened in 1888, outside this plan's permitted year range of 1900 to 2026, and the schema allows null, so null is used rather than a wrong year.
6. Fingerprint adjustment plumbing: build_card accepts an optional loved_items argument (alongside the optional titles argument this plan already specifies) so the Section 7.1 consistency adjustment is computed exactly when the server handles the card route. Called with a profile alone, the adjustment is zero and the fingerprint is the rounded attribute means. No formula was changed.
7. DESIGN.md Section 5.6 describes the fingerprint bars as ranked taste signals; this plan Section 7.1 defines the fingerprint as the 8 attribute dimensions in a fixed order. Followed the plan for the data and order, and DESIGN.md for the bar styling (top scoring bar in oxblood, the rest in ink, which DESIGN.md Section 10.4 also shows).

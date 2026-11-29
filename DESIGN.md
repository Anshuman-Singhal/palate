# Palate: Design Specification

Version 1.0. This document is the complete visual specification for Palate. A builder implementing this product should not need to make any visual decision. Where this document gives a value, use that value exactly. Where it forbids a treatment, do not use that treatment anywhere, including in placeholder states, empty states, error states, and print styles.

Product in one line: Palate is a taste engine. A visitor names things they love from a curated catalog of movies, albums, books, and restaurants, Palate builds a taste profile, recommends new picks with specific explanations, and produces a shareable taste card with a taste fingerprint, an archetype, and top taste signals.

Build order note: implement the CSS custom properties in Section 3 and the type scale in Section 2 first. Every component in Section 5 is expressed in those tokens.

---

## 1. Visual Identity and Mood

Palate looks like a beautifully art directed food magazine that has been given a museum floor. The page is warm paper, the ink is deep and soft rather than pure black, and the layout treats each catalog item the way a gallery treats an exhibit: numbered, given air, and allowed to be looked at. Nothing shouts. Confidence comes from restraint, from huge type used once or twice per screen, from asymmetrical editorial compositions, and from fine rules that organize the page instead of boxes that contain it. Color is sensory but disciplined. One rich accent carries delight and selection, category colors stay in a single muted earth family, and the rest of the interface is paper, ink, and hairlines. The visitor should feel they are being curated for, not sold to, and that their taste is being taken seriously as an aesthetic object worth printing.

The second feeling is intimacy at a record store listening station. Recommendations are not results. They are picks handed across a counter by someone who listened carefully. That is why recommendations arrive slowly, one with real presence at a time, why explanations are set as curator notes in italic serif, and why the final taste card is composed like a printed exhibit label that could be pinned to a wall. If a screen could be mistaken for a shopping app, a streaming service, or an AI demo, it has failed this identity.

### Five adjectives that define it

1. Warm
2. Editorial
3. Unhurried
4. Sensory
5. Considered

### Five adjectives it must never be

1. Neon
2. Playful in a cartoon sense
3. Clinical
4. Trendy
5. Noisy

### Mood references, translated into rules

- Are.na and Cosmos: calm surfaces, content first, almost no chrome. Rule for Palate: no card chrome for its own sake, no decorative panels, let type and spacing do the work.
- Kinfolk and Monocle editorial: large serif headlines, small caps labels, numbered pieces, generous margins. Rule for Palate: every major section opens with a small caps eyebrow and a fine rule, never with a colored banner.
- Gallery and museum sites: exhibit numbers, object labels, wall text. Rule for Palate: every catalog item carries a two digit exhibit number, every recommendation carries a pick number, and the taste card is composed as an object label plus a print.
- A record store with impeccable curation: bins, staff picks, handwritten feeling notes. Rule for Palate: the loved state and the curator note are the two places where a human hand is felt, through an ink seal mark and italic serif, not through script fonts or illustrations.

---

## 2. Typography

Typography carries the sensory richness of Palate. The demo catalog has no photography, so type must do what photography would do: create texture, tempo, and appetite. That work is split across three named typefaces, each with one job.

### 2.1 Typefaces

**Display and editorial serif: Fraunces**

- Use for: page headlines, item titles in large contexts, recommendation titles, the archetype name, pull quotes, curator notes, taste card display type.
- Source: Google Fonts, family name `Fraunces`. Load weights 400, 500, and 600, plus italics at 400 and 500. Load the optical size axis and use `font-optical-sizing: auto`. Enable the SOFT and WONK axes at their default values, do not customize them per component.
- Required Google Fonts request: `https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,500;0,9..144,600;1,9..144,400;1,9..144,500&family=Source+Sans+3:ital,wght@0,400;0,600;0,700;1,400&family=IBM+Plex+Mono:wght@400;500&display=swap`
- Local fallback stack, in order: `"Fraunces", "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, "Times New Roman", serif`. If Fraunces fails to load, Georgia is the expected visual fallback and all sizes in this document still apply unchanged.
- Character: Fraunces is chosen because its soft serifs and slightly wonky letterforms feel printed, edible, and human at display sizes, without becoming a novelty font. Never substitute Playfair Display, DM Serif Display, or Lora. They read as wedding stationery or blog templates in this context.

**UI and body sans: Source Sans 3**

- Use for: body copy, descriptions, buttons, form labels, navigation, tags, metadata that is not an exhibit number, helper text, error text.
- Source: Google Fonts, family name `Source Sans 3`. Load weights 400, 600, and 700, plus italic 400.
- Local fallback stack, in order: `"Source Sans 3", "Source Sans Pro", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif`.
- Character: Source Sans 3 is a warm humanist sans. Its open apertures keep small text friendly on cream, where a geometric sans would feel cold and a grotesque would feel corporate.

**Numbers, labels, and data: IBM Plex Mono**

- Use for: exhibit numbers, pick numbers, years when shown in a label row, fingerprint values, small caps style eyebrows when specified as mono, the taste card footer line, share URL text.
- Source: Google Fonts, family name `IBM Plex Mono`. Load weights 400 and 500 only.
- Local fallback stack, in order: `"IBM Plex Mono", "SF Mono", ui-monospace, Menlo, Consolas, "Liberation Mono", monospace`.
- Character: mono is used sparingly, as a cataloging voice. It says this object was filed, numbered, and kept. Never set body copy, headlines, or buttons in mono.

### 2.2 Global type settings

- Base font size: 16px on the root element. All component sizes in this document are given in px for implementation clarity, implement them as rem where practical.
- Body line height default: 1.6.
- Letter spacing default: 0 for serif and sans body text. Headlines use the negative tracking specified in the scale. Eyebrows and labels use the positive tracking specified in the scale.
- Font smoothing: `-webkit-font-smoothing: antialiased` on the body.
- Text rendering: `text-rendering: optimizeLegibility` on display serif elements only.
- Ligatures: enable common ligatures on Fraunces with `font-feature-settings: "liga" 1, "kern" 1`. Disable ligatures in IBM Plex Mono.
- Numerals: Fraunces and Source Sans 3 use proportional oldstyle figures in prose. IBM Plex Mono uses tabular figures by definition. Fingerprint values are always in IBM Plex Mono so columns align.
- Underlines: never use the browser default underline for emphasis. Links in prose use a 1px underline in the hairline strong token, offset 3px, see Section 5.10.

### 2.3 Type scale

| Token | Font | Size | Weight | Line height | Letter spacing | Usage |
|---|---|---|---|---|---|---|
| display-xl | Fraunces | 64px | 500 | 1.02 | -0.02em | Taste card archetype only, desktop |
| display-lg | Fraunces | 48px | 500 | 1.05 | -0.02em | Page hero headline, archetype on smaller card contexts |
| display-md | Fraunces | 36px | 500 | 1.10 | -0.015em | Section headlines, recommendation title on desktop |
| display-sm | Fraunces | 28px | 500 | 1.15 | -0.01em | Catalog section titles, pick flow question |
| serif-lg | Fraunces | 22px | 500 | 1.30 | 0 | Item title in recommendation and featured contexts |
| serif-md | Fraunces | 19px | 500 | 1.35 | 0 | Item title on catalog cards |
| serif-sm | Fraunces | 17px | 500 | 1.40 | 0 | Item title in compact rows, taste card signal titles |
| curator-note | Fraunces italic | 18px | 400 | 1.55 | 0 | Why this explanation, see Section 5.5 |
| body-lg | Source Sans 3 | 18px | 400 | 1.60 | 0 | Intro paragraphs, hero subcopy |
| body-md | Source Sans 3 | 16px | 400 | 1.60 | 0 | Default body, item descriptions |
| body-sm | Source Sans 3 | 14px | 400 | 1.55 | 0 | Secondary descriptions, helper text |
| label-md | Source Sans 3 | 13px | 600 | 1.30 | 0.08em, uppercase | Eyebrows, button text, tag text |
| label-sm | Source Sans 3 | 12px | 600 | 1.30 | 0.10em, uppercase | Card category labels, table heads |
| mono-md | IBM Plex Mono | 13px | 500 | 1.40 | 0.02em | Exhibit numbers, fingerprint values |
| mono-sm | IBM Plex Mono | 11px | 400 | 1.40 | 0.04em, uppercase | Card number row, card footer, year in label rows |
| caption | Source Sans 3 | 13px | 400 | 1.50 | 0 | Captions, timestamps, fine print, italic where specified |

Responsive reductions for this scale are defined only in Section 9. Do not invent intermediate sizes.

### 2.4 Italics, an editorial rule

Italics in Palate are meaningful, not decorative. Follow these rules exactly:

- Fraunces italic is used for: curator notes in full, the second clause of the hero headline when the design calls for an italic accent word, the archetype subtitle on the taste card, and titles of works when they appear inside running prose.
- Source Sans 3 italic is used only for a single soft aside inside body copy, maximum one per paragraph.
- Never italicize: buttons, labels, eyebrows, exhibit numbers, tags, navigation, error messages, or fingerprint labels.
- In a headline, italicize at most one word or one short phrase. The italic word is set in Fraunces italic 400 at the same size as the surrounding headline, even when the headline weight is 500. That weight contrast is intentional.
- Item titles are never italicized when they stand as titles on cards or in recommendations. They are italicized only when mentioned inside a sentence of prose, following standard editorial convention.

### 2.5 Treatment of item titles and creators

This treatment is identical everywhere an item appears, so a visitor learns it once:

- Title: Fraunces, size by context from the scale, weight 500, color ink primary token, line height by token. No underline, no quotes, no trailing period.
- Creator: Source Sans 3, 14px, weight 400, color ink secondary token, placed directly below the title with 2px gap. Creator means director for movies, artist for albums, author for books, and neighborhood plus cuisine for restaurants presented as a single line, for example `Greenpoint, Italian American`. Prefix the creator with nothing. Do not write `by` before a creator on a card. Inside prose, use `by` normally.
- Year: IBM Plex Mono 11px, color ink tertiary token, placed in the label row with the exhibit number and category, never beside the title.
- Work titles inside prose: Fraunces italic at body size, color ink primary token.
- Creator names inside prose: Source Sans 3 at body size and weight, color ink primary token, no special styling.
- Capitalization: titles use title case as supplied in the catalog data. Do not transform titles to uppercase or lowercase in CSS. Creators use sentence case as supplied. Only labels, eyebrows, and tags are uppercased by style.

---

## 3. Color Palette

Every color in Palate is a token below with an exact hex value. Do not introduce any other hex value, including in shadows, focus rings, charts, print styles, and SVG marks. Opacity overlays are permitted only where this document specifies them, and only over a token color.

### 3.1 Core tokens

| Token | Hex | Usage |
|---|---|---|
| --paper | #FAF6EE | Page background, taste card background |
| --paper-warm | #F4EDDD | Alternating section background, curator note background tint, search field background on paper |
| --paper-deep | #EBDFC9 | Catalog color field backgrounds, skeleton blocks, disabled button background |
| --paper-card | #FFFCF7 | Catalog card background, recommendation surface, input background |
| --ink | #211B16 | Primary text, display type, fingerprint bar default |
| --ink-secondary | #5F564C | Body secondary text, creators, descriptions |
| --ink-tertiary | #968A7D | Tertiary text, exhibit numbers at rest, placeholders, fine print |
| --ink-faint | #C9BBA6 | Disabled text on paper, empty fingerprint track is separate, see chart tokens |
| --hairline | #E0D4BE | All 1px rules and dividers on paper |
| --hairline-strong | #CBB99B | Card borders, input borders, taste card outer border |
| --white-print | #FFFFFF | Only inside the print stylesheet as the sheet color behind the taste card, never as a screen background |

### 3.2 Signature accent: oxblood

| Token | Hex | Usage |
|---|---|---|
| --accent | #7A2230 | Loved seal, primary button background, top fingerprint bar, archetype rule, active states |
| --accent-deep | #5C1823 | Primary button hover, loved seal pressed state, accent text on paper-warm |
| --accent-bright | #9A3542 | Only for the small accent dot in the wordmark and the taste card corner mark |
| --accent-tint | #F6E3DF | Loved card background wash, selected tag background, curator note left rule background area if needed |
| --accent-tint-soft | #FBF0EC | Hover wash on unselected catalog cards |
| --accent-on | #FFFCF7 | Text and marks on accent and accent-deep backgrounds, use the paper-card hex |

**Justification for oxblood #7A2230.** The accent had to come from the sensory world and survive on cream without turning loud. Saffron yellows vibrate on paper and read as warning or discount at button size. Forest greens read as wellness and finance. Oxblood is the color of wine, aged leather, vinyl label ink, old book cloth, and a restaurant booth at night, so it belongs to all four categories at once without belonging to food alone. At large sizes it feels rich and gallery like. At small sizes, as a seal, a rule, or a single bar, it reads as a deliberate mark of choice, which is exactly what a loved pick and a top taste signal are. It also pairs with every category color below because all of them were mixed toward the same warm, muted base.

Accent discipline: accent appears on a screen in at most three roles at once: selection, one primary action, and one data highlight. If everything is accent, nothing is loved. Body text is never set in accent, except the archetype name treatment defined in Section 5.7 and short accent text links defined in Section 5.10.

### 3.3 Per category colors

Category colors identify, they do not decorate. They appear only as: a 24px by 3px category tick on a card, the category label text on a card at label-sm size, the category dot in taste card signal rows when a signal is category specific, and the left edge of a recommendation surface. They never fill a card, a button, a tag, or a chart series.

All four were chosen at similar lightness and muted saturation, with warm undertones, so a mixed grid reads as one collection rather than four competing brands.

| Category | Token | Hex | Label text hex on paper | Notes |
|---|---|---|---|---|
| Movies | --cat-movies | #35545C | #35545C | Deep slate teal, the color of a dark cinema seat and old film tins |
| Albums | --cat-albums | #8A5D14 | #8A5D14 | Ochre brown, the color of aged vinyl sleeves and brass |
| Books | --cat-books | #4C4A2F | #4C4A2F | Olive ink, the color of cloth bindings and library stamps |
| Restaurants | --cat-restaurants | #A34A22 | #A34A22 | Paprika terracotta, the warmest of the four, kept distinct from oxblood by its orange base |

Category color rules:

- On the paper-card hex #FFFCF7 and paper hex #FAF6EE, all four label colors above meet contrast for large label text at label-sm uppercase with 0.10em tracking. Do not lighten them for dark contexts, Palate has no dark mode, see Section 8.
- The 3px category tick uses the full hex with no opacity.
- In the catalog filter row, an active category filter shows its label in its category hex with a 2px underline in the same hex. Inactive filters are ink secondary. This is the only place a filter takes a category color.
- Never use a category color for the loved state. Loved is always oxblood, across all categories, so love reads as one language.

### 3.4 Fingerprint chart colors

The fingerprint is a single hue story, not a rainbow. See the full chart specification in Section 5.6.

| Token | Hex | Usage |
|---|---|---|
| --chart-top | #7A2230 | Highest ranked signal bar only, matches accent |
| --chart-bar | #211B16 | All other signal bars, matches ink |
| --chart-track | #E7DCC8 | Full width track behind every bar |
| --chart-value | #211B16 | Value at the end of a bar, in IBM Plex Mono |
| --chart-label | #5F564C | Signal label above a bar, matches ink secondary |

No other chart colors exist. Do not color bars by category. Do not use gradients inside bars. A bar is a flat rectangle in one token.

### 3.5 Semantic colors

Palate is a demo with almost no destructive actions. Semantic color is therefore minimal and warm, never the default blue, green, and red of a UI kit.

| Token | Hex | Usage |
|---|---|---|
| --success | #4C4A2F | Confirmation text and the small confirmation rule, matches books olive so it stays in family |
| --warning | #8A5D14 | Non blocking notice text and rule, matches albums ochre |
| --error | #9A2B1E | Error text, error input border, error rule. Distinct from oxblood by its brighter, more orange red |
| --focus-ring | #7A2230 | Focus outline, 2px solid with 2px offset, see Section 5.11 |

### 3.6 Shadows and depth

Palate is flat by default. Depth comes from background contrast between paper #FAF6EE and paper-card #FFFCF7, plus hairlines. Shadows are permitted in exactly two places:

- Catalog card on hover: `box-shadow: 0 12px 32px rgba(33, 27, 22, 0.08)`. The rgba value is ink #211B16 at 8 percent opacity.
- Taste card on screen: `box-shadow: 0 24px 64px rgba(33, 27, 22, 0.10)`. The rgba value is ink #211B16 at 10 percent opacity.

No other shadow exists. No inner shadows. No colored shadows. No shadow on buttons, inputs, tags, or recommendation surfaces.

### 3.7 CSS custom properties, copy exactly

```css
:root {
  --paper: #FAF6EE;
  --paper-warm: #F4EDDD;
  --paper-deep: #EBDFC9;
  --paper-card: #FFFCF7;
  --ink: #211B16;
  --ink-secondary: #5F564C;
  --ink-tertiary: #968A7D;
  --ink-faint: #C9BBA6;
  --hairline: #E0D4BE;
  --hairline-strong: #CBB99B;
  --white-print: #FFFFFF;
  --accent: #7A2230;
  --accent-deep: #5C1823;
  --accent-bright: #9A3542;
  --accent-tint: #F6E3DF;
  --accent-tint-soft: #FBF0EC;
  --accent-on: #FFFCF7;
  --cat-movies: #35545C;
  --cat-albums: #8A5D14;
  --cat-books: #4C4A2F;
  --cat-restaurants: #A34A22;
  --chart-top: #7A2230;
  --chart-bar: #211B16;
  --chart-track: #E7DCC8;
  --chart-value: #211B16;
  --chart-label: #5F564C;
  --success: #4C4A2F;
  --warning: #8A5D14;
  --error: #9A2B1E;
  --focus-ring: #7A2230;
}
```

---

## 4. Spacing and Layout System

### 4.1 Base unit and spacing scale

Base unit: 8px. All spacing is a multiple of 4px, and most spacing is a multiple of 8px. Do not use arbitrary pixel values outside this scale in layout code.

| Token | Value | Typical use |
|---|---|---|
| space-1 | 4px | Title to creator gap is 2px by type rule, space-1 is the smallest layout gap, tick to label |
| space-2 | 8px | Inline gaps, tag gaps, icon to text |
| space-3 | 12px | Card internal compact gaps |
| space-4 | 16px | Card padding compact axis, input internal padding |
| space-5 | 24px | Card padding, grid gap on mobile, element groups |
| space-6 | 32px | Grid gap on desktop, section internal groups |
| space-7 | 48px | Section padding top and bottom on mobile, card groups |
| space-8 | 64px | Section padding on desktop, hero internal spacing |
| space-9 | 96px | Major section separation on desktop |
| space-10 | 128px | Hero top padding on desktop only |

Corner radius scale: 0px is the default for editorial surfaces. 2px for catalog cards and inputs. 4px for recommendation surfaces and buttons are square, see Section 5.9. 999px only for tags and the loved seal, which are round by nature. Large rounded corners, 12px and above, are forbidden everywhere, see Section 8.

### 4.2 Page grid and containers

- Maximum content width: 1200px, centered, with side padding 24px on mobile, 40px on tablet, 64px on desktop at 1200px and above the container keeps 64px internal padding logic by centering, do not stretch content beyond 1200px.
- Editorial offset: on desktop, hero and section headlines sit in a 12 column grid. Headline occupies columns 1 to 8. Intro copy occupies columns 9 to 12, aligned to the headline baseline, with a 1px hairline above it. This asymmetry is mandatory for the hero and for the recommendations section header. Centered hero text is forbidden.
- Vertical rhythm: a section is separated from the next by a 1px hairline in #E0D4BE spanning the content width, plus space-9 on desktop or space-7 on mobile. Do not use background color changes alone to separate sections, always pair a paper-warm section with hairlines above and below.
- Page top: a slim masthead, see Section 5.10, height 64px, with a hairline below it. No sticky masthead shadow. The masthead may be sticky with a paper #FAF6EE background at 100 percent opacity, never translucent.

### 4.3 Catalog browsing layout: the exhibit grid

The catalog is a gallery wall, not a marketplace grid.

- Desktop at 1024px and above: 3 columns, gap 32px horizontally and 48px vertically. Cards in a row do not stretch to equal height by force, they align at the top, and the row gap absorbs height differences. Equal height rows with empty card bottoms look like a store, avoid them by using a masonry like top alignment in a standard grid with `align-items: start`.
- Tablet 720px to 1023px: 2 columns, gap 24px horizontally and 40px vertically.
- Mobile below 720px: 1 column, gap 16px between cards in list form, see Section 9 for the list transformation.
- Exhibit numbering: items are numbered in catalog order as `Nº 01`, `Nº 02`, continuing across categories in the full catalog view. When a filter is active, numbers stay as their full catalog numbers. Do not renumber a filtered view. A number is an identity, not a position.
- Color field: each card sits on paper-card #FFFCF7. Above the title, each card has a color field block, height 120px on desktop and 88px on mobile, background paper-deep #EBDFC9 by default, with the category tick and a large ghost numeral, see Section 5.1. This block replaces photography. It is flat, it has no image, no pattern, and no gradient.
- Filter and search row: sits above the grid, sticky below the masthead on desktop only, background paper #FAF6EE, hairline below, height auto with 16px vertical padding. Search is left, category filters are right on desktop, stacked on mobile, see Section 5.3.
- Count line: above the grid, below the filter row, IBM Plex Mono 11px uppercase in ink tertiary #968A7D, format `24 PIECES · 6 LOVED` with a middle dot separator. Update the loved count live as picks change.
- Empty filtered view: a centered editorial empty state, Fraunces italic 18px in ink secondary #5F564C, one line, with a text button below it to clear filters. No illustration.

### 4.4 The pick flow

The pick flow is the catalog itself with a persistent progress presence. There is no separate wizard and no modal.

- Progress: a thin progress rule at the top of the catalog section, full content width, height 2px, track hairline #E0D4BE, fill accent #7A2230, width proportional to loved count against the required minimum. Beside it, right aligned, mono-sm text, format `3 OF 5 TO BEGIN` until the minimum is met, then `READY · 6 LOVED`.
- Minimum and invitation: the interface asks for at least 5 loved items. Copy tone is invitational, headline in display-sm Fraunces, subcopy in body-md ink secondary. Never use the words select, choose items, or add to list in the headline area. The verbs for Palate are love, keep, and hand over. Button language is defined in Section 5.9.
- Continue presence: when the minimum is met, a primary button appears at the end of the catalog section and also in a bottom bar that is static, not floating, with a hairline above it and paper background. No floating action button, no toast.
- Pick order: there is no step indicator with circles or numbers in bubbles. Progress is the rule and the count line only.

### 4.5 Recommendation layout

Recommendations are presented as an editorial list with one featured pick given real presence. This was chosen over a one at a time carousel and over an equal grid for a specific reason: a carousel hides the shape of the taste profile and feels like a swipe app, while an equal grid turns curation into inventory. A featured pick plus a numbered list gives one recommendation the weight of a staff pick on a counter card, and lets the rest be browsed like a printed program.

- Featured pick: full content width, recommendation surface, see Section 5.5. Title at display-md 36px on desktop. Curator note present in full. Color field block height 200px on desktop on the left third of the surface in a 12 column inner grid, text in the right two thirds. On mobile it stacks, see Section 9.
- Remaining picks: a numbered editorial list below the featured pick, separated by hairlines, not cards. Each row: pick number in mono, title at serif-lg, creator and meta on one line, curator note in full below, tags on the last line. Row vertical padding 32px. No background change on a row except hover, which uses accent-tint-soft #FBF0EC across the row with 16px horizontal padding compensation, implemented as a background on the row with negative margin technique or inner padding, builder choice, visual result must be a soft wash with no border.
- Count: show 5 recommendations total, 1 featured plus 4 in the list. Do not add a show more grid. A single text action below the list offers a fresh set, language in Section 5.9.
- Section header: eyebrow `YOUR PICKS`, headline display-md, intro copy offset to the right columns as in Section 4.2.

### 4.6 Taste card proportions

The taste card is the hero artifact. Full specification is in Section 5.7. Proportions here govern layout everywhere it appears:

- Aspect and size on screen: width 100 percent of its container up to 880px, centered in the recommendations flow after a space-9 separation and a hairline. Internal layout is a 12 column grid on desktop: left 5 columns for archetype and signals intro, right 7 columns for the fingerprint. On mobile it stacks in the order defined in Section 9.
- Share image proportions: the exported share version is composed at 1200px by 630px, same tokens, same typefaces, fingerprint simplified to the top 5 signals. The builder must ensure the on screen card and the share export share the same component code with a size variant, not two separate designs.
- Print proportions: when printed, the card sits on a #FFFFFF sheet with 48px margins, card border in hairline-strong #CBB99B, no shadow, no page background color. See Section 5.7 for print rules.

---

## 5. Component Styles

Every component below is specified to implementation depth. States not listed do not exist. Do not add hover lifts, glows, or extra states.

### 5.1 Catalog item card

Structure, top to bottom:

1. Color field block
2. Label row
3. Title
4. Creator
5. Description
6. Tag row and loved action row

Exact styling:

- Card container: background paper-card #FFFCF7, border 1px solid hairline-strong #CBB99B, radius 2px, padding 0 for the color field area and 20px on the sides and bottom for the text area, specifically `padding: 0 20px 20px 20px` with the color field spanning full card width at the top. No shadow at rest.
- Color field block: height 120px desktop, 88px mobile, background paper-deep #EBDFC9, radius 0, position relative. Inside it, bottom left, a ghost numeral: the exhibit number digits only, for example `07`, in Fraunces 500 at 56px, line height 1, color ink #211B16 at 10 percent opacity, implemented as `rgba(33, 27, 22, 0.10)`. Inside it, top left, the category tick: a rectangle 24px wide by 3px high, background in the category hex, positioned 16px from the top and 20px from the left. Inside it, top right, the loved seal appears in this block when the item is loved, see Section 5.2, positioned 12px from the top and 12px from the right. No other content in the color field.
- Label row: margin top 16px, flex row, space between. Left: exhibit number, mono-sm, IBM Plex Mono 11px uppercase, color ink tertiary #968A7D, format `Nº 07`. Right: category label plus year, label-sm style but in the category hex for the category word, year in mono-sm ink tertiary, separated by a middle dot in ink tertiary, format `MOVIES · 2016` where the year digits are mono and the category word is Source Sans 3 label-sm. Implement as two spans so the fonts differ, visual alignment on the baseline.
- Title: margin top 8px, serif-md, Fraunces 19px weight 500 line height 1.35, color ink #211B16.
- Creator: margin top 2px, Source Sans 3 14px weight 400 line height 1.55, color ink secondary #5F564C.
- Description: margin top 10px, body-sm, Source Sans 3 14px line height 1.55, color ink secondary #5F564C, maximum 3 lines with ellipsis overflow on desktop grid cards. Full description shows in the featured and list contexts only if longer copy is supplied there, card copy is intentionally short.
- Tag row: margin top 14px, flex wrap, gap 8px. Tags per Section 5.8.
- Action row: margin top 16px, top border 1px solid hairline #E0D4BE, padding top 14px, flex row space between, align center. Left: the loved action, see Section 5.2. Right: a mono-sm hint in ink tertiary #968A7D that appears only when loved, text `IN YOUR PALATE`.
- Hover state, pointer devices only: border color changes to ink #211B16 at 1px, shadow per Section 3.6, color field background changes to accent-tint-soft #FBF0EC if the item is not loved, and stays paper-deep #EBDFC9 if loved. No transform, no scale, no lift in position.
- Focus state: when the loved action inside the card receives keyboard focus, the card border becomes 2px solid focus-ring #7A2230 with the inner action outline suppressed, so the card itself shows focus. Implement with `:focus-within` on the card.
- Loved card state: border 1px solid accent #7A2230, background accent-tint #F6E3DF at the text area only, implemented as card background accent-tint #F6E3DF with the color field remaining paper-deep #EBDFC9. Title and creator colors unchanged. See Section 5.2 for the seal.

### 5.2 The loved selection state

The loved state is a mark of genuine delight, not a generic checkmark. There is no check icon anywhere in Palate.

- The mark: an ink seal. A circle 36px in diameter, background accent #7A2230, radius 999px, containing a single typographic mark: the letter `P` is forbidden, a check is forbidden, a heart outline icon is forbidden. The seal contains a centered asterisk like ornament drawn as inline SVG, see Section 7, stroke accent-on #FFFCF7, stroke width 1.5px, size 16px. In plain terms it reads as a stamped starburst, the mark a curator makes in a margin.
- Placement: the seal appears in the color field top right when loved, and a smaller 28px version appears beside the archetype on the taste card only where specified. It does not appear in lists of loved counts.
- The action at rest, not loved: a text button, label-md, color ink #211B16, text `LOVE IT`, with a preceding hollow circle outline 28px in diameter, border 1px solid hairline-strong #CBB99B, background transparent, containing no mark. Hover on the action: circle border becomes accent #7A2230, text color becomes accent-deep #5C1823.
- The action when loved: text changes to `LOVED`, color accent-deep #5C1823, circle is replaced by the 28px seal version, background accent #7A2230 with the SVG ornament in accent-on #FFFCF7. Clicking again removes the love, returning to the rest state with the motion in Section 6.
- Accessibility label: the action is a button with `aria-pressed` true or false, and an accessible name that includes the item title, for example `Love Arrival` and `Remove Arrival from loved`. The visual text stays `LOVE IT` or `LOVED`.
- Count language: everywhere a count appears it says loved, never selected, saved, favorited, or liked.

### 5.3 Search input and filters

Search input:

- Container: flex row, align center, background paper-card #FFFCF7, border 1px solid hairline-strong #CBB99B, radius 2px, height 48px, padding left 16px and right 8px, width 100 percent up to 420px on desktop, full width on mobile.
- Icon: a magnifying glass as inline SVG, 16px, stroke ink tertiary #968A7D, stroke width 1.5px, see Section 7. Positioned left, with 10px gap to the text.
- Text field: Source Sans 3 16px weight 400, color ink #211B16, background transparent, border none, outline none on the field itself. Placeholder text: `Search titles, creators, places`, color ink tertiary #968A7D, weight 400, not italic.
- Clear action: appears when text is present, a text button label-sm color ink secondary #5F564C, text `CLEAR`, height 32px, padding 0 8px. No circular close icon button.
- Focus state: container border becomes 2px solid focus-ring #7A2230, implemented without layout shift by using a 2px border from the start with transparent color at rest that becomes #7A2230 on focus, or an outline of 2px solid #7A2230 with 0 offset, builder choice, visual result must be a 2px oxblood frame with no movement of surrounding content.
- No search suggestions dropdown with cards. If suggestions are implemented, they are a simple list below the field, background paper-card #FFFCF7, border 1px solid hairline-strong #CBB99B, rows of Source Sans 3 15px ink #211B16 with 12px vertical padding, hover background paper-warm #F4EDDD. Keep this minimal or omit suggestions entirely. Omitting is preferred for the flagship build.

Category filters:

- A row of text filters, not pills with fills at rest. Each filter: label-md, color ink secondary #5F564C, padding 8px 2px, background transparent, border none, bottom border 2px solid transparent.
- Active filter: color in its category hex for category filters, or ink #211B16 for the All filter, bottom border 2px solid the same hex.
- Hover on inactive: color ink #211B16.
- Gap between filters: 24px. The row scrolls horizontally on mobile with no visible scrollbar, padding bottom 4px.
- Filter labels: `ALL`, `MOVIES`, `ALBUMS`, `BOOKS`, `RESTAURANTS`. Counts are not shown inside filters.

### 5.4 Pick flow progress and bottom bar

- Progress rule: as defined in Section 4.4. Track is a div height 2px background hairline #E0D4BE radius 0. Fill is a div height 2px background accent #7A2230, width transition per Section 6.
- Bottom bar: static block after the catalog grid, margin top 48px, border top 1px solid hairline #E0D4BE, padding 24px 0, flex row space between on desktop, stacked with 16px gap on mobile. Left: a line in body-md ink #211B16 stating the loved count in prose, for example `You have loved 6 pieces. That is enough to read your palate.` Right: the primary button `READ MY PALATE`, see Section 5.9. Before the minimum is met, the button is disabled per Section 5.9 and the left line states how many more are needed in prose.
- No sticky bottom bar. A floating bar would turn a gallery into a checkout.

### 5.5 Recommendation cards and the curator note

Featured recommendation surface:

- Container: background paper-card #FFFCF7, border 1px solid hairline-strong #CBB99B, radius 4px, padding 32px on desktop and 20px on mobile, no shadow.
- Left edge category signal: a vertical rule 3px wide, full height of the surface, background in the category hex, positioned at the left edge inside the border, implemented as a left border of 3px in the category hex plus the 1px hairline on other sides, or an inset pseudo element. Visual result: one colored left edge, three hairline edges.
- Inner grid desktop: 12 columns, gap 32px. Color field block in columns 1 to 4, height 200px, same construction as the card color field with a ghost numeral at 72px. Text in columns 5 to 12.
- Pick label row: mono-sm ink tertiary #968A7D, format `PICK Nº 01 · MOVIES · 2024` following the font split rule of Section 5.1 for category and year.
- Title: display-md, Fraunces 36px weight 500, color ink #211B16, margin top 10px.
- Creator and meta line: margin top 6px, Source Sans 3 15px, color ink secondary #5F564C. Format is creator, then a middle dot, then one line of context supplied by the data, for example a genre, a neighborhood, or a format.
- Description: margin top 14px, body-md, color ink secondary #5F564C, maximum 3 sentences.
- Curator note: see below, margin top 20px.
- Tag row: margin top 18px, tags per Section 5.8.
- Action row: margin top 20px, border top 1px solid hairline #E0D4BE, padding top 16px. One secondary action only, text button `LOVE IT` following the loved action pattern of Section 5.2, so a recommendation can be loved and folded back into the profile in a later iteration. No external link buttons, no streaming service buttons, no buy buttons in the flagship build.

List recommendation rows:

- Container: no background, no border except a bottom hairline 1px solid #E0D4BE, padding 32px 0. First row also has a top hairline.
- Grid desktop: pick number in a 64px column, content in the remaining width. Pick number is mono-md color ink tertiary #968A7D, format `02`.
- Title serif-lg, creator line as featured, description body-md with maximum 2 sentences, curator note as below, tags last.

The curator note, the why this explanation:

This is the signature text component of Palate. It must look like a note from a person, set with editorial care, never like an AI explanation box.

- Container: background paper-warm #F4EDDD, border none, left rule 2px solid accent #7A2230, radius 0, padding 18px 20px 18px 22px. No icon, no avatar, no label that says AI, generated, or explanation.
- Eyebrow inside the note: label-sm, color accent-deep #5C1823, text `WHY THIS, FOR YOU`, margin bottom 8px. This is the only label the note carries.
- Note text: curator-note style, Fraunces italic 400 at 18px, line height 1.55, color ink #211B16. The note is 1 to 3 sentences, specific, naming at least one loved item by title and one concrete quality, for example a pacing, a texture, a flavor, a chord change, a room. Generic praise is a content failure, not a style choice, and the style here assumes specific copy.
- Attribution line: below the note text, margin top 10px, mono-sm, color ink tertiary #968A7D, text `PALATE, FROM YOUR 6 LOVES`. The count updates with the profile. No human name is invented for the curator.
- In list rows, the note container padding is 16px 18px 16px 20px and the note text is 17px, all other rules identical.

### 5.6 Fingerprint visualization

Form chosen: horizontal bars. A radial chart was rejected because it reads as a wellness app and hides rank order. A dot plot was rejected because it feels clinical and thin at a glance. Horizontal bars read like a printed index, rank is obvious, labels sit in prose position, and the single oxblood top bar tells the story instantly. This is a chart a magazine could print.

Exact styling, used on the taste card and in any profile summary:

- Structure per signal: label row, then bar row. Signals are ranked descending, 6 signals on the on screen taste card, 5 on the share export.
- Label row: flex row space between, baseline aligned. Left: signal name, Source Sans 3 14px weight 600, color chart-label #5F564C, sentence case as supplied, for example `Slow builds`. Right: signal value, IBM Plex Mono 13px weight 500, color chart-value #211B16, format as a whole number with no percent sign in the label row, for example `92`. The percent meaning is explained once in the fingerprint caption, not repeated per row.
- Bar row: margin top 6px, margin bottom 18px, last row margin bottom 0. Track: height 6px, width 100 percent, background chart-track #E7DCC8, radius 0. Fill: height 6px, background chart-bar #211B16 for ranks 2 to 6, background chart-top #7A2230 for rank 1 only, width as a percentage of the track equal to the signal value. Fill radius 0. Square ends only, no rounded caps.
- No gridlines, no axis, no tick marks, no legend. The label row is the axis.
- Caption below the chart: caption style, Source Sans 3 13px, color ink tertiary #968A7D, text explaining the scale in one line, for example `Scores show how strongly each signal runs through your loves, out of 100.`
- Animation of bars on reveal is defined in Section 6. At rest and in print, bars are at full width.
- Data integrity rule: bar widths must be proportional to values with a minimum visible width of 4px for any value above 0, so a small signal is still a mark, not an absence.

### 5.7 The taste card

The taste card is the hero. It is a printed object that happens to be on a screen. Compose it exactly as follows, top to bottom:

1. Card header rule and eyebrow row
2. Archetype block
3. Divider rule with center ornament
4. Fingerprint
5. Top signals list
6. Footer line and actions outside the card

Card container:

- Background paper #FAF6EE, note this is paper, not paper-card, so the card feels like a sheet set into the page when placed on a paper-warm section, and when placed on paper it is distinguished by its border and shadow.
- Border: 1px solid hairline-strong #CBB99B, plus an inner frame: an inset border created with a pseudo element or an inner wrapper, 1px solid hairline #E0D4BE, inset 10px from the outer border on all sides. This double frame is the gallery print effect and is mandatory.
- Radius: 2px on the outer border, 0 on the inner frame.
- Shadow: on screen only, per Section 3.6. In print, no shadow.
- Padding: 48px on desktop, 28px on mobile, measured inside the inner frame, so total inset from the card edge is 58px desktop and 38px mobile to the content.
- Placement context: the section containing the card has background paper-warm #F4EDDD with hairlines above and below, so the paper colored card lifts from it by tone, border, and shadow.

Header row:

- Flex row space between, baseline aligned. Left eyebrow: label-md, color ink #211B16, text `PALATE · TASTE CARD`. Right: date in mono-sm, color ink tertiary #968A7D, format `OCT 2026` style, month abbreviation uppercase plus year, generated from the creation date.
- Below the header row, margin top 14px, a rule 1px solid hairline-strong #CBB99B, full content width.

Archetype block:

- Eyebrow: label-sm, color accent-deep #5C1823, text `YOUR ARCHETYPE`, margin top 32px.
- Archetype name: display-xl on desktop at 64px, display-lg at 48px on mobile, Fraunces weight 500, line height 1.02, color ink #211B16, margin top 10px. Example name: `The Slow Burner`. The name is never set in accent color and never italicized as a whole.
- Accent rule under the name: a rectangle 48px wide by 3px high, background accent #7A2230, margin top 18px.
- Archetype subtitle: Fraunces italic 400 at 20px, line height 1.45, color ink secondary #5F564C, margin top 16px, maximum 2 lines. This is the one line that describes the archetype in sensory terms, for example `You love tension that earns its release, in film, in music, and at the table.`
- Loved count line: margin top 14px, mono-sm, color ink tertiary #968A7D, format `READ FROM 6 LOVES · 4 CATEGORIES`.

Divider with ornament:

- Margin top 36px and bottom 36px, a flex row align center gap 16px: a 1px hairline in #CBB99B flex growing, a center ornament, a 1px hairline flex growing. The ornament is the asterisk like SVG mark from Section 7, 14px, stroke accent #7A2230, stroke width 1.5px.

Two column body on desktop:

- Grid 12 columns gap 40px. Left column, 5 columns: top signals, see below. Right column, 7 columns: fingerprint, see Section 5.6, headed by a small heading.
- Column headings: label-md, color ink #211B16, texts `TOP SIGNALS` for the left and `TASTE FINGERPRINT` for the right, each with a 1px hairline below it, padding bottom 10px, margin bottom 20px.

Top signals list:

- An ordered editorial list of 3 signals, numbered in mono, not a tag cloud.
- Each item: flex row gap 16px, padding 14px 0, bottom border 1px solid hairline #E0D4BE, last item no bottom border.
- Number: mono-md, color accent #7A2230, format `01`.
- Signal title: serif-sm, Fraunces 17px weight 500, color ink #211B16.
- Signal line: below the title with 2px gap, body-sm, color ink secondary #5F564C, one sentence naming the evidence, for example which loves carry the signal.
- A category dot may appear before the signal line if the signal is category specific: a circle 7px in diameter, background in the category hex, inline with 8px gap to the text. Most signals are cross category and carry no dot.

Footer line inside the card:

- Margin top 36px, rule 1px solid hairline-strong #CBB99B, padding top 16px, flex row space between.
- Left: mono-sm, color ink tertiary #968A7D, text `PALATE · A TASTE ENGINE` plus the share identifier if one exists, format `PALATE · Nº 0042`.
- Right: the small seal, 28px version per Section 5.2, with no text beside it.

Actions outside the card:

- Below the card, margin top 24px, centered flex row gap 16px on desktop, stacked full width on mobile. Primary button `SHARE THIS CARD`, secondary button `PRINT OR SAVE PDF`, text action `START AGAIN` to the right on desktop and below on mobile.
- Share behavior copies a link and triggers the native share sheet where available. The visual state after a copy is a confirmation line in success color #4C4A2F, caption style, text `Link copied. Your card is live at the address above.` No toast, no modal designed separately, use this inline confirmation.
- Print stylesheet: `@media print` sets the page background to white-print #FFFFFF, hides the masthead, navigation, all actions, and everything except the taste card, removes the card shadow, keeps both card borders, sets card width to 100 percent of the printable area, and forces backgrounds to print with `print-color-adjust: exact` on the card and its children. Bars print at full width in their tokens.

Archetype reveal: the archetype block is the reveal moment of the whole product. Its motion is defined in Section 6. Visually, before reveal the card area shows a composed waiting state in the same card container: eyebrow `YOUR ARCHETYPE` in ink tertiary #968A7D, a line of Fraunces italic 20px in ink secondary #5F564C reading `Reading your loves...`, and the fingerprint tracks at full track color with no fills. Do not use a spinner inside the card.

### 5.8 Tags

- Tag at rest: inline flex, align center, height 28px, padding 0 10px, radius 999px, background transparent, border 1px solid hairline-strong #CBB99B, text label-sm at 11px, Source Sans 3 weight 600, letter spacing 0.08em, uppercase, color ink secondary #5F564C.
- Tag content: a single quality word or short phrase from the data, for example `SLOW BURN`, `HANDMADE`, `LATE NIGHT`. Maximum 18 characters per tag in the data, maximum 3 tags per item on a card, 4 on a featured recommendation.
- Selected or signal tag variant, used only for top signals when rendered as tags outside the taste card list: background accent-tint #F6E3DF, border 1px solid accent #7A2230, color accent-deep #5C1823.
- Tags are not interactive on cards. If a tag is used as a filter elsewhere, it follows the filter style of Section 5.3, not this pill style. Do not mix the two languages on one screen.
- No hash symbols in tags. No dot leaders. No icons inside tags.

### 5.9 Buttons

Buttons in Palate are square cornered, uppercase, and calm. There are exactly three button styles.

Primary button:

- Background accent #7A2230, text accent-on #FFFCF7, font label-md, Source Sans 3 13px weight 600 letter spacing 0.08em uppercase, height 52px, padding 0 28px, radius 0, border 1px solid accent #7A2230.
- Hover: background accent-deep #5C1823, border accent-deep #5C1823.
- Active: background accent-deep #5C1823, transform none.
- Disabled: background paper-deep #EBDFC9, border paper-deep #EBDFC9, text ink-faint #C9BBA6, cursor not allowed.
- Examples: `READ MY PALATE`, `SHARE THIS CARD`.

Secondary button:

- Background transparent, text ink #211B16, border 1px solid ink #211B16, same font, height, and padding as primary, radius 0.
- Hover: background ink #211B16, text paper #FAF6EE.
- Disabled: border hairline-strong #CBB99B, text ink-faint #C9BBA6, background transparent.
- Examples: `PRINT OR SAVE PDF`, `SEE A FRESH SET`.

Text action:

- Background transparent, border none, except a bottom border 1px solid hairline-strong #CBB99B, padding bottom 2px, font label-md, color ink #211B16, height auto.
- Hover: color accent-deep #5C1823, bottom border color accent #7A2230.
- Examples: `START AGAIN`, `CLEAR`, `CLEAR FILTERS`.
- Destructive text actions use error #9A2B1E for text and border on hover. Palate has no destructive button style.

Button rules: one primary button per section. Buttons never carry icons, except the share primary may carry the share SVG mark from Section 7 at 14px with 8px gap if the builder chooses, and if it does, all share buttons do. Sentence case is never used on buttons. Button text never wraps to two lines, shorten the label instead.

### 5.10 Masthead, navigation, links, and footer

Masthead:

- Height 64px, background paper #FAF6EE, bottom border 1px solid hairline #E0D4BE, padding 0 at the container padding. Flex row space between, align center.
- Wordmark left: the word `Palate` in Fraunces 500 at 24px, color ink #211B16, followed by a dot 6px in diameter in accent-bright #9A3542, baseline aligned, implemented as a span with the accent dot. No logo image, no icon beside it.
- Navigation right: two or three text links maximum, label-md, color ink secondary #5F564C, gap 32px, hover color ink #211B16. Example labels: `CATALOG`, `YOUR PICKS`, `TASTE CARD` as anchor links to page sections in the single page build.
- No search in the masthead, search lives in the catalog section. No account button, no avatar.

Prose links:

- Color ink #211B16, underline 1px solid hairline-strong #CBB99B, underline offset 3px. Hover: color accent-deep #5C1823, underline color accent #7A2230.

Footer:

- Margin top 96px desktop and 64px mobile, border top 1px solid hairline #E0D4BE, padding 32px 0 48px.
- Left: wordmark as in the masthead at 20px.
- Center or below on mobile: caption text in ink tertiary #968A7D, one line about the product, for example `Palate is a taste engine. Name what you love, get picks that know why.`
- Right: mono-sm ink tertiary #968A7D, text `BUILT AS A PORTFOLIO PIECE · 2026`.

### 5.11 Forms, states, and accessibility basics with visual consequences

- All interactive elements show focus with a 2px solid outline in focus-ring #7A2230, offset 2px, radius 0, when focused by keyboard. Mouse focus does not suppress this in the flagship build, consistency is simpler and more visible.
- Error text: body-sm, color error #9A2B1E, margin top 8px below the field, preceded by a 2px left rule in error #9A2B1E with 10px left padding on the text block. No red filled banner.
- Helper text: body-sm, color ink tertiary #968A7D.
- Minimum touch target: 44px height for all buttons and the loved action hit area, even where the visual element is smaller. The loved action hit area is the full action row segment, minimum width 120px.
- Contrast: body text is always ink #211B16 or ink secondary #5F564C on paper tokens. Ink tertiary #968A7D is used only for mono labels, captions, and fine print at 11px and above, never for body paragraphs.
- Reduced motion: honor `prefers-reduced-motion` by removing all transitions and reveals in Section 6, showing final states immediately.

---

## 6. Motion

Motion in Palate is slow, confident, and editorial. A page turning, not a toy springing.

### 6.1 Principles

- Durations: micro interactions 180ms, component state changes 240ms, reveals 600ms, the taste card reveal sequence totals 1400ms across staged elements. No duration below 120ms, no duration above 800ms for a single element.
- Easing: one curve for entrances and reveals, `cubic-bezier(0.22, 1, 0.36, 1)`. One curve for hover and state color changes, `ease-out`. No bounce, no elastic, no overshoot, no spring physics anywhere.
- Properties that may animate: opacity, background color, border color, width of progress and fingerprint fills, and a small vertical translation for reveals, maximum 12px.
- Properties that never animate: font size, letter spacing, layout position of the grid, card height, and the loved seal scale beyond the single stamp effect defined below.

### 6.2 The pick moment

When an item is loved:

- The seal stamps in: the seal starts at opacity 0 and scale 1.25, and settles to opacity 1 and scale 1.0 over 240ms with the entrance easing curve. This stamp is the one permitted scale animation in the product, and it is deliberately small and fast, like a hand stamp, not a bounce.
- Simultaneously, the card background color transitions to accent-tint #F6E3DF over 240ms with ease-out, and the border color transitions to accent #7A2230 over 240ms.
- The progress rule fill width transitions over 400ms with the entrance easing curve.
- When a love is removed, all of the above reverse at 180ms with ease-out, and the seal fades to opacity 0 with no scale.

### 6.3 Recommendation reveal

- On first appearance, the featured recommendation fades in from opacity 0 and translates from 12px below its final position to 0 over 600ms with the entrance easing curve.
- List rows follow with a stagger of 80ms per row, each using the same 600ms fade and rise. Stagger applies only on first reveal, never on filter changes or re renders.
- Curator notes do not animate separately from their recommendation. The note is part of the pick, not a popover.

### 6.4 Taste card reveal

The taste card reveal is a staged print coming into view, total 1400ms:

1. Card container: opacity 0 to 1 over 400ms, entrance easing.
2. Archetype name: opacity 0 to 1 and 12px rise over 600ms, delay 200ms.
3. Accent rule under the archetype: width 0 to 48px over 400ms, delay 500ms, entrance easing.
4. Fingerprint bars: each fill width from 0 to its value width over 700ms, delay starting at 600ms with an 80ms stagger per bar, entrance easing.
5. Top signals list: opacity 0 to 1 over 500ms, delay 900ms.
6. Footer and seal: opacity 0 to 1 over 400ms, delay 1100ms.

If the visitor has already seen the card in the session and returns to it, show it at rest with no replay. Replay is available only through the Start Again flow.

### 6.5 What never animates

- The masthead, the wordmark, and navigation.
- Exhibit numbers, category ticks, and ghost numerals.
- Text content changes, including count lines, which update instantly.
- Hover states on list rows, which change background color only with a 180ms color transition and no movement.
- The catalog grid layout itself. Filtering fades the grid container opacity from 0.4 to 1 over 240ms, items do not cascade, fly, or reorder with motion.
- Scroll behavior: use the browser default. No smooth scroll libraries, no parallax, no scroll triggered animations beyond the two reveals defined above, which trigger once when the element enters the viewport or when its data arrives, whichever is later in the build.

---

## 7. Iconography

Palate uses almost no icons. Its visual language is typographic ornaments, exhibit numbers, fine rules, and three small inline SVG marks. No emoji as icons, ever, in the interface, in empty states, in buttons, in tags, or in the taste card. No icon font. No stock icon set.

### 7.1 The three permitted SVG marks

All marks are inline SVG in the markup, stroke based, `fill: none`, `stroke-linecap: round`, `stroke-linejoin: round`, stroke width 1.5px unless stated, and colored only with tokens named in their entry. Do not add a fourth mark without updating this document.

1. **The seal ornament, the asterisk starburst.** Used inside the loved seal and as the taste card divider ornament. Construction: an SVG with viewBox `0 0 24 24`, containing 4 straight lines through the center at 0, 45, 90, and 135 degrees, each line from radius 3 to radius 9 from the center at 12, 12, plus a center circle of radius 1.5 with fill in the current stroke color and no stroke. In the seal it is drawn in accent-on #FFFCF7 at 16px. As the divider ornament it is drawn in accent #7A2230 at 14px.
2. **The search magnifier.** Used only in the search input. Construction: viewBox `0 0 24 24`, a circle centered at 10.5, 10.5 with radius 6.5, plus a line from 15.5, 15.5 to 20, 20. Stroke ink tertiary #968A7D at 16px display size.
3. **The share mark.** Optional on the share primary button only, per Section 5.9. Construction: viewBox `0 0 24 24`, three circles of radius 2.5 at 6, 12 and 18, 5 and 18, 19, connected by two lines from the left circle to each right circle. Stroke accent-on #FFFCF7 at 14px when on the primary button.

### 7.2 Typographic ornaments and numbering as iconography

- Exhibit numbers: `Nº` followed by a two digit number is the primary visual device of the catalog. The `º` character is part of the type, set in IBM Plex Mono with the number.
- Pick numbers: two digit mono numbers in recommendations and in top signals.
- Fine rules: 1px hairlines organize every section. A rule is an ornament with a job. Use rules instead of boxes, shadows, or icons to create structure.
- The middle dot `·` is the separator of Palate. It is used in label rows, count lines, meta lines, and the footer. Do not use slashes, pipes, or bullet characters as separators.
- The category tick: the 24px by 3px rectangle in a category hex is a mark, not a decoration. It appears in exactly the places listed in Section 3.3.
- The ghost numeral in a color field is typography as texture. It is never replaced with an illustration, an initial letter in a script font, or a pattern.
- Arrows: if a link needs direction, use the character `→` set in the same font as the link text at the same size, with 6px gap. This is the only arrow permitted, and it is typography, not an icon.

### 7.3 What iconography never does

- It never illustrates a category. There is no film strip, no vinyl record, no book, and no fork or plate drawing anywhere.
- It never illustrates an empty state, an error, or a success. Those states are type and rules only.
- It never appears in a tag, a filter, or a navigation link.

---

## 8. Anti Patterns: Forbidden List

The following are explicitly forbidden in any part of Palate, including marketing copy rendered on the page, placeholder content, loading states, and the share export. If a library or template default produces one of these, override it.

1. Purple or blue AI gradients, and any gradient at all on backgrounds, buttons, text, cards, charts, or color fields. Palate has no gradients. The only permitted color transitions are flat token to flat token over time in motion.
2. Glassmorphism: no translucent panels, no backdrop blur, no frosted surfaces.
3. The generic Tailwind demo look: no bright blue primary buttons, no gray 100 to gray 900 neutral scale as the visible palette, no rounded 12px or 16px cards with soft gray shadows, no Inter only type system, no centered hero with a pill badge above the headline.
4. Food app clip art energy: no illustrations of food, chefs, utensils, produce, or dining scenes, no hand drawn doodles, no sticker style graphics.
5. Rainbow charts: no multi hue chart palettes, no pie charts, no donut charts. The fingerprint is ink and oxblood bars only, per Section 5.6.
6. Emoji as icons or as decoration, anywhere. This includes the loved state, empty states, buttons, and the taste card.
7. Cramped marketplace grids: no 4 or 5 column catalog grids, no cards under 280px wide on desktop, no grid gap under 24px on desktop, no price style meta, no star ratings, no review counts.
8. Star ratings, heart counters, like counts, follower counts, or any social proof numbers on items. Taste in Palate is personal, not ranked by a crowd.
9. Dark mode. Palate is a paper product. Do not add a dark theme, a theme toggle, or dark media query adaptations beyond honoring reduced motion.
10. Bouncy, elastic, or playful motion, confetti, stampede animations, or animated mascots.
11. Script fonts, handwritten fonts, and novelty display fonts, including for the curator note. The human hand is conveyed by Fraunces italic and the seal, nothing else.
12. Stock photography placeholders, gray image boxes with mountain icons, and lorem ipsum. Color fields with ghost numerals are the placeholder language of Palate.
13. Modals for core flows, floating action buttons, toasts for confirmations, and sticky bottom checkout style bars.
14. Uppercase body copy, centered body paragraphs, and justified text. Body is left aligned, sentence case, ragged right.
15. Hashtags, at mentions, and social media icon rows on the taste card. Sharing is a button and a link, not a social bar.

---

## 9. Responsive Behavior

Breakpoints: mobile below 720px, tablet 720px to 1023px, desktop 1024px and above. Behavior is specified per component. Do not add a fourth breakpoint.

### 9.1 Global and type

- Container side padding: 24px mobile, 40px tablet, 64px desktop logic per Section 4.2 with the 1200px maximum.
- Type reductions on mobile below 720px only, tablet uses desktop sizes: display-xl becomes 44px, display-lg becomes 36px, display-md becomes 30px, display-sm becomes 24px, serif-lg becomes 20px, curator-note becomes 17px, body-lg becomes 17px. All other tokens are unchanged. Line heights and letter spacing are unchanged.
- The editorial offset collapses: headline and intro copy stack in one column on mobile and tablet, intro copy below the headline with 16px gap, hairline above the intro copy retained.
- Section separation: space-7 at 48px on mobile, space-9 at 96px on desktop, tablet uses 64px.

### 9.2 Catalog grid on narrow screens

- Tablet: 2 columns as in Section 4.3.
- Mobile: the grid becomes a single column list. Each card becomes a horizontal composition: color field shrinks to a left column 88px wide and full card height, with the ghost numeral at 32px and the category tick retained at the top of the field. Text area padding is 16px. Description is limited to 2 lines. The action row is retained in full, it is the point of the flow.
- Filter row on mobile: search full width on its own line, filters on a horizontally scrolling line below it with 20px gaps, count line below the filters.
- Progress rule and count on mobile: stacked, rule full width, count line left aligned below it with 8px gap.

### 9.3 Recommendations on narrow screens

- Featured surface padding becomes 20px. The inner grid stacks: color field full width at height 120px on top, text below with 20px gap. Title at the mobile display-md of 30px.
- List rows: the pick number moves above the title as its own line, mono-md, with 6px gap to the title. Row padding becomes 24px top and bottom.
- Curator note padding on mobile: 16px on all sides with the 2px left rule retained. Note text at 17px.

### 9.4 Taste card on narrow screens

- Card padding becomes 28px inside the inner frame, inner frame inset stays 10px.
- The two column body stacks in this exact order: archetype block, fingerprint, top signals. The divider ornament appears once, between the archetype block and the fingerprint, with 28px margins above and below.
- Fingerprint bars keep their full styling. Labels and values stay on one row, signal names may wrap to 2 lines, values never wrap.
- Top signals keep their numbered row structure at full width.
- Actions below the card stack full width in this order: primary share button, secondary print button, text action start again centered.
- Share export at 1200px by 630px does not use the mobile layout. It uses a fixed desktop composition at that canvas size regardless of the device that triggered the share.

### 9.5 Masthead and footer on narrow screens

- Masthead stays one row at 64px on all sizes. Navigation links reduce to two on mobile, `YOUR PICKS` and `TASTE CARD`, the catalog link is omitted on mobile because the catalog is the top section. Gap becomes 20px.
- Footer stacks in one column with 16px gaps, left aligned.

---

## 10. Sample Content Styling

This section shows exactly how four pieces of real sample content appear. The copy below is sample copy for styling purposes. The styling instructions around it are normative.

### 10.1 A catalog item

Sample data: exhibit number 07, category Movies, year 2016, title `Arrival`, creator `Denis Villeneuve`, description `A linguist is recruited to communicate with visitors whose language changes how she experiences time.`, tags `SLOW BURN`, `FIRST CONTACT`, `QUIET`.

How it appears, top to bottom:

- Color field block, height 120px, background #EBDFC9. Top left tick 24px by 3px in #35545C. Ghost numeral `07` bottom left in Fraunces 500 at 56px in `rgba(33, 27, 22, 0.10)`.
- Label row, margin top 16px. Left span `Nº 07` in IBM Plex Mono 11px weight 400 uppercase, letter spacing 0.04em, color #968A7D. Right side: `MOVIES` in Source Sans 3 12px weight 600 uppercase, letter spacing 0.10em, color #35545C, then a middle dot in #968A7D with 6px side gaps, then `2016` in IBM Plex Mono 11px, color #968A7D.
- Title `Arrival` in Fraunces 19px weight 500, line height 1.35, color #211B16, margin top 8px.
- Creator `Denis Villeneuve` in Source Sans 3 14px weight 400, color #5F564C, margin top 2px.
- Description in Source Sans 3 14px, line height 1.55, color #5F564C, margin top 10px, shown in full here because it fits 3 lines.
- Tags in a wrap row, gap 8px, margin top 14px. Each tag: height 28px, padding 0 10px, radius 999px, border 1px solid #CBB99B, text in Source Sans 3 11px weight 600 uppercase, letter spacing 0.08em, color #5F564C, background transparent.
- Action row, margin top 16px, top border 1px solid #E0D4BE, padding top 14px. Left: hollow circle 28px, border 1px solid #CBB99B, beside the text `LOVE IT` in Source Sans 3 13px weight 600 uppercase, letter spacing 0.08em, color #211B16, gap 10px between circle and text.

When this same item is loved, the differences are exactly these and no others: card border becomes 1px solid #7A2230, card text area background becomes #F6E3DF, the hollow circle is replaced by the 28px seal in #7A2230 with the starburst ornament in #FFFCF7, the action text becomes `LOVED` in #5C1823, the seal also appears at 36px in the color field top right, and the right side of the action row shows `IN YOUR PALATE` in IBM Plex Mono 11px uppercase, color #968A7D.

### 10.2 A curator note explanation

Sample context: featured recommendation, title `Past Lives`, note text `You loved Arrival for the way it lets a revelation arrive quietly, and In the Mood for Love is in your palate for longing held at a distance. Past Lives lives in exactly that space: two people, years apart, saying the unsaid very slowly.`

How it appears:

- Note container directly below the recommendation description, margin top 20px, background #F4EDDD, left rule 2px solid #7A2230, padding 18px top, 20px right, 18px bottom, 22px left, radius 0, no border on the other three sides.
- Eyebrow `WHY THIS, FOR YOU` in Source Sans 3 12px weight 600 uppercase, letter spacing 0.10em, color #5C1823, margin bottom 8px.
- Note text in Fraunces italic 400 at 18px, line height 1.55, color #211B16. Inside the italic text, the work titles `Arrival` and `In the Mood for Love` and `Past Lives` remain in Fraunces italic, they do not switch fonts, because the whole note is already italic serif prose.
- Attribution line below, margin top 10px, text `PALATE, FROM YOUR 6 LOVES` in IBM Plex Mono 11px weight 400 uppercase, letter spacing 0.04em, color #968A7D.

Note what is absent: no quotation marks around the note, no opening dash, no avatar, no stars, no confidence percentage, no box shadow, no rounded corners.

### 10.3 The archetype line

Sample archetype: name `The Slow Burner`, subtitle `You love tension that earns its release, in film, in music, and at the table.`

How it appears on the taste card:

- Eyebrow `YOUR ARCHETYPE` in Source Sans 3 12px weight 600 uppercase, letter spacing 0.10em, color #5C1823.
- Name `The Slow Burner` in Fraunces 64px weight 500, line height 1.02, letter spacing -0.02em, color #211B16, margin top 10px. On mobile the size is 48px by the taste card rule in Section 5.7 as applied through the display-lg token, with all other values unchanged.
- Accent rule: rectangle 48px wide by 3px high, background #7A2230, margin top 18px.
- Subtitle in Fraunces italic 400 at 20px, line height 1.45, color #5F564C, margin top 16px.
- Count line `READ FROM 6 LOVES · 4 CATEGORIES` in IBM Plex Mono 11px weight 400 uppercase, letter spacing 0.04em, color #968A7D, margin top 14px.

### 10.4 A fingerprint row

Sample signal: rank 1, label `Slow builds`, value 92.

How it appears:

- Label row: flex row, space between, baseline aligned. Left text `Slow builds` in Source Sans 3 14px weight 600, color #5F564C, sentence case. Right text `92` in IBM Plex Mono 13px weight 500, color #211B16.
- Bar row: margin top 6px, margin bottom 18px. Track: height 6px, width 100 percent, background #E7DCC8. Fill: height 6px, width 92 percent, background #7A2230 because this is rank 1, radius 0 on both track and fill.
- The next row, rank 2, is identical in every value except its label, value, width, and its fill background, which is #211B16. That single change from oxblood to ink is the entire color story of the chart.

---

## Appendix A: Implementation Checklist

Use this list to verify a build against this specification before calling it done:

- [ ] All colors in the stylesheet come from the token table in Section 3.7, with no additional hex values.
- [ ] Type is Fraunces, Source Sans 3, and IBM Plex Mono only, with the fallback stacks of Section 2.1.
- [ ] No gradient, no blur, no emoji icon, no script font, and no shadow exists outside the two shadows in Section 3.6.
- [ ] Every catalog item shows an exhibit number that does not change when filtered.
- [ ] The loved state is the oxblood seal with the starburst ornament, and no checkmark appears anywhere.
- [ ] Every recommendation carries a curator note in Fraunces italic on #F4EDDD with a 2px #7A2230 left rule.
- [ ] The fingerprint is horizontal bars, rank 1 in #7A2230, all others in #211B16, tracks in #E7DCC8, with no legend, axis, or gridlines.
- [ ] The taste card has the double frame, the accent rule under the archetype, the ornament divider, and a working print stylesheet.
- [ ] Buttons are square cornered, uppercase, and there is only one primary button per section.
- [ ] Motion uses only the durations and the easing curve in Section 6, and `prefers-reduced-motion` removes it.
- [ ] Mobile layouts match Section 9, including the horizontal catalog card and the stacked taste card order.

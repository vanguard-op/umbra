# Visual asset ledger

One section per asset family: the prompt block that produces it, then its slot table. A slot reads
`Pending` until its file exists at the recorded path, then it reads `Done`.

## brand — Brand Mark

**Source:** branding.md → Brand Mark & Logo System; Color Palette → `dusk-700`

**Prompt:**
```text
A flat 2D vector negative-space brand mark: a solid circular disc with a crescent cut from its lower right, so the remaining mass reads as a head and the void reads as the shadow it casts. The silhouette reads as a person with their shadow standing just behind them. Build it from two shapes only, a disc and a crescent cut joined at one tangent: compact and bold, reading as one closed silhouette with no interior detail at 16px. Solid brand violet (#4B3FBF) on a pure white (#FFFFFF) field, centered on a square 1:1 canvas with wide margins, 1024x1024 px master artboard. Flat vector only: no gradients, no shadows, no texture, no text, no mockups, no extra elements, no outer border.
```

**Variants:**
- **app-icon:** Center the mark at 76% occupancy on a square pure white #FFFFFF field that runs to the canvas edge; keep the silhouette and proportions; 1024x1024 px; flat 2D vector, no mask, no border, no text.
- **favicon:** Scale the mark uniformly to 64x64 px on pure white #FFFFFF; keep the silhouette and proportions.

| Slot | File | Status |
|---|---|---|
| master | brand/master.svg | Pending |
| app-icon | brand/app-icon.svg | Pending |
| favicon | brand/favicon.svg | Pending |

## navigation-icons — Iconography

**Source:** branding.md → Asset Style Guide → Iconography Direction; screens.md → Navigation Map

**Prompt:**
```text
A single horizontal sheet of five outlined navigation icons in this order: home, conversations, friends, activity, settings. Every icon is drawn on a 24x24 px grid with a 1.75 px stroke, round caps, and 2 px corner radius, sharing one style anchored to a disc and a crescent cut so the five read as one family; no icon carries detail that disappears at 16 px. Outlined only, single colour per icon, transparent background, no fills, no gradients, no text. The sheet is a row of five equal square cells, 120x24 px at base size. Draw the sheet in the default colour #4C4844 (warm dark grey); the active state is #6C5CE7 (violet) and the disabled state is #8C8781 (warm mid grey), each applied as a single-colour replacement.
```

| Slot | File | Status |
|---|---|---|
| set | navigation-icons/set.svg | Pending |

## empty-state — Illustration

**Source:** screens.md → Shared Assets; branding.md → Asset Style Guide → Illustration Direction

**Prompt:**
```text
Flat vector illustration in duotone: a single wooden chair standing alone in an empty room, with a long shadow stretching across the floor, showing that the space is ready for a plan. 4:3 frame, 1600x1200 px master, transparent background. Bold outline for the chair and its shadow, medium-weight forms for the room, fine detail only for wood and paper texture; no detail finer than 2 px at the rendered size. Two colours only: deep violet #4B3FBF and amber #D99A3D, with the background transparent. Flat vector with a fine paper grain. The chair is plain and unlabelled. No text, no gradients, no border, no extra furniture, no people. Avoid a crowded room and a sleeping person.
```

| Slot | File | Status |
|---|---|---|
| master | empty-state/master.png | Pending |

## shadow-introduction — Illustration

**Source:** screens/05-shadow-introduction.md → Declared Assets; branding.md → Asset Style Guide → Illustration Direction

**Prompt:**
```text
Flat vector illustration in duotone: one standing figure and a longer shadow that reaches toward a door, showing the shadow moving first. 4:3 frame, 1600x1200 px master, transparent background. Bold outline for the figure, the shadow, and the door, medium-weight forms for the room, fine detail only for paper texture; no detail finer than 2 px at the rendered size. Two colours only: deep violet #4B3FBF and amber #D99A3D, with the background transparent. Flat vector with a fine paper grain. No text, no gradients, no border, no second person. Avoid a mirror image.
```

| Slot | File | Status |
|---|---|---|
| master | shadow-introduction/master.png | Pending |

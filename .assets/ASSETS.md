# Visual asset ledger

One section per asset family: the prompt block that produces it, then its slot table. A slot reads
`Pending` until its file exists at the recorded path, then it reads `Done`.

## brand — Brand Mark

**Source:** branding.md → Brand Mark & Logo System; Color Palette → `dusk-700`

**Prompt:**
```text
A flat 2D vector pictorial brand mark: a head-and-shoulders figure standing at the left and the shadow it casts stretching away to the lower right, the two joined at the ground so they read as one closed silhouette. The silhouette reads as a person and their shadow. Draw it as two filled masses with freeform outlines, not geometric primitives: compact and bold, reading as a person at 16px with no interior detail. Solid brand violet (#4B3FBF) on a pure white (#FFFFFF) field, centered on a square 1:1 canvas with wide margins, 1024x1024 px master artboard. Flat vector only: no gradients, blur, drop-shadow effects, texture, text, mockups, or extra elements; no outer border.
```

**Variants:**
- **app-icon:** Center the mark at 76% occupancy on a square pure white #FFFFFF field that runs to the canvas edge; keep the silhouette and proportions; 1024x1024 px; flat 2D vector, no mask, no border, no text.
- **favicon:** Scale the mark uniformly to 64x64 px on pure white #FFFFFF; keep the silhouette and proportions.

| Slot | File | Status |
|---|---|---|
| master | brand/master.svg | Done |
| app-icon | brand/app-icon.svg | Done |
| favicon | brand/favicon.svg | Done |

## navigation-icons — Iconography

**Source:** branding.md → Asset Style Guide → Iconography Direction; screens.md → Navigation Map

**Prompt:**
```text
A single horizontal sheet of five outlined navigation icons in this order: home, conversations, friends, activity, settings. Every icon is drawn on a 24x24 px grid with a 1.75 px stroke, round caps, and 2 px corner radius, sharing one style anchored to a disc and a crescent cut so the five read as one family; no icon carries detail that disappears at 16 px. Outlined only, single colour per icon, transparent background, no fills, no gradients, no text. The sheet is a row of five equal square cells, 120x24 px at base size. Draw the sheet in the default colour #4C4844 (warm dark grey); the active state is #6C5CE7 (violet) and the disabled state is #8C8781 (warm mid grey), each applied as a single-colour replacement.
```

| Slot | File | Status |
|---|---|---|
| set | navigation-icons/set.svg | Pending |

## name-card — Illustration

**Source:** screens/05-shadow-introduction.md → Declared Assets; branding.md → Asset Style Guide → Illustration Direction

**Prompt:**
```text
Flat vector illustration in duotone: a blank name card, one portrait card with a 3:4 width-to-height ratio and corners rounded at about 6% of its width, standing alone in the frame. One ruled line runs across its upper half and a soft dark shape falls across its lower half as if cast from outside the frame. The ruled line is empty and is where a name will go, so the card reads as one name away. 4:3 frame, 1600x1200 px master, transparent background. Bold outline for the card, medium-weight forms, fine detail only for paper texture; no detail finer than 2 px at the rendered size. Two colours only: deep violet #4B3FBF and amber #D99A3D, with the background transparent. Flat vector with a fine paper grain. The card is unlabelled. No text, no gradients, no border. Avoid a person, a phone frame, a mirror image, a robot, and writing on the card.
```

| Slot | File | Status |
|---|---|---|
| master | name-card/master.png | Pending |

## empty-thread — Illustration

**Source:** screens/07-conversations.md → Declared Assets; branding.md → Asset Style Guide → Illustration Direction

**Prompt:**
```text
Flat vector illustration in duotone: two blank message cards, one on each side of the frame, with a clear empty gap of about one card-width between them. Each card is a portrait card with a 3:4 width-to-height ratio and corners rounded at about 6% of its width, carrying a short blank line at the top and a larger blank area below it; the gap between the two cards shows that no message has passed yet. 4:3 frame, 1600x1200 px master, transparent background. Bold outline for the two cards, medium-weight forms, fine detail only for paper texture; no detail finer than 2 px at the rendered size. Two colours only: deep violet #4B3FBF and amber #D99A3D, with the background transparent. Flat vector with a fine paper grain. Both cards are unlabelled. No text, no gradients, no border. Avoid a speech bubble, a full inbox, a tangled knot, a phone frame, and two cards touching.
```

| Slot | File | Status |
|---|---|---|
| master | empty-thread/master.png | Pending |

## empty-contact — Illustration

**Source:** screens/09-friends.md → Declared Assets; branding.md → Asset Style Guide → Illustration Direction

**Prompt:**
```text
Flat vector illustration in duotone: a blank contact card, one portrait card with a 3:4 width-to-height ratio and corners rounded at about 6% of its width, carrying an empty circular photo frame in its upper half and two short blank lines below it. The empty frame is where a profile photo will go, so the card reads as one friend away. 4:3 frame, 1600x1200 px master, transparent background. Bold outline for the contact card, medium-weight forms, fine detail only for paper texture; no detail finer than 2 px at the rendered size. Two colours only: deep violet #4B3FBF and amber #D99A3D, with the background transparent. Flat vector with a fine paper grain. The card is unlabelled. No text, no gradients, no border. Avoid a generic group icon, two people, a crowd, a phone frame, and writing on the card.
```

| Slot | File | Status |
|---|---|---|
| master | empty-contact/master.png | Pending |

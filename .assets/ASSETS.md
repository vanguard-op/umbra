# Assets

## brand — Brand Mark

**Source:** branding.md → Brand Mark & Logo System (the mark is informed by Brand Identity, Design Character, and the Design System); overview.md; screens/01-welcome.md; screens/19-admin-sign-in.md

**Prompt:**
```text
An abstract geometric brand symbol: two identical solid discs, side by side at the same height, overlapping so their shared centre becomes one tall, narrow, lens-shaped opening. That opening is fully transparent — a clean cut through both discs, large enough to stay open at the smallest icon size — and it is the only interior detail. The two outer edges are full and round, the weight is even and substantial with no stroke or outline, and the silhouette reads as one compact horizontal unit, wider than tall. The mark reads as two quiet presences sharing one room: composed, warm, precise, unhurried. Render it flat and crisp as scalable vector art in a single colour, #0B3A6E, on a fully transparent 1024x1024 square canvas, centred on both axes, the mark about 64% of the canvas wide, with clear empty margin on every side. No text, letters, numerals, or wordmark in the image; the accompanying name is set in a serif typeface outside the image and is never drawn here. No gradients, glow, shadow, texture, bevel, 3D, border, watermark, or background fill; one mark only, no mockup or presentation surface.
```

**Variants:**
- **app-icon:** Full-bleed #F5F3F1 square field; the mark in #0B3A6E centred at 76% of the icon width, the lens open to the field; square edges with no corner radius, since the platform applies its own mask.
- **favicon:** 64x64 canvas; #F5F3F1 square field, the mark in #0B3A6E at 84% of the width, the lens open to the field; widen the lens opening slightly so it stays open when the icon is drawn at 16 px, keeping the outer silhouette and weight unchanged.
- **dark:** Recolour the two discs to #8CC8EE; keep the form, the open lens, the proportions, and the transparent background, with no field added.

| Slot | File | Status |
|---|---|---|
| master | brand/master.svg | Done |
| app-icon | brand/app-icon.svg | Done |
| favicon | brand/favicon.svg | Done |
| dark | brand/dark.svg | Done |

## icon-set — Iconography

**Source:** branding.md → Asset Style Guide → Iconography Direction; screens.md → Screen Inventory and Navigation Map

**Prompt:**
```text
Draw a single row of five functional navigation icons as one vector sheet 120 pixels wide and 24 pixels high, divided into five equal 24 by 24 pixel cells with no visible cell borders. Left to right the icons are home, conversations, friends, activity, settings. All five are outlined, stroke-only drawings with no fill; 1.75-pixel stroke, round caps and round joins, corners rounded at 2 pixels.

Every icon draws to the same 24-pixel square with the same stroke weight and the same optical weight, so the five read as one set and stay legible at 20 pixels; keep each form simple enough to hold up at that size. Home is a house outline with a pitched roof and a simple doorway. Conversations is two overlapping rounded speech bubbles, the front one set lower and left. Friends is two shoulder-and-head profiles side by side, the second smaller and behind the first. Activity is a short log: three stacked horizontal lines, each with a small round dot at its left end. Settings is three horizontal slider tracks with a round knob on each, the knobs set at different positions.

Draw every icon in one colour, a warm near-black #4C4844, on a fully transparent background. The same drawing recolours for its other states: active #1F6FAE, disabled #D9D4CF. A state change is a recolour only, never a redraw or a change of weight. Flat vector, uniform stroke throughout, even arcs and clean right angles, no tapering, no double strokes, no filled shapes inside the outlines.

No text, no numbers, no labels, no icon titles, no sequencer numbers, no framing border, no background plate, no gradients, no shadows, no glows, no second colour, no reference grid, no guides, no mockup chrome.
```

**Variants:**
- **dark:** Same five icons in the same order and cells, same 24-pixel square, 1.75-pixel stroke, round caps and joins, 2-pixel corners, same 120 by 24 sheet: recolor for a dark surface, default #A9A4AC, active #6FB8E8, disabled #343139, transparent background, one colour per state, no change to form or weight.

| Slot | File | Status |
|---|---|---|
| set | icon-set/set.svg | Done |
| dark | icon-set/dark.svg | Done |

## name-card — Illustration

**Source:** screens/05-shadow-introduction.md → Declared Assets; branding.md → Asset Style Guide → Illustration Direction

**Prompt:**
```text
A flat vector illustration, 1600×1200 pixels, 4:3 landscape, rendered on a fully transparent background. Two elements only: an abstract software-agent presence and an empty name plate, with the plate as the focal point.

The agent is a compact, rounded, non-anthropomorphic form — a soft-edged digital orb, roughly one third of the frame width, floating to the left of center at mid height. It is built from an open bold ring with a single clean gap in its circumference, the gap facing the plate, enclosing a plain circular core. A second, thinner concentric line sits inside the ring. The open gap makes the form read as something unfinished and waiting to be completed, a tool with an empty slot rather than a character or a creature. No face, no features, no limbs, no appendages, no direction indicator that resembles a body.

The name plate stands to the right of the orb, slightly lower, a little wider than the orb, upright and tilted a few degrees toward it: a rounded rectangle on a short centered foot, its surface entirely empty and unprinted so it reads as a field waiting to be filled. A single fine curved line runs from the orb's open gap toward the plate's upper edge, carrying the attention from the waiting agent to the empty name slot in one restrained gesture. The plate holds the most visual weight in the composition; the orb attends to it.

Draw in flat shapes with no shading, no highlights, no depth, and nothing added to suggest a body or a cast shadow. Line weights follow one strict hierarchy: a bold line, 6 pixels wide at this size, draws the orb's outer ring and the plate's outline; a medium 3-pixel line draws the inner concentric ring, the plate foot, and the connecting curve; a fine 2-pixel line carries the paper-grain texture and edge detail, and no mark anywhere is smaller than 2 pixels. The orb's outer ring, inner ring, connecting curve, and all structural lines are #0B3A6E; the orb's core is filled #D9D4CF. The plate is filled #D9D4CF with a #0B3A6E outline and foot. A fine paper grain sits evenly over both fills at low opacity in #0B3A6E. Duotone only: #0B3A6E and #D9D4CF.

Frame the orb and plate as one centered group with generous transparent margin on every side, so the art can sit close above a text field and still read when scaled down to a small onboarding card. Its job is to show that this shadow has no name yet and to invite the owner to enter one.

No text, no letters, no numbers, no glyphs, no logo, no gradients, no drop shadows, no cast shadow, no background, no border, no second subject, no human figure, no face, no limbs, no furniture, no watermark, no photographic texture.
```

**Variants:**
- **dark:** Recolor to dark mode: the orb's rings, connecting curve, plate outline and foot, and the paper grain become #8CC8EE; the orb core and plate fill become #343139. Keep the form, composition, frame, 1600×1200 size, transparent background, and the 6/3/2-pixel line hierarchy unchanged.

| Slot | File | Status |
|---|---|---|
| master | name-card/master.svg | Done |
| dark | name-card/dark.svg | Done |

## empty-thread — Illustration

**Source:** screens/07-conversations.md → Declared Assets; branding.md → Asset Style Guide → Illustration Direction

**Prompt:**
```text
A flat vector illustration, 1600 by 1200 pixels, 4:3 landscape, on a fully transparent background with no fill or plate behind the subject.

The subject is two speech bubbles of equal size, one for each of two people, facing each other across a small open gap, drawn flat and straight-on with no perspective. The bubbles do not overlap and do not touch. The left bubble is filled solid warm light grey #D9D4CF and carries a bold outline in deep blue #0B3A6E. The right bubble is filled solid deep blue #0B3A6E, its own mass forming its bold edge. Each bubble has a short tail on the edge that faces the other, and the two tails point at each other but stop short, so the gap between them stays clear and empty. Both bubbles are blank inside: no words, no letterforms, no message lines, no dots. Centred in the gap, level with the tails, sits one small plus mark built from two even crossed strokes in deep blue #0B3A6E, flat in the same plane, with no enclosing circle and no disc behind it.

Place the pair on the horizontal centre of the frame, a little above the vertical centre, together spanning about 58 per cent of the width, leaving generous transparent margin on every side.

Line weight runs in one hierarchy. Bold 14 px closed contour around the light bubble, in #0B3A6E. Medium 7 px for the plus mark, in #0B3A6E. Fine 2 px for the paper grain. Round caps, round joins, single even strokes.

Texture is a fine paper grain: small 6 px specks scattered at low even density, #D9D4CF inside the blue bubble and #0B3A6E inside the grey bubble, thinning toward the shape edges so both fills still read flat at a glance.

One idea: a conversation that has not started yet, with one quiet invitation to begin.

It renders about 320 px wide above an empty conversation list, so it must hold as two bubbles and a small plus in one clean silhouette at that size, with no element or gap finer than 2 px.

No gradients, no shading, no highlight, no drop shadow, no glow, no background shape, no floor, no border, no frame. No text, no letters, no numerals, no watermark, no signature, no logo, no people, no faces, no second subject, no mockup, no photographic elements.
```

**Variants:**
- **dark:** keep the form, the two-bubble gap, the plus mark, the stroke hierarchy and the grain exactly as they are; swap the two colours wherever they appear — every #0B3A6E becomes #8CC8EE and every #D9D4CF becomes #343139 — on the same 1600 by 1200 transparent frame.

| Slot | File | Status |
|---|---|---|
| master | empty-thread/master.svg | Done |
| dark | empty-thread/dark.svg | Done |

## empty-friend — Illustration

**Source:** screens/09-friends.md → Declared Assets; branding.md → Asset Style Guide → Illustration Direction

**Prompt:**
```text
A single flat chat-interface panel drawn as a rounded speech bubble with a short tail at its lower left, centered slightly above the optical center of a 1600×1200 landscape frame (4:3), with clear open space beneath it and generous transparent margin on every side. The subject is digital interface geometry, not a physical room.

Flat vector illustration. A bold 10px outline in deep blue #0B3A6E traces the bubble and its tail, one empty circular avatar placeholder inside the bubble, and a solid invite button. Medium 5px #0B3A6E dashed lines outline one empty contact slot: a wide rounded rectangle in the lower half of the bubble. Fine detail never drops below 2px: a light paper grain of 2px flecks and short 2px hatch marks, #0B3A6E across the #D9D4CF panel and #D9D4CF across the #0B3A6E button.

The bubble is filled #D9D4CF, wide and calm in proportion, upright and square to the viewer. Centered in its lower area sits the dashed contact slot, empty. At the slot's left stands the hollow #0B3A6E circle, its inside left as bare panel with no face. At the slot's right is a solid #0B3A6E rounded-square button carrying a plus sign of two crossing 10px bars in #D9D4CF. Above the slot the bubble interior stays open, carrying only the paper grain, so the room reads as waiting with nothing in it.

Duotone flat fills with hard edges, #0B3A6E and #D9D4CF only, no gradients, no blended shading, no third color. Fully transparent background.

Empty-state illustration for a friends list with no accepted friend yet: a conversation space holding one empty contact slot and a plus affordance, standing above the screen's headline and invitation action.

No text, lettering, numbers, logo, watermark, or signature; no human figure or face; no background fill, border, or vignette; the bubble, the dashed slot, the empty circle, and the plus button are the whole composition.
```

**Variants:**
- **dark:** recolor the same roles: every #0B3A6E outline, dashed slot line, hollow avatar circle, and invite button becomes #8CC8EE; every #D9D4CF panel fill and plus bar becomes #343139; the paper grain flips to the opposing color so it stays visible (#8CC8EE flecks over the #343139 panel, #343139 flecks over the #8CC8EE button). Keep every shape, line weight, position, and the transparent background unchanged.

| Slot | File | Status |
|---|---|---|
| master | empty-friend/master.svg | Done |
| dark | empty-friend/dark.svg | Done |

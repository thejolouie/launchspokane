# Writing a guide

One file per guide in `content/guides/`. The file name is the address: `start-a-business-in-spokane.md` becomes `/guides/start-a-business-in-spokane/`.

```
title: How to start a business in Spokane: a step-by-step checklist
summary: One or two sentences for the card and search results.
date: 2026-12-12
updated: 2027-02-01        (optional, when revised)
category: Start            (Start, Resources, Grow or AI)
status: draft              (draft or published; only published goes live)
kit: start-a-business      (optional; a key from content/site.json kits)
checks:
- Each fact a person must confirm before publishing.
sources:
- Link text | https://official.page
---
Body in simple Markdown: ## and ### headings, paragraphs, - lists, 1. lists,
> one-line callouts, **bold**, *italic*, [links](https://...).
```

## Rules (these keep the site out of Google's spam bucket and worth reading)

- **Local and specific.** Every guide answers a question a Spokane owner actually searches, with Spokane names, places, fees and links. If it would read the same for any city, it isn't ready.
- **Facts come from the source.** Fees, rules and deadlines link to the agency's own page under `sources`. Anything not yet confirmed goes in `checks`.
- **A person checks before publishing.** Changing `status` to `published` means someone read every item in `checks` against its source. Then delete the `checks` list.
- **Kits only where they truly help.** At most one mention in the body, always saying Arcane Designer runs this site, and the guide must work without buying anything. The kit box at the bottom comes from `kit:`.
- **No invented examples, quotes or businesses.** Real Spokane examples need the owner's OK.
- Real apostrophes and quotes (’ “ ”). No HTML.

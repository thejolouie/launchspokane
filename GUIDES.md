# Writing a blog post

One file per post in `content/blog/`, named `YYYY-MM-DD-slug.md`. The date in the name and `date:` must match: that's the day it goes live. Same format as guides below, plus:

```
status: draft              (draft, or approved = goes live on its date)
answer: Two or three sentences that answer the title's question directly. Shown first, in yellow.
stats:
- Label | Value            (2 or 3 key figures; the first one goes on the cover graphic)
chart_title: What the bars show
chart:
- Label | number | shown text
chart_note: Where the numbers come from.
faq:
- Question? | Answer.      (3 or 4, the questions people type into Google or ask an AI)
```

## What makes a post AI-friendly

- The title is the question people actually search. The **answer** box answers it in the first lines.
- Headings are questions or plain statements, one idea each. Short paragraphs. Numbers with units and dates.
- Every fact links to its source. The FAQ becomes FAQPage structured data automatically.
- The build adds BlogPosting, Breadcrumb and Organization data, and lists every page in `/llms.txt` and `/llms-full.txt`.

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

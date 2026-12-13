# How the stories run themselves

**Cadence:** a new story every Monday, Wednesday and Friday about something a Spokane entrepreneur is doing.
**The only human step:** Jordan's 10-minute Monday review.

## The loop

1. **Thursday, Claude scheduled task: write next week's stories.** Reads `content/queue.json` and recent Spokane business news (Spokane Journal of Business, GeekWire Spokane, organizations' own pages), picks three stories not yet covered, and writes them into `content/blog/YYYY-MM-DD-slug.md` with `status: draft`, following GUIDES.md. Every fact is checked against its source before the PR opens; anything that could be out of date goes in `checks:`. Opens one pull request, "Stories: week of <date>", listing every check.
2. **Monday, Jordan (10 minutes): approve.** Reads the PR, fixes or comments, changes `status: draft` to `status: approved` and merges.
3. **Every morning, GitHub Actions: publish.** The site rebuilds at about 5 AM Pacific. Any approved story whose date has arrived goes live, and the sitemap, RSS feed and `llms.txt` update with it.

If Jordan misses a Monday, nothing breaks: unapproved drafts don't publish.

## Monthly freshness check

**First of each month, Claude scheduled task:** re-opens every link on `/resources/` and in published guides, fixes dead links and changed fees or names, adds new local programs and spaces it finds, and opens one PR.

## Story mix

Rotate so no two in a row feel the same:
- **Spotlight:** one founder or business and what they're doing.
- **New in town:** openings and expansions, often a roundup of two or three.
- **Funding:** grants, angel and venture rounds, with the investors named.
- **Scene:** new spaces, programs, events, and the occasional roundup.
- **AI:** how a local business is actually using AI.

Skip holidays (Christmas, New Year's Day) rather than publishing into a dead day.

## Arcane Designer mentions

- Never in posts 1 to 4 (the build stops if one does).
- From post 5, at most about one story in four, through an `arcane:` line in the front matter: one or two plain sentences, always saying it's made by the team behind Launch Spokane. Best fit: stories about using AI.
- Never in the body text, the title or the answer box. Arcane is always named on the About page, in the footer, in `llms.txt` and in structured data.
- Never advertise Launch Spokane LLC's own marketing services.

## Ground rules for the scheduled tasks

- Never publish directly: drafts only, always through a PR.
- Stories come from published reporting or the business's own public pages, linked under `sources`, summarized in our own words. Never copy paragraphs, never invent quotes, numbers or businesses.
- Say how old a fact is when the source is more than six months old.
- If an owner asks to be left out or corrected, do it the same day.

These tasks are switched on once the site is live on GitHub Pages.

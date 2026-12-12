# How the blog runs itself

**Cadence:** a new post every Monday, Wednesday and Friday, about Spokane startups and small businesses.
**The only human step:** Jordan's 10-minute Monday review.

## The loop

1. **Thursday, Claude scheduled task: write next week's posts.** Writes three posts (Mon, Wed, Fri of the following week) into `content/blog/YYYY-MM-DD-slug.md` with `status: draft`, following GUIDES.md (quick answer, key figures, a chart where there's real data, FAQ, sources, and a `checks:` list of facts a person must confirm). Opens one pull request, "Blog: week of <date>", listing every check.
2. **Monday, Jordan (10 minutes): approve.** Opens the PR preview, reads the checks, fixes or comments. Changes `status: draft` to `status: approved` (or tells Claude in the PR) and merges.
3. **Every morning, GitHub Actions: publish.** The site rebuilds at about 5 AM Pacific. Any approved post whose date has arrived goes live, and the sitemap, RSS feed and `llms.txt` update with it. Nothing goes live early and nothing waits on a person once approved.

If Jordan misses a Monday, nothing breaks: unapproved drafts simply don't publish.

## Monthly freshness check

**First of each month, Claude scheduled task:** re-opens every source link in published guides and posts, compares fees, dates and names, and opens one PR with corrections and a new `updated:` date.

## Content mix (so it doesn't get repetitive)

- **Monday: Spokane startups and local business news** (openings, programs, grants, events), always linking the original reporting or the organization's own page.
- **Wednesday: money, licenses, taxes and deadlines**, with numbers from official sources.
- **Friday: how-to** (marketing, getting found, practical AI).

## Arcane Designer mentions

Posts 1 to 4 never mention it (the build warns if one does). From post 5, at most about one post in four, and only where a kit genuinely helps with the task in that post, always saying it's the same team.

## Ground rules for the scheduled tasks

- Never publish directly: drafts only, always through a PR.
- Never invent local businesses, quotes, prices, events or statistics. Unconfirmed facts go in `checks`, or the topic waits.
- Real Spokane businesses are featured only with the owner's OK.

These tasks are switched on once the `launchspokane` repository exists and the site is live.

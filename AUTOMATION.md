# How guides get published (the system)

Goal: one or two genuinely useful local guides a week, with the only human step being Jordan's 10-minute Monday approval.

## The weekly loop

1. **Thursday, Claude scheduled task: draft.** Picks the next topic from `content/queue.json` (skipping any whose `needs` aren't met yet), researches it from official and local sources, writes `content/guides/<slug>.md` with `status: draft`, every unconfirmed fact listed in `checks`, and every source linked. Opens a pull request titled "Guide draft: <title>" with the checks list in the description, and removes the topic from the queue.
2. **Monday, Jordan (10 minutes): approve.** Opens the PR's preview, ticks through the `checks`, fixes or comments on anything wrong. When satisfied, changes `status: draft` to `status: published` (or tells Claude in the PR) and merges.
3. **On merge, GitHub Actions: publish.** Builds the site and deploys it. Sitemap and RSS update automatically.

## The monthly freshness check

**First of each month, Claude scheduled task: re-verify.** Re-opens every source link in published guides, compares fees, dates and names to what the guide says, and opens one PR with any corrections and a new `updated:` date. Also refreshes the events guide once it exists.

## Ground rules for the scheduled tasks

- Never publish directly: drafts only, always through a PR.
- Never invent local businesses, quotes, prices or events. If a fact can't be confirmed from a source, it goes in `checks` or the topic waits.
- Follow GUIDES.md.

These tasks are set up once the `launchspokane` repository exists and the site is live.

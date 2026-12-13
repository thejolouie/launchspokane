# launchspokane.com

A hub for Spokane's startup and small business scene: stories about what local entrepreneurs are building (Mon, Wed, Fri), a one-stop resources page, and guides. Made by the team behind Arcane Designer.

Static site, built by `tools/build.py` (Python standard library only) and published to GitHub Pages by `.github/workflows/pages.yml` on every push to `main`.

```
python3 tools/build.py            # what goes live: published guides only
python3 tools/build.py --drafts   # include drafts, with their fact-check boxes
python3 tools/build.py --preview  # drafts + relative links, to open the files directly
```

| Where | What |
|---|---|
| `content/site.json` | Name, contact email, Arcane Designer link |
| `content/resources.json` | Everything on /resources/ |
| `content/guides/*.md` | One file per guide (see GUIDES.md) |
| `content/blog/*.md` | Stories (Mon, Wed, Fri), go live on their date once approved |
| `content/queue.json` | Story leads waiting to be written |
| `content/archive/` | Old how-to drafts, not built |
| `static/` | CSS and images, copied as-is |
| `tools/hero.svg` | Home page illustration |
| `AUTOMATION.md` | How the blog drafts, approves and publishes itself |
| `static/img/brand/` | Jordan's original Launch Spokane logo files |

## Going live (one time)

1. Settings → Pages → Source: **GitHub Actions**.
2. Push to `main`; the site appears at `https://<user>.github.io/launchspokane/` (links assume the custom domain, so check it after step 3).
3. Settings → Pages → Custom domain: `launchspokane.com`, then at GoDaddy point DNS at GitHub Pages (A records 185.199.108.153, .109.153, .110.153, .111.153 and a `www` CNAME to `<user>.github.io`). This replaces the current Netlify site (A 75.2.60.5, www → launch-spokane.netlify.app). Leave the ImprovMX MX and SPF records alone. Tick **Enforce HTTPS** once the certificate is issued.

# LinkedIn Job Search Agent

Get a ranked shortlist of new LinkedIn jobs in your inbox every weekday morning.

You list the job titles, locations and salary you want in one file. GitHub then
runs the search for you each day, removes jobs you've already been sent or that
don't fit, scores the rest out of 100, and emails you the best ones.

- **Works for any field**, not just tech
- **Free to run**: no paid APIs, no AI calls and no LinkedIn login
- **Nothing to keep switched on**: it runs on GitHub Actions

An email looks like this:

```
Subject: Job Shortlist — 2026-08-25 | 3 A-tier, 7 B-tier

=== A-TIER ROLES (3) ===

[Score: 88] ExampleCorp — Platform Engineer
Location: Dublin, Ireland | Hybrid
Salary: €55,000 – €65,000
Apply: https://www.linkedin.com/jobs/view/…
```

**Contents:** [Setup](#setup) · [Everyday changes](#everyday-changes) ·
[Troubleshooting](#troubleshooting) · [How scoring works](#how-scoring-works) ·
[Extras](#extras) · [Privacy](#privacy) · [About scraping](#about-scraping)

---

## Setup

You only do this once. You'll need:

- a [GitHub](https://github.com) account
- a Gmail account to send the emails from
- [Python 3.11 or newer](https://www.python.org/downloads/) and
  [Git](https://git-scm.com/downloads) on your computer

### Step 1: Make your own private copy

1. At the top of this page on GitHub, click **Use this template → Create a new repository**.
2. Choose **Private**, because your copy will hold your email address, salary
   targets and job history.
3. Download your copy and open its folder (swap in your own names):

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPO.git
cd YOUR-REPO
```

Use the template button rather than **Fork**: a fork of a public repo can't be private.

### Step 2: Install

Run these inside the folder.

**Windows (PowerShell)**

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

If PowerShell says running scripts is disabled, run
`Set-ExecutionPolicy -Scope Process RemoteSigned` and try the second line again.

**Mac or Linux**

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

If you open a new terminal later, run the `activate` line again first.

### Step 3: Say what jobs you want

Your settings live in **`users/me/config.yaml`**. It comes filled in with
DevOps placeholders, so replace them using either method:

- **By hand:** open the file and edit it. Start with the fields below.
- **With an AI assistant:** fill in [onboarding_form.md](onboarding_form.md), then
  ask an assistant that can edit files (such as Claude Code) to create the config from it.

| Field | What to put |
|---|---|
| `name`, `email` | Your name, and where the shortlist should be sent |
| `role_keywords` | Job titles to search for |
| `tech_keywords` | Extra search terms, or `[]` for none |
| `tech_terms` | Skills you'd expect in a good job description |
| `role_titles` | Words a good job title contains |
| `core_tech_terms` | Words that prove a job is in your field: at least one must appear. Use `[]` to turn off |
| `excluded_role_terms` | Words in a job title that rule it out |
| `seniority`, `max_years_exp` | Your level, and the most experience a job may ask for |
| `regions` | Where to search, and your salary for each place |

Replace **all** the placeholder terms if you aren't in DevOps, or good jobs will
score badly. Every field is explained in
[users/example/config.yaml](users/example/config.yaml).

### Step 4: Try it without sending email

```bash
python orchestrator.py --dry-run
python send_morning_email.py --dry-run
```

The first command searches and scores, which takes a few minutes. The second
shows the email you would have received. If the jobs look wrong, adjust your
config and repeat, but leave a gap between searches so LinkedIn doesn't limit you.

### Step 5: Connect Gmail

Follow **[SETUP_EMAIL.md](SETUP_EMAIL.md)**, then come back here. By the end you
will have sent yourself a test email and added two secrets to your GitHub repo.

### Step 6: Upload your settings and test on GitHub

```bash
git add users/me/config.yaml
git commit -m "Add my job search settings"
git push
```

Then, in your repo on GitHub:

1. Open the **Actions** tab, and enable workflows if asked.
2. Choose **Daily Job Search → Run workflow**.
3. Leave `dry_run` unticked and click **Run workflow**.

A green tick means it worked. You'll get an email if any new jobs scored 60 or more.

### Step 7: Turn on the daily schedule

The schedule is off until you enable it. Open
`.github/workflows/job-search.yml` and remove the `# ` from these two lines:

```yaml
on:
  # schedule:
  #   - cron: '0 7 * * 1-5'
  workflow_dispatch:
```

so they look like this, with `schedule` lined up with `workflow_dispatch`:

```yaml
on:
  schedule:
    - cron: '0 7 * * 1-5'
  workflow_dispatch:
```

Commit and push that change. **You're done:** it now runs at 07:00 UTC, Monday to Friday.

---

## Everyday changes

Run `git pull` before editing on your computer, because each run saves your job
history to the repo. You can also edit files directly on GitHub.

| I want to… | Do this |
|---|---|
| Change what I search for | Edit `users/me/config.yaml` |
| Block a company | Add its exact name on a new line in `companies_to_avoid.md` |
| Run it now | **Actions → Daily Job Search → Run workflow** |
| Test without an email | The same, with `dry_run` ticked |
| Pause it | Put the `# ` back on the two schedule lines |
| Change the time | Edit the `cron` line (below) |

**Changing the time:** in `'0 7 * * 1-5'`, the first number is the minute, the
second is the hour and `1-5` means Monday to Friday. The time is always **UTC**,
so it shifts by an hour locally when the clocks change.
[crontab.guru](https://crontab.guru) can check your line. GitHub may start runs late.

---

## Troubleshooting

To see what happened, open the **Actions** tab, click the latest run, then
**scrape-and-email → Run job search pipeline**.

| What you see | What to do |
|---|---|
| `No credentials available` or `Token failed` | A Gmail secret is missing, wrong or expired. See [SETUP_EMAIL.md](SETUP_EMAIL.md#if-something-goes-wrong) |
| Green tick, no email | Check spam and the `email` in your config. If the log says `No new jobs today` or `No A/B-tier jobs`, there was nothing to send |
| `HTTP 429` | LinkedIn is limiting requests. The scraper waits and retries, but may miss some jobs. Use fewer keywords or regions |
| `0 jobs` scraped | Only the last 24 hours are searched. Try broader `role_keywords`, and check for `HTTP 429` |
| Nearly everything is skipped | Raise `max_years_exp`, or lower `min_salary` (`0` turns it off) |
| Good jobs score too low | Add to `tech_terms` and `role_titles`, and check `core_tech_terms` isn't too narrow |
| The wrong jobs get through | Add title words to `excluded_role_terms`, or phrases to `excluded_description_terms` |
| "Invalid workflow file" | Check the indentation in Step 7 |

If an email fails to send, its jobs are not marked as seen, so the next run can
pick them up again while they're still in LinkedIn's last-24-hours results.

---

## How scoring works

| What is scored | Points | Config fields |
|---|---|---|
| Role and skills match | 0–40 | `role_titles`, `tech_terms`, `core_tech_terms` |
| Salary | 15–25 (15 if not listed) | `min_salary`, `target_salary` |
| Experience level | 10–20 | `max_years_exp` |
| Remote or hybrid | 5–10 | none |
| Base points | 3 | none |
| Visa sponsorship bonus | 0–10 | `visa_signals`, `visa_large_mncs` |
| Preferred speciality bonus | 0–13 | `priority_role_titles`, `priority_tech_terms` |

| Tier | Score | Emailed? |
|---|---|---|
| **A** | 80 or more | Yes |
| **B** | 60–79 | Yes |
| **C** | 40–59 | No, but listed in the attached file |

Each email shows up to 20 jobs, best first. The attached
`candidates_scored.json` has every scored job, with a `match_reason` explaining its score.

**Jobs are skipped completely if** the company is on your avoid list, the title
has an excluded or too-senior word, the listed salary is below your minimum, it
needs too much experience, it contains an excluded phrase, it isn't in English,
or it's outside your `urban_centers` (if you set any).

---

## Extras

<details>
<summary><b>Run it for more than one person</b></summary>

1. Copy `users/example/config.yaml` to `users/<name>/config.yaml` and edit it.
2. Copy `.github/workflows/job-search.yml` to `<name>-job-search.yml` in the same folder.
3. In the new file, change the `name:` at the top, set `JOB_USER: <name>`, and use
   a different hour so the searches don't overlap.

All emails are sent from the same Gmail account.
</details>

<details>
<summary><b>Run it on your own computer instead of GitHub</b></summary>

After Steps 1–5, `python orchestrator.py` does a full run. To schedule it on Mac
or Linux, create the log folder with `mkdir -p logs`, then add this to your crontab:

```
0 7 * * 1-5  cd /path/to/repo && ./venv/bin/python orchestrator.py >> logs/morning.log 2>&1
```

On Windows, use Task Scheduler. These times are your local time, not UTC.
</details>

<details>
<summary><b>What each file does</b></summary>

| File | Purpose |
|---|---|
| `users/me/config.yaml` | **Your settings** |
| `users/example/config.yaml` | Explains every setting |
| `users/me/seen_jobs.json` | Jobs already handled, updated after each successful run |
| `companies_to_avoid.md` | Companies to skip |
| `onboarding_form.md` | Form an AI assistant can turn into your config |
| `SETUP_EMAIL.md` | Gmail setup guide |
| `.github/workflows/job-search.yml` | The GitHub Actions job and its schedule |
| `orchestrator.py` | Runs the whole process |
| `scrapers/linkedin.py` | Searches LinkedIn |
| `deduplicator.py` | Removes jobs you've already seen |
| `scorer.py` | Scores jobs |
| `send_morning_email.py` | Sends the email |
| `user_profile.py` | Loads your config |
| `config.py` | Limits and timings shared by all users |
</details>

---

## Privacy

- **Keep your copy private.** It holds your email address, salary targets and job history.
- **Never commit `credentials.json` or `token.json`.** Together they let someone
  send email as you. Git is already set to ignore them, along with PDF and Word files.

## About scraping

This uses the job listings LinkedIn shows to logged-out visitors. It may still
conflict with LinkedIn's Terms of Service, and it can stop working if LinkedIn
changes its site. Use it at your own risk, keep the built-in rate limits and
don't run it more than once a day. This project is not affiliated with LinkedIn.

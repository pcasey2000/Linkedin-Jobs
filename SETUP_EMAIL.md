# Connect Gmail

This is Step 5 of the [main setup](README.md#setup). It lets the tool send email
from your Gmail account. It's free, and you only do it once.

**Before you start:** finish Steps 1–4 of the README. The test email below uses
the results of the dry run in Step 4.

You'll create two files, then copy them to GitHub:

| File | What it is |
|---|---|
| `credentials.json` | Identifies your app to Google |
| `token.json` | Your permission for the app to send email |

> **Keep both files secret.** Don't share or commit them. Git already ignores them.

Google sometimes renames its menus, so labels may differ slightly from these.

## 1. Create a Google Cloud project

1. Open the [Google Cloud Console](https://console.cloud.google.com) and sign in.
2. Create a new project with any name, such as `job-search`, and make sure it's selected.
3. Go to **APIs & Services → Library**, search for **Gmail API** and click **Enable**.

## 2. Set up the consent screen and publish it

1. Go to **APIs & Services → OAuth consent screen** and click **Get started** if you see it.
2. Enter an app name and your email address, and choose **External** as the audience.
3. Finish the form, then open **Audience** and click **Publish app**.

> **Don't skip publishing.** While the app is in "Testing", Google expires your
> permission after 7 days and the daily emails stop. You don't need to submit
> the app for Google's verification for personal use.

## 3. Download `credentials.json`

1. Go to **APIs & Services → Credentials**.
2. Click **Create credentials → OAuth client ID**.
3. Choose **Desktop app** and click **Create**.
4. Click **Download JSON** straight away, as you may not be able to download it later.
5. Move the file into the project folder (next to `README.md`) and rename it to
   exactly `credentials.json`.

## 4. Give permission

In your terminal, in the project folder with `venv` active:

```bash
python send_morning_email.py --auth-setup
```

A browser window opens. Sign in with the Gmail account that should **send** the emails.

Google will probably warn that it hasn't verified the app. That's expected,
because the app is your own: click **Advanced**, then **Go to (your app name)**, and allow access.

You should see `OAuth setup complete`, and a new `token.json` in the folder.

## 5. Send a test email

```bash
python send_morning_email.py
```

This emails the results of your last dry run to the `email` in
`users/me/config.yaml`. Look for `Email sent successfully`, then check your
inbox and spam folder.

If it says `No A/B-tier jobs to email today`, nothing scored high enough to
send. Adjust your config and repeat the dry run.

## 6. Add the two secrets to GitHub

In your repo on GitHub, go to **Settings → Secrets and variables → Actions**.
Click **New repository secret** and add each of these:

| Name (exactly) | Secret |
|---|---|
| `GMAIL_CREDENTIALS_JSON` | Everything inside `credentials.json` |
| `GMAIL_TOKEN_JSON` | Everything inside `token.json` |

Open each file in a text editor and copy all of it, including the `{` and `}`.

**Done.** Go back to [Step 6 of the README](README.md#step-6-upload-your-settings-and-test-on-github).

---

## If something goes wrong

| What you see | What to do |
|---|---|
| `credentials.json not found` | Check the file is in the project folder with exactly that name. Windows may hide a doubled ending such as `credentials.json.json` |
| `candidates_scored.json not found` | Run `python orchestrator.py --dry-run` first |
| "Access blocked" in the browser | Publish the app (part 2), or add your Gmail address as a test user under **Audience** |
| An error saying the Gmail API is disabled or hasn't been used | Enable it (part 1), wait a few minutes and try again |
| It works on your computer but not on GitHub | Check both secret names, and paste the full contents of each file again |
| `Token failed`, or emails stopped arriving | Renew your permission (below) |

**To renew your permission:** check the app is published (part 2), repeat part 4,
then replace the `GMAIL_TOKEN_JSON` secret with the new contents of `token.json`.

<details>
<summary><b>Google Workspace: using a service account instead</b></summary>

The code also looks for a `service-account.json` file, and tries it first. The
GitHub workflow doesn't create this file, so it only applies to runs on your own
computer. It isn't available for personal Gmail accounts, and sending as a
Workspace user may need extra code. The steps above are recommended.
</details>

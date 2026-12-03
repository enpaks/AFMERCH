# Restock tracker — Water Reactive Shell Jacket

Checks https://fuentes.store/product/winter-jacket every 15 minutes on GitHub's
servers (free) and pushes an alert to your phone via ntfy when a size restocks.
You get **one alert per restock**, not one every 15 minutes.

## Setup (~10 minutes)

### 1. Phone app
Install **ntfy** (App Store / Google Play) → tap **+** → subscribe to topic:

    restock-a8ecdd4d95969345

(Keep this name private — anyone who knows it can see your alerts.)

### 2. GitHub repo
1. Sign up at github.com (free) → **New repository** → name it `restock-tracker`
   → choose **Public** → Create.
2. Click **uploading an existing file** and drag in `check_stock.py`, `README.md`,
   and the `.github` folder (it must end up at `.github/workflows/check.yml`).
   Commit.

### 3. Settings
In the repo: **Settings → Secrets and variables → Actions**
- **Secrets** tab → New secret: `NTFY_TOPIC` = `restock-a8ecdd4d95969345`
- **Variables** tab (optional) → `WATCH_SIZES` = e.g. `M,L` (leave unset = any size)

### 4. Test it
**Actions** tab → enable workflows if asked → **Restock check** → **Run workflow**
→ tick **Send a test notification** → Run. Your phone should buzz.
Run it once more without the box ticked; the log should list every size as `False` (sold out).

## Notes
- Public repo = unlimited free runs. Private repo works too, but change the cron
  to `*/30 * * * *` to stay inside the 2,000 free minutes/month.
- GitHub pauses schedules in repos with no activity for 60 days; the bot's commits
  only happen on stock changes, so re-enable from the Actions tab if it stops.
- If the store redesigns its page, the run will fail loudly and GitHub emails you.
- To stop: Actions → Restock check → **⋯ → Disable workflow**.

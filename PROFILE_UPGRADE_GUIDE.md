# GitHub Profile Upgrade Guide (`github.com/Rajsitaula`)

This folder is a complete, ready-to-push **GitHub Profile Repository** (`Rajsitaula/Rajsitaula`).
Follow these 5 quick steps to transform your entire GitHub profile from bare to standout.

---

## Step 1 — Create & Push the Special `Rajsitaula/Rajsitaula` Repo

1. Sign in to GitHub as **`Rajsitaula`**.
2. Click **`+` → New repository**.
3. Set **Repository name** to **`Rajsitaula`** (exact match with your username — GitHub will show a green banner: *"You found a secret!"*).
4. Set visibility to **Public** (required for a profile README).
5. Leave README/gitignore/license unchecked and click **Create repository**.
6. Push this folder to that repo:

```bash
cd /home/blackkspydo/data/raj-projects/github-redesign
git init -b main
git add .
git commit -m "feat: launch redesigned GitHub profile"
git remote add origin https://github.com/Rajsitaula/Rajsitaula.git
git push -u origin main
```

Refresh `https://github.com/Rajsitaula` — your new profile banner, bento cards, featured projects, tech stack, and metrics dashboard will appear immediately!

---

## Step 2 — Turn On the Daily Animations & Live Private-Aware Metrics

### A. Contribution Snake (1 click — no token needed)
The workflow `.github/workflows/snake.yml` runs automatically on your first push to `main`.
- Go to **Actions → Generate Contribution Snake** to verify it succeeded (takes ~30s).
- It creates an `output` branch containing your live light & dark contribution snake (automatically including your 467+ private + public contributions!).

### B. Live Private-Aware Metrics Dashboard (2 minutes — optional but awesome)
Right now `assets/metrics-light.svg` and `assets/metrics-dark.svg` are pre-populated with your real stats so your profile looks great on Day 1.
To let `.github/workflows/metrics.yml` automatically refresh your **true total repo count, monthly commit graph, and real language percentages across private repos** every night (without ever exposing private repo names):

1. Go to **GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)** → **Generate new token (classic)**.
2. Name it `profile-metrics`, check **`repo`** and **`read:user`**, and generate it.
3. In your `Rajsitaula/Rajsitaula` repo, go to **Settings → Secrets and variables → Actions → New repository secret**:
   - Name: `METRICS_TOKEN`
   - Secret: paste your token.
4. Go to **Actions → Refresh Profile Metrics & Assets → Run workflow**.

---

## Step 3 — Fix the "Popular Repositories" Section (Big Visual Impact!)

Right now, 31 of your 33 repos are private, so GitHub's **Popular repositories** box only shows `license-print-check` (HTML) and `ultimate-maze-paint-privacy` (HTML).

To make that section look 10x stronger:
1. Click **Customize your pins** on your profile page.
2. Consider making **2–4 clean projects public** (even small utilities, starters, or a portfolio site — e.g. `license-print-check`, a React/Next.js or PHP project, or `GlassDrift` when ready).
3. On every pinned public repo, add:
   - A crisp 1-line **Description**
   - 3–5 **Topics** (e.g. `typescript`, `react`, `php`, `rust`, `web`)
   - A short `README.md` with a screenshot or preview!
4. You can also **unpin** `ultimate-maze-paint-privacy` once you have 2–4 code repos public (it's already showcased cleanly as **Ultimate Maze Paint** in your Profile README's Featured Work cards!).

---

## Step 4 — Upgrade Your Left Sidebar

Click **Edit profile** on `github.com/Rajsitaula`:

- **Bio** (pick one and paste):
  - `Full-Stack Web Developer · B.S. CS @ University of the People · Building fast web apps, Rust tools & games`
  - `CS Student @ UoPeople | Full-Stack Web (TS/React/PHP) & exploring Rust & Kotlin | Shipping quietly`
- **Location**: `Nepal`
- **Website**: Add your portfolio link once you have one (even a GitHub Pages site at `https://rajsitaula.github.io`)
- **Social accounts**: Add **LinkedIn**, **X**, or **Email** alongside Instagram/Facebook if you want recruiters & dev collaborators to reach you easily.
- **Keep private contributions enabled**: Under your contribution graph → **Contribution settings → Private contributions** (already on — keep it on!).

---

## Step 5 — Easy Future Edits (10 Seconds!)

Everything in the custom SVGs is driven by **`profile.config.json`**:
- Want to swap a featured project, update your tagline, change the code card, or tweak a link?
- Edit `profile.config.json` (and the matching link in `README.md`) and either:
  - Push to `main` (GitHub Actions automatically regenerates all SVGs for you!), OR
  - Run locally:
    ```bash
    python3 scripts/generate_assets.py
    python3 scripts/generate_metrics.py
    ```

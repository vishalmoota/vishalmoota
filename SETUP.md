# Profile generation and publishing

## What is generated

`profile/render.py` creates the animated SVG cards in `dist/`. Dynamic statistics and contribution visualizations use GitHub GraphQL data; the checked-in cards are refreshed by Actions after the workflow runs. Before the first successful API refresh, live-data cards clearly indicate that their figures are not yet available.

The project cards link to the public repositories verified for VitalSense, CodeQuest and E-Placement Portal. The CodeQuest demo URL is taken from its GitHub repository homepage. No LinkedIn link is configured.

## Run locally

Requires Python 3.10+ and a GitHub token that can read public profile and contribution data. In PowerShell, set the token for the current terminal session and run:

```powershell
$env:GH_TOKEN = "YOUR_TOKEN"
python profile/render.py
```

Do not commit or share the token. The script uses only the Python standard library. If GitHub's API request fails, generation stops with an explicit error rather than writing fabricated statistics.

## GitHub Actions

The `Refresh profile cards` workflow:

- Runs daily at 02:37 UTC, on relevant pushes to `main`, or manually from **Actions → Refresh profile cards → Run workflow**.
- Uses the repository-provided `GITHUB_TOKEN` to query GitHub.
- Requests `contents: write` so it can commit generated SVGs; it needs no separately created secret.
- Commits only changed files under `dist/`.
- Uses Platane/snk to refresh the contribution snake from GitHub's contribution graph.
- Pins each third-party action to a verified commit SHA; update those SHAs deliberately when upgrading action versions.

If the workflow cannot push generated files, open **Settings → Actions → General → Workflow permissions**, allow read and write permissions, and save. No personal access token is required for Actions.

## Profile details to verify

- The workspace did not contain a resume, so the CGPA is omitted. To display the latest verified value, set the `cgpa` field in `profile/config.json` and regenerate the profile.
- Add a LinkedIn URL only if you want it displayed; none was available to verify.
- Project repository links and the CodeQuest live demo are already populated from public GitHub repository metadata.

## Publish after review

The workflow runs automatically after you push the updated profile files to `main`. Review the changes first, then:

```powershell
git status
git add README.md SETUP.md profile/config.json profile/render.py .github/workflows/profile-cards.yml dist
git commit -m "Redesign GitHub profile"
git push origin main
```

After the workflow completes, refresh the profile page to see the latest statistics and contribution assets.

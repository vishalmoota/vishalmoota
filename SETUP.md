# Profile generation and publishing

`profile/render.py` uses Python 3.10+ and Pillow (pinned in `requirements.txt`) to generate SVGs and contribution GIFs. It reads `profile/config.json` and queries GitHub GraphQL. Run with `GH_TOKEN` set in the environment:

```sh
python -m pip install -r requirements.txt
python profile/render.py
python scripts/validate_assets.py
python -m unittest discover -s tests -v
python -m py_compile profile/*.py scripts/*.py
```

A failed API query stops the refresh instead of fabricating data. GitHub Actions sets `PROFILE_REFRESH_AVATAR=1`, downloading the actual GitHub avatar and embedding it in the generated hero. If downloading fails, the generator preserves an existing embedded avatar, or falls back to an external image. The separate README avatar is a fallback for renderers that restrict SVG images. SVG motion and links may be restricted by GitHub or a client: important data and normal links are also in the README; SVGs have visible static states.

Generated profile visuals live in `profile-assets/` so they are preserved with the repository; the older `dist/` assets are left untouched. Static SVG alternatives remain available there without cluttering the README.

## Data definitions

- Repository count and stars: current public owned repositories, paginated; stars are summed over these repositories. Followers are the current profile count.
- Commits, pull requests and issues: GitHub contribution collection totals for the preceding 365 days, not all-time event counts. GitHub applies its contribution eligibility and visibility rules.
- Contributions: GitHub's calendar total for that rolling window. Heatmap and snake cell colors use GitHub's contribution levels. The activity chart sums daily counts by GitHub calendar week, including partial boundary weeks.
- Streaks: consecutive nonzero calendar days within the queried window; the longest is **window-limited**, not an all-time record. The current streak remains active if yesterday has contributions and today has none yet. Dates are those returned by GitHub's calendar.
- Languages: GitHub-reported byte counts aggregated across public owned repositories, including forks. These are not skill ratings. Language edges are limited to the first 100 per repository. C++ is displayed because it appears in a public fork, not as a claim of original work or proficiency.
- Falling blocks and the decorative animated snake use the same daily calendar; neither is a separate activity measure. The older `github-contribution-grid-snake.svg` is retained as an unrelated previous asset, but is no longer displayed or refreshed.

Data may change or be cached by GitHub. The checked-in statistics are snapshots, not live requests from the README.

## Animation preview

The technology and trophy GIFs and the contribution snake and block GIFs provide animation in clients where SVG motion is unavailable. The contribution GIFs are rebuilt from the same API calendar on every successful refresh. Each GIF currently contains 24 distinct looping frames. The technology and trophy GIFs are sampled from the translation animations in their SVGs; the ordinary SVGs are static fallbacks. These two GIFs contain static profile content and are not updated on the daily data refresh. If either design or its content changes, regenerate them with optional preview-only dependencies: Python Pillow and Node's `@resvg/resvg-js` (install outside this repository or in an ignored location), then run `python scripts/preview_animation.py` with `NODE_PATH` pointing at the installation. The script checks that rendered frames differ. SVG motion elsewhere uses SMIL and/or CSS; a static rendering remains readable. `scripts/validate_assets.py` decodes every README GIF and checks that multiple frames differ. Actual GitHub rendering should be checked after publication because image sanitization varies.

Technology logo artwork is vendored from Devicon 2.17.0 under the MIT license in `profile/icons/LICENSE`; individual marks are the property of their respective owners. No external icon service is needed to render the SVGs.

## GitHub Actions

The pinned workflow runs daily, manually, or on relevant pushes to `main`. It uses the automatically supplied `GITHUB_TOKEN` and `contents: write` to commit changed SVGs and contribution GIFs only. It installs the pinned Pillow dependency and runs both asset validation and unit tests before committing. Configure Actions to allow write access if required by repository settings. Generated-asset commits do not match the push path filters, avoiding a loop. No additional secret is required. Third-party actions are pinned to commit SHAs and should be periodically reviewed and upgraded.

## Details and review

Education, CGPA, leadership, email and LinkedIn come from the supplied resume. Project links and descriptions were checked against the public project repositories; the CodeQuest demo is its repository's listed homepage, not a guarantee of uptime. Competitive-programming cards deliberately show unconfigured states; enter verified handles in `profile/config.json` before regenerating. They do not fetch or infer statistics. The trophy finishes are purely decorative and do not represent placements. The hexagons describe personal milestones, not GitHub awards. No verified project screenshots were found; cards use original illustrations, not fabricated screenshots.

For an offline, first-frame preview of the entire README in section order, install optional `@resvg/resvg-js`, set `NODE_PATH`, and run `python scripts/build_preview.py`. External images are labeled rather than fetched in that preview. Run `python scripts/build_asset_catalog.py` with the same dependencies to render every SVG and sample GIF frames in a separate catalog.

Review the current branch and approve publication separately. Do not push or merge automatically.

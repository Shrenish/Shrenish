# Profile Telemetry Methodology

The visualizations in `assets/stats/` are generated automatically by [`scripts/generate_profile_metrics.py`](../scripts/generate_profile_metrics.py) via GitHub's GraphQL API and updated daily by [`.github/workflows/update-profile-metrics.yml`](../.github/workflows/update-profile-metrics.yml).

## Metric Definitions

- **Contributions (365d):** Total contributions reported by GitHub's `contributionsCollection.contributionCalendar.totalContributions` over the trailing 365 days. This includes commits, pull requests, issues, and code reviews—not commits alone.
- **Public Repositories:** Total public repositories owned by `Shrenish`, with a breakdown distinguishing original (`isFork: false`) repositories from forked (`isFork: true`) repositories.
- **Public Stars:** Sum of `stargazerCount` across original public repositories owned by `Shrenish`.
- **Followers:** Current GitHub follower count.
- **Languages:** Calculated from GitHub's `languages` byte counts across original (`isFork: false`) public repositories owned by `Shrenish`. Percentages reflect code volume in bytes, not proficiency.
- **12-Month Contribution Rhythm:** Monthly aggregation of daily contribution counts from the trailing 12 months of `contributionCalendar`.

## Failure Handling

If the GitHub API request fails or returns an error, the generator exits with a non-zero status before writing any files, preserving the last valid SVGs rather than displaying zeroed-out metrics.

# bfb-discord-feed

Posts BrainFMBench activity to the BrainFMBench Discord without repo admin access.

* `github_feed.py` every 30 min: PRs opened and merged, issues opened, releases, stars and forks on epics-lab/BrainFMBench, to #github-activity.
* `paper_feed.py` daily: new arXiv and bioRxiv papers on structural brain MRI foundation models, to #papers-and-news. Functional, diffusion and non brain MRI papers are filtered out.

The first run of each feed records what already exists and posts nothing. State lives in `state.json`, committed by the workflow.

## Setup

1. Create the repo `rlbachen/bfb-discord-feed` and push these files.
2. Discord: #github-activity already has the webhook "GitHub". Create a webhook in #papers-and-news (Edit Channel, Integrations, Webhooks).
3. Repo Settings, Secrets and variables, Actions: add `DISCORD_WEBHOOK_GITHUB` and `DISCORD_WEBHOOK_PAPERS` with the two webhook URLs.
4. Actions tab: run `discord-feed` once by hand with "Also run the paper feed" ticked to record the starting state.

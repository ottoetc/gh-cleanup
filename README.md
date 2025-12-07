# gh-cleanup

Interactively delete GitHub repositories you own.

## Setup

1. Create a GitHub Personal Access Token at https://github.com/settings/tokens
   - Select "Generate new token (classic)"
   - Required scopes: `repo`, `delete_repo`

2. Export the token:
   ```bash
   export GITHUB_TOKEN="ghp_your_token_here"
   ```

## Usage

```bash
# Preview what you'd delete (no actual deletions)
uv run gh_cleanup.py --dry-run

# Run for real
uv run gh_cleanup.py
```

Select repos by number using:
- Single: `1`
- Multiple: `1,3,5`
- Range: `1-5`
- Combined: `1-3,7,9-10`

Type `DELETE` to confirm deletion.

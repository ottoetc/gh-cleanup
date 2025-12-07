#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "requests>=2.28.0",
# ]
# ///
"""
GitHub Repository Cleanup Tool

Fetches your GitHub repos and lets you select which ones to delete.
"""

import os
import sys
import argparse
import requests


def get_token():
    """Get GitHub token from environment variable."""
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("Error: GITHUB_TOKEN environment variable not set.")
        print("Create a token at https://github.com/settings/tokens")
        print("Required scopes: repo, delete_repo")
        sys.exit(1)
    return token


def fetch_repos(token, username):
    """Fetch all repos owned by the user (excluding org repos)."""
    repos = []
    page = 1
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }

    while True:
        response = requests.get(
            "https://api.github.com/user/repos",
            headers=headers,
            params={
                "affiliation": "owner",
                "per_page": 100,
                "page": page,
            },
        )

        if response.status_code != 200:
            print(f"Error fetching repos: {response.status_code}")
            print(response.json().get("message", "Unknown error"))
            sys.exit(1)

        page_repos = response.json()
        if not page_repos:
            break

        # Filter to only repos owned by the user (not orgs)
        for repo in page_repos:
            if repo["owner"]["login"].lower() == username.lower():
                repos.append(repo)

        page += 1

    return repos


def get_username(token):
    """Get the authenticated user's username."""
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }
    response = requests.get("https://api.github.com/user", headers=headers)

    if response.status_code != 200:
        print(f"Error fetching user info: {response.status_code}")
        sys.exit(1)

    return response.json()["login"]


def display_repos(repos):
    """Display repos with numbers for selection."""
    print(f"\nFound {len(repos)} repositories:\n")

    for i, repo in enumerate(repos, 1):
        visibility = "private" if repo["private"] else "public"
        stars = repo["stargazers_count"]
        desc = repo["description"] or "No description"
        if len(desc) > 50:
            desc = desc[:47] + "..."

        print(f"  {i:3}. {repo['name']:<30} [{visibility}] {stars}* - {desc}")

    print()


def parse_selection(selection_str, max_num):
    """Parse user selection string into list of indices.

    Supports: single numbers (1), ranges (1-5), comma-separated (1,3,5),
    and combinations (1-3,5,7-9)
    """
    indices = set()

    for part in selection_str.split(","):
        part = part.strip()
        if not part:
            continue

        if "-" in part:
            try:
                start, end = part.split("-", 1)
                start = int(start.strip())
                end = int(end.strip())
                if 1 <= start <= max_num and 1 <= end <= max_num:
                    indices.update(range(min(start, end), max(start, end) + 1))
            except ValueError:
                print(f"Invalid range: {part}")
        else:
            try:
                num = int(part)
                if 1 <= num <= max_num:
                    indices.add(num)
            except ValueError:
                print(f"Invalid number: {part}")

    return sorted(indices)


def delete_repo(token, owner, repo_name, dry_run=False):
    """Delete a repository."""
    if dry_run:
        print(f"  [DRY RUN] Would delete: {owner}/{repo_name}")
        return True

    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }

    response = requests.delete(
        f"https://api.github.com/repos/{owner}/{repo_name}",
        headers=headers,
    )

    if response.status_code == 204:
        print(f"  Deleted: {owner}/{repo_name}")
        return True
    else:
        print(f"  Failed to delete {repo_name}: {response.status_code}")
        error_msg = response.json().get("message", "Unknown error")
        print(f"    {error_msg}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Delete GitHub repositories interactively"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview deletions without actually deleting",
    )
    args = parser.parse_args()

    if args.dry_run:
        print("=== DRY RUN MODE - No repos will be deleted ===\n")

    token = get_token()
    username = get_username(token)
    print(f"Authenticated as: {username}")

    print("Fetching repositories...")
    repos = fetch_repos(token, username)

    if not repos:
        print("No repositories found.")
        return

    display_repos(repos)

    print("Enter repo numbers to delete (e.g., 1,3,5 or 1-5 or 1-3,7,9-10)")
    print("Press Enter with no input to cancel.")

    try:
        selection = input("\nSelection: ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled.")
        return

    if not selection:
        print("No selection made. Exiting.")
        return

    indices = parse_selection(selection, len(repos))

    if not indices:
        print("No valid repos selected. Exiting.")
        return

    selected_repos = [repos[i - 1] for i in indices]

    print(f"\nYou selected {len(selected_repos)} repo(s) for deletion:")
    for repo in selected_repos:
        visibility = "private" if repo["private"] else "public"
        print(f"  - {repo['name']} [{visibility}]")

    if args.dry_run:
        print("\n[DRY RUN] The following repos would be deleted:")
        for repo in selected_repos:
            delete_repo(token, username, repo["name"], dry_run=True)
        return

    print("\nThis action is IRREVERSIBLE!")
    try:
        confirm = input("Type 'DELETE' to confirm: ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled.")
        return

    if confirm != "DELETE":
        print("Deletion cancelled.")
        return

    print("\nDeleting repositories...")
    success = 0
    failed = 0

    for repo in selected_repos:
        if delete_repo(token, username, repo["name"]):
            success += 1
        else:
            failed += 1

    print(f"\nDone! Deleted: {success}, Failed: {failed}")


if __name__ == "__main__":
    main()

import subprocess

def inspect_recent_deployments(limit: int = 15) -> dict:
    """Read-only inspection of recent local Git commits."""
    limit = max(1, min(limit, 30))

    try:
        result = subprocess.run(
            [
                "git", "log", f"-{limit}",
                "--date=iso-strict",
                "--pretty=format:%h|%ad|%an|%s"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode != 0:
            return {
                "status": "unavailable",
                "message": result.stderr.strip()
            }

        commits = []

        for line in result.stdout.splitlines():
            parts = line.split("|", 3)
            if len(parts) == 4:
                commits.append({
                    "commit": parts[0],
                    "date": parts[1],
                    "author": parts[2],
                    "message": parts[3]
                })

        return {
            "status": "success",
            "commits": commits,
            "warning": "Git history does not independently prove deployment."
        }

    except Exception as exc:
        return {"status": "error", "error": str(exc)}

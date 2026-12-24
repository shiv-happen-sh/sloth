from pathlib import Path

ALLOWED_DIRS = [
    Path.home() / "Desktop", #Path.home() returns the home directory of the user
    Path.home() / "Downloads",
    Path.home() / "Documents"
]

BLOCKED_NAMES = {
    ".env",
    ".git",
    ".ssh",
}

#A helper function that ensures the path being processed or accessed by the llm is not a restricted path and is safe to traverse. 
def resolve_safe_path(raw_path : str) -> Path | None:
    """
    [BETA]
    Expand '~', resolve symlinks and '..', and return the resolved Path only if it stays inside ALLOWED_DIRS and avoids BLOCKED_NAMES. Returns None if access should be denied.
    """
    try:
        resolved = Path(raw_path).expanduser().resolve()
    except(OSError, ValueError):
        return None

    for part in resolved.parts:
        if part in BLOCKED_NAMES:
            return None

    for allowed in ALLOWED_DIRS:
        allowed_resolved = allowed.resolve()
        if resolved == allowed_resolved or allowed_resolved in resolved.parents:
            return resolved

    return None


    

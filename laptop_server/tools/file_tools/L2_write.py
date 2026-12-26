from tools.file_tools.safety import resolve_safe_path

def write_file(path: str, content: str, overwrite: bool = False) -> dict:
    #RIGHT NOW THE ALLOWED DIRECTORIES ARE HARDCODED, FUTURE VERSIONS (IF THEY COME) WILL INCLUDE A BETTER WAY
    """Create a new text file and write content to it.

    Allowed directories: ~/Desktop, ~/Downloads, ~/Documents.
    Use '~' paths (e.g., '~/Desktop/notes.txt') for top-level user folders
    instead of relative paths. Does not overwrite existing files unless
    overwrite=True is explicitly passed.
    """
    target = resolve_safe_path(path)
    if target is None:
        raise PermissionError(
            f"Access denied: '{path}'. Allowed directories are ~/Desktop, ~/Downloads, and ~/Documents."
        )

    if target.exists() and target.is_dir():
        raise IsADirectoryError(f"Path is a directory, not a file: {target}")

    if target.exists() and not overwrite:
        raise FileExistsError(
            f"File already exists: {target}. Pass overwrite=True to replace it."
        )

    if not target.parent.exists():
        raise FileNotFoundError(
            f"Parent directory does not exist: {target.parent}"
        )

    target.write_text(content, encoding="utf-8")

    return {
        "status": "overwritten" if overwrite else "created",
        "path": str(target),
        "bytes_written": len(content.encode("utf-8")),
        "message": "File written successfully.",
    }

def append_to_file(path: str, content: str) -> dict:
    #RIGHT NOW THE ALLOWED DIRECTORIES ARE HARDCODED, FUTURE VERSIONS (IF THEY COME) WILL INCLUDE A BETTER WAY
    """Append text to the end of an existing text file.

    Allowed directories: ~/Desktop, ~/Downloads, ~/Documents.
    Use '~' paths (e.g., '~/Documents/todo.txt') for top-level user folders
    instead of relative paths. The file must already exist.
    """
    target = resolve_safe_path(path)
    if target is None:
        raise PermissionError(
            f"Access denied: '{path}'. Allowed directories are ~/Desktop, ~/Downloads, and ~/Documents."
        )

    if not target.exists():
        raise FileNotFoundError(f"File does not exist: {target}")

    if target.is_dir():
        raise IsADirectoryError(f"Path is a directory, not a file: {target}")

    with target.open("a", encoding="utf-8") as file:
        file.write(content)

    return {
        "status": "appended",
        "path": str(target),
        "bytes_appended": len(content.encode("utf-8")),
        "message": "Content appended successfully.",
    }

def replace_in_file(path: str, old_text: str, new_text: str) -> dict:
    #RIGHT NOW THE ALLOWED DIRECTORIES ARE HARDCODED, FUTURE VERSIONS (IF THEY COME) WILL INCLUDE A BETTER WAY
    """Replace an exact snippet of text inside an existing file.

    Allowed directories: ~/Desktop, ~/Downloads, ~/Documents.
    Use '~' paths (e.g., '~/Desktop/script.py') for top-level user folders
    instead of relative paths. Only replaces the text if old_text appears
    exactly once in the file, to avoid unintended edits.
    """
    target = resolve_safe_path(path)
    if target is None:
        raise PermissionError(
            f"Access denied: '{path}'. Allowed directories are ~/Desktop, ~/Downloads, and ~/Documents."
        )

    if not target.exists():
        raise FileNotFoundError(f"File does not exist: {target}")

    if target.is_dir():
        raise IsADirectoryError(f"Path is a directory, not a file: {target}")

    if not old_text:
        raise ValueError("old_text cannot be empty.")

    original_text = target.read_text(encoding="utf-8")
    match_count = original_text.count(old_text)

    if match_count == 0:
        raise ValueError("old_text was not found in the file.")

    if match_count > 1:
        raise ValueError(
            f"old_text appeared {match_count} times. Provide more surrounding context so it matches only once."
        )

    updated_text = original_text.replace(old_text, new_text, 1)
    target.write_text(updated_text, encoding="utf-8")

    return {
        "status": "updated",
        "path": str(target),
        "message": "Text replaced successfully.",
    }
import shutil
from pathlib import Path
from tools.file_tools.safety import resolve_safe_path

def create_directory(path: str) -> dict:
    """Create a directory (and any missing parent directories) inside the allowed root."""
    target = resolve_safe_path(path)

    if target is None:
        raise PermissionError(f"Access denied: '{path}' is outside allowed directories or blocked.")
    
    if target.exists():
        if target.is_dir():
            return {
                "status": "exists",
                "path": str(target),
                "message": "Directory already exists.",
            }
        raise ValueError(f"A file already exists at: {target}")

    target.mkdir(parents=True, exist_ok=True)

    return {
        "status": "created",
        "path": str(target),
        "message": "Directory created successfully.",
    }
 
def move_path(src: str, dst: str) -> dict:
    """Move a file or directory from src to dst inside the allowed root."""
    source = resolve_safe_path(src)
    if source is None:
        raise PermissionError(f"Access denied: '{src}' is outside allowed directories or blocked.")
    
    destination = resolve_safe_path(dst)
    if destination is None:
        raise PermissionError(f"Access denied: '{dst}' is outside allowed directories or blocked.")
    
    if not source.exists():
        raise FileNotFoundError(f"Source path does not exist: {source}")

    # If dst is an existing directory, move the source inside it
    # (keeping the original file/folder name)
    if destination.exists() and destination.is_dir():
        destination = destination / source.name

    # Prevent overwriting an existing file or folder
    if destination.exists():
        raise FileExistsError(f"Destination already exists: {destination}")

    # Make sure the destination's parent directory exists
    if not destination.parent.exists():
        raise FileNotFoundError(f"Destination parent directory does not exist: {destination.parent}")

    shutil.move(str(source), str(destination))

    return {
        "status": "moved",
        "src": str(source),
        "dst": str(destination),
        "message": "Moved successfully.",
    }


def rename_path(path: str, new_name: str) -> dict:
    """Rename a file or directory in place inside the allowed root."""
    source = resolve_safe_path(path)
    if source is None:
        raise PermissionError(f"Access denied: '{path}' is outside allowed directories or blocked.")
    
    if not source.exists():
        raise FileNotFoundError(f"Path does not exist: {source}")

    # Ensure new_name is just a name, not a path trying to jump folders
    clean_name = new_name.strip()
    if not clean_name or "/" in clean_name or "\\" in clean_name or clean_name in (".", ".."):
        raise ValueError(f"Invalid new name: '{new_name}'. Provide only a name, not a path.")

    destination = source.parent / clean_name

    destination = resolve_safe_path(str(destination))
    if destination is None:
        raise PermissionError(f"Access denied: '{clean_name}' is outside allowed directories or blocked.")
    
    if destination.exists():
        raise FileExistsError(f"Cannot rename: '{clean_name}' already exists in {source.parent}")

    source.rename(destination)

    return {
        "status": "renamed",
        "src": str(source),
        "dst": str(destination),
        "message": "Renamed successfully.",
    }

def copy_path(src: str, dst: str) -> dict:
    """Copy a file or directory from src to dst inside the allowed root."""
    source =resolve_safe_path(src)
    if source is None:
        raise PermissionError(f"Access denied: '{src}' is outside allowed directories or blocked.")
    
    destination =resolve_safe_path(dst)
    if destination is None:
        raise PermissionError(f"Access denied: '{dst}' is outside allowed directories or blocked.")

    if not source.exists():
        raise FileNotFoundError(f"Source path does not exist: {source}")

    # If dst is an existing directory, copy the source inside it
    # (keeping the original file/folder name)
    if destination.exists() and destination.is_dir():
        destination = destination / source.name

    # Prevent overwriting an existing file or folder
    if destination.exists():
        raise FileExistsError(f"Destination already exists: {destination}")

    # Make sure the destination's parent directory exists
    if not destination.parent.exists():
        raise FileNotFoundError(f"Destination parent directory does not exist: {destination.parent}")

    # Copy either a directory tree or a single file (preserving metadata)
    if source.is_dir():
        # Prevent copying a folder into itself (e.g., copy("a", "a/b"))
        if destination.resolve().is_relative_to(source.resolve()):
            raise ValueError("Cannot copy a directory into itself.")
        shutil.copytree(str(source), str(destination))
    else:
        shutil.copy2(str(source), str(destination))

    return {
        "status": "copied",
        "src": str(source),
        "dst": str(destination),
        "message": "Copied successfully.",
    }
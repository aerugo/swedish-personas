"""Inactive research implementations, imported only by explicit experiments.

No experiment runs, input files are read, or import paths are changed on import.
The helpers below are called explicitly by research drivers when freezing inputs.
"""


def archive_source_hashes(base=None):
    """Include archived implementations in a new experiment's frozen snapshot."""
    import hashlib
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    paths = [root / "experiments/__init__.py", *sorted(Path(__file__).parent.glob("*.py"))]
    return {**(base or {}), **{str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
                             for path in paths}}


def implementation_path(name):
    """Resolve an explicitly named archived helper or an unchanged source module."""
    from pathlib import Path

    if Path(name).name != name or not name.endswith(".py"):
        raise ValueError("Expected a Python implementation filename")
    root = Path(__file__).resolve().parents[2]
    archived = Path(__file__).parent / name
    return archived if archived.is_file() else root / "src" / name

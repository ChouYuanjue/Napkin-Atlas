"""Build a deterministic, self-contained portable site + source-workflow tooling ZIP."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import os
import tempfile

root = Path(__file__).resolve().parents[1]
dest = root / "site/downloads"
dest.mkdir(exist_ok=True)
root_files = [
    "README.md", "LICENSE", "serve.py", "Dockerfile", "compose.yml",
    "Dockerfile.builder", "Dockerfile.builder.dockerignore",
    ".dockerignore", "upstream.lock.json",
]
files = [
    f for d in ("site", "scripts", "docs") for f in (root / d).rglob("*")
    if f.is_file() and dest not in f.parents and "__pycache__" not in f.parts
    and f.suffix != ".pyc"
]
files.extend(root / name for name in root_files)
files.sort(key=lambda f: f.relative_to(root).as_posix())
for f in files:
    if not f.is_file() or f.is_symlink():
        raise RuntimeError(f"Portable input missing or is a symlink: {f.relative_to(root)}")
names = ["NapkinAtlas/" + f.relative_to(root).as_posix() for f in files]
if len(set(names)) != len(names):
    raise RuntimeError("Duplicate portable archive member")
with tempfile.NamedTemporaryFile(dir=dest, prefix=".napkin-", suffix=".tmp", delete=False) as placeholder:
    staging = Path(placeholder.name)
try:
    with ZipFile(staging, "w", ZIP_DEFLATED, compresslevel=5) as z:
        for f, name in zip(files, names):
            # Fixed timestamps and modes: no local mtime/path leakage or transfer-time variation.
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, f.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=5)
    with ZipFile(staging) as z:
        if z.namelist() != names or z.testzip() is not None:
            raise RuntimeError("Portable archive integrity check failed")
    os.chmod(staging, 0o644)
    os.replace(staging, dest / "napkin-atlas.zip")
finally:
    staging.unlink(missing_ok=True)
print("Portable ZIP ready:", dest / "napkin-atlas.zip")

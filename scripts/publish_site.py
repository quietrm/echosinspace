"""Publish the static Echoes in Space files. The compost workflow owns its own directory."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
from urllib.request import Request, urlopen


def publish():
    key = os.environ.get("NEOCITIES_API_KEY")
    if not key:
        raise SystemExit("Set the NEOCITIES_API_KEY repository secret.")
    headers = {"Authorization": "Bearer " + key, "User-Agent": "Echoes in Space publisher"}
    request = Request("https://neocities.org/api/list", headers=headers)
    with urlopen(request, timeout=30) as response:
        listing = json.load(response)
    if listing["result"] != "success":
        raise SystemExit("Unable to read the Neocities inventory.")
    remote = {row["path"]: row["sha1_hash"] for row in listing["files"] if not row["is_directory"]}

    root = Path("site")
    if not (root / "index.html").is_file():
        raise SystemExit("Missing site/index.html")
    files = sorted(root.rglob("*"))
    if any(path.is_symlink() for path in files) or any((root / name).exists() for name in ("idea-compost", "compost-bin")):
        raise SystemExit("Keep site files self-contained and compost entries in compost-entries/.")
    # Update assets before the homepage that points to them.
    files.sort(key=lambda path: path == root / "index.html")
    for path in files:
        if not path.is_file():
            continue
        name = path.relative_to(root).as_posix()
        digest = hashlib.sha1(path.read_bytes()).hexdigest()
        if digest == remote.get(name):
            continue
        with path.open("rb") as source:
            result = subprocess.run(
                ["curl", "--silent", "--show-error", "--fail-with-body", "--max-time", "120",
                 "--header", "Authorization: Bearer " + key,
                 "--form", name + "=@-;filename=upload", "https://neocities.org/api/upload"],
                stdin=source, capture_output=True,
            )
        if result.returncode or json.loads(result.stdout).get("result") != "success":
            raise SystemExit(f"Upload failed for {name} (curl status {result.returncode}).")
        print("Published", name)


if __name__ == "__main__":
    publish()

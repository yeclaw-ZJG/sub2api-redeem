#!/bin/sh
# Run from the unpacked kit: sh build.sh /path/to/sub2api
# This only prepares source and builds a local image. No release or push.
set -eu
if [ "$#" -ne 1 ] || [ ! -d "$1" ]; then
    echo "Usage: sh build.sh /path/to/sub2api" >&2
    exit 2
fi
KIT=$(CDPATH= cd -P -- "$(dirname -- "$0")" && pwd)
SOURCE=$(CDPATH= cd -P -- "$1" && pwd)
IMAGE=yeclaw-redeem:0.2.32-r1
command -v python3 >/dev/null
command -v docker >/dev/null
docker info >/dev/null
python3 - "$SOURCE" <<'PY'
from pathlib import Path
from hashlib import sha256
import sys
src = Path(sys.argv[1])
for f, expected in {
    "Dockerfile": "86aad96ab4f3164cc6768d64c1d59820554305632a981ac30219a4fda9a2b81b",
    ".dockerignore": "92d7bef819acf5536be8a674776e0a5dc2659b30223cc1d29ca4e42359433c52",
    "deploy/docker-entrypoint.sh": "7d3f1f532fcdefc0f405b37fb6caafa330dfcc7c531ad8bf51fcd48dad54a0b3",
}.items():
    file = src / f
    if file.resolve() != file or not file.is_file() or sha256(file.read_bytes()).hexdigest() != expected:
        sys.exit(f"Build guard failed on {f}. Check the upstream release and use LF line endings.")
for file in (src / "backend/migrations").glob("*.sql"):
    if file.is_symlink() or b"\r" in file.read_bytes():
        sys.exit(f"Expected regular LF-only migrations. Check {file.name}.")
PY
python3 "$KIT/install.py" check --source "$SOURCE"
python3 "$KIT/install.py" apply --source "$SOURCE"
python3 "$KIT/install.py" verify --source "$SOURCE"
DOCKER_BUILDKIT=1 docker build --build-arg VERSION=0.2.32-yeclaw-redeem.1 \
    --build-arg COMMIT=998890b-redeem.1 -t "$IMAGE" "$SOURCE"
docker image inspect --format '{{.Id}}' "$IMAGE"
echo "Local image built: $IMAGE. Follow README.md before rollout."

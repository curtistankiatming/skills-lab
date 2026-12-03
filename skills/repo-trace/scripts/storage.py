"""Git snapshots and privately staged, checksummed Repo Trace caches."""
from contextlib import contextmanager
import errno
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import subprocess
import sys
import time

VERSION = "0.2.3"
KIT = Path(__file__).resolve().parent
MAX_BLOB = 2 * 1024 * 1024
MAX_TOTAL = 256 * 1024 * 1024
MAX_FILES = 100_000
SKIP_DIRS = frozenset({
    ".git", ".gradle", ".next", ".nuxt", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".tox", ".venv", "__pycache__", "bower_components", "build", "coverage", "dist",
    "generated", "node_modules", "obj", "site-packages", "target", "third_party",
    "third-party", "vendor", "vendored", "venv",
})
LOCKS = frozenset({
    "go.sum", "npm-shrinkwrap.json", "package-lock.json", "pnpm-lock.yaml",
    "pubspec.lock", "bun.lockb", ".terraform.lock.hcl",
})
SUFFIXES = (".lock", ".min.js", ".min.css", ".js.map", ".css.map", ".generated.cs", ".g.cs",
            ".pb.go", "_pb2.py", "_pb2_grpc.py", ".designer.cs", ".bundle.js")
GIT_ENV = {k: v for k, v in os.environ.items() if k not in {
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_INDEX_FILE",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE",
}}
GIT_ENV.update(GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, "--literal-pathspecs", *args], env=GIT_ENV)


def checkout_root(repo):
    raw = git(repo, "rev-parse", "--show-toplevel").removesuffix(b"\n")
    return Path(os.fsdecode(raw)).resolve()


def checkout_git_dir(repo):
    raw = git(repo, "rev-parse", "--absolute-git-dir").removesuffix(b"\n")
    return Path(os.fsdecode(raw)).resolve()


def user_state_dir(variable):
    override = os.environ.get(variable)
    if override:
        return Path(override).expanduser()
    profiles = variable == "SRCNAV_PROFILES"
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", ""))
        if not root.is_absolute():
            root = Path.home() / "AppData" / "Local"
        return root / "repo-trace" / ("profiles" if profiles else "cache")
    root = Path(os.environ.get("XDG_STATE_HOME" if profiles else "XDG_CACHE_HOME", ""))
    if not root.is_absolute():
        if sys.platform == "darwin":
            root = Path.home() / "Library" / ("Application Support" if profiles else "Caches")
        else:
            root = Path.home() / (".local/state" if profiles else ".cache")
    directory = root / "repo-trace"
    return directory / "profiles" if profiles else directory


def external_state_dir(repo, variable, *, git_dir=None):
    """Keep user state outside the installed skill, the checkout and its Git metadata."""
    directory = user_state_dir(variable).resolve()
    skill = KIT.parent if KIT.name == "scripts" else KIT
    if directory.is_relative_to(skill):
        raise ValueError(f"place {variable} outside the installed skill")
    if KIT.is_relative_to(repo) or directory.is_relative_to(repo):
        raise ValueError(f"place the kit and {variable} outside the target checkout")
    if git_dir is None:
        git_dir = checkout_git_dir(repo)
    raw = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir").removesuffix(b"\n")
    common = Path(os.fsdecode(raw)).resolve()
    if any(path.is_relative_to(git_root) for path in (directory, KIT) for git_root in (git_dir, common)):
        raise ValueError(f"place the kit and {variable} outside the repository's Git directories")
    return directory


def normalize_prefix(value):
    path = PurePosixPath(value)
    if not value.strip() or path.is_absolute() or ".." in path.parts:
        raise ValueError("path prefixes must be relative to the repository root")
    return path.as_posix()


def matches(path, prefixes):
    return any(pre == "." or path == pre or path.startswith(pre + "/") for pre in prefixes)


def selected(repo, commit, includes, excludes, *, within=()):
    files = {}
    total = 0
    tree = git(repo, "ls-tree", "-rzl", "--full-tree", commit)
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        meta, raw = entry.split(b"\t", 1)
        mode, _, oid, size = meta.split()
        if mode not in (b"100644", b"100755") or int(size) > MAX_BLOB:
            continue
        try:
            path = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if within and not matches(path, within):
            continue
        if (includes and not matches(path, includes)) or matches(path, excludes):
            continue
        parts = path.lower().split("/")
        if (set(parts[:-1]) & SKIP_DIRS or parts[-1] in LOCKS or parts[-1].endswith(SUFFIXES)):
            continue
        files[path] = oid.decode("ascii")
        total += int(size)
        if len(files) > MAX_FILES or total > MAX_TOTAL:
            raise ValueError("snapshot exceeds the file-count or size limit; narrow it with --include/--exclude")
    return files


@contextmanager
def blobs(repo):
    """Keep one Git process for a sequence of individual, size-bounded blob reads."""
    with subprocess.Popen(["git", "-C", repo, "cat-file", "--batch"], env=GIT_ENV,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        def read(oid):
            proc.stdin.write(oid.encode("ascii") + b"\n")
            proc.stdin.flush()
            header = proc.stdout.readline().split()
            if len(header) != 3 or header[:2] != [oid.encode("ascii"), b"blob"]:
                raise ValueError(f"Git blob {oid} is unavailable")
            size = int(header[2])
            if not 0 <= size <= MAX_BLOB:
                raise ValueError("unexpected Git blob size")
            data = proc.stdout.read(size)
            if len(data) != size or proc.stdout.read(1) != b"\n":
                raise ValueError("incomplete Git blob")
            return data

        try:
            yield read
        finally:
            proc.stdin.close()
            proc.wait()


def selected_for_profile(repo, commit, profile, includes=(), excludes=()):
    """Apply both include scopes and the union of their exclusions before size checks."""
    requested = sorted(set(map(normalize_prefix, includes)))
    skipped = sorted(set(profile["exclude"]).union(map(normalize_prefix, excludes)))
    return selected(repo, commit, requested, skipped, within=profile["include"])


def snapshot(args, profile):
    repo = checkout_root(args.repo)
    cache = external_state_dir(repo, "SRCNAV_CACHE")
    commit = git(repo, "rev-parse", "--verify", "--end-of-options", args.rev + "^{commit}").decode().strip()
    includes = sorted(set(map(normalize_prefix, args.include)))
    excludes = sorted(set(map(normalize_prefix, args.exclude)))
    files = selected_for_profile(repo, commit, profile, includes, excludes)
    identity = [VERSION, str(repo), commit, files, profile, includes, excludes, list(sys.version_info[:3]),
                sys.platform, sqlite3.sqlite_version]
    key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode("utf-8"))
    for name in ("adapt.py", "ask.py", "batch.py", "code_context.py", "storage.py", "graph_worker.py", "requirements.lock"):
        key.update(bytes.fromhex(checksum(KIT / name)))
    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    return repo, commit, files, cache / key.hexdigest()


@contextmanager
def lock(path):
    with path.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            if path.stat().st_size == 0:
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            while True:
                try:
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError as exc:
                    if exc.errno not in (errno.EACCES, errno.EDEADLK, errno.EAGAIN):
                        raise
                    time.sleep(.1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def clear(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def checksum(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def ensure(root, filename, build):
    stage = root.with_suffix(".building-" + root.suffix.lstrip("."))
    clear(stage)
    try:
        if (root / "ready").read_text(encoding="ascii") == checksum(root / filename):
            return "hit"
    except (OSError, UnicodeError):
        pass
    stage.mkdir(mode=0o700)
    try:
        build(stage)
        (stage / "ready").write_text(checksum(stage / filename), encoding="ascii")
        clear(root)
        stage.rename(root)
    finally:
        clear(stage)
    return "built"

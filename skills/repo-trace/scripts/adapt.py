"""Inspect a committed checkout and register a local navigation profile for it."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path, PureWindowsPath
import shlex
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from storage import GIT_ENV, KIT, checkout_git_dir, checkout_root, external_state_dir, git, lock, normalize_prefix


def profile_path(repo):
    git_dir = checkout_git_dir(repo)
    directory = external_state_dir(repo, "SRCNAV_PROFILES", git_dir=git_dir)
    stat = git_dir.stat()
    identity = [os.path.normcase(repo), os.path.normcase(git_dir)]
    if stat.st_ino:
        identity.extend([stat.st_dev, stat.st_ino])
    key = hashlib.sha256(json.dumps(identity, ensure_ascii=True).encode("ascii")).hexdigest()
    return directory / (key + ".json")


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate profile field {key!r}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)


def checked_profile(profile):
    if not isinstance(profile, dict):
        raise ValueError("profile must be a JSON object")
    extra = sorted(profile.keys() - {"schema_version", "strategy", "include", "exclude"})
    if extra:
        raise ValueError("unknown profile fields: " + ", ".join(extra))
    v = profile.get("schema_version")
    if type(v) is not int or v != 1:
        raise ValueError("profile schema_version must be integer 1")
    strategy = profile.get("strategy")
    if strategy not in ("portable", "code-context"):
        raise ValueError("profile strategy must be portable or code-context")
    normalized = {"schema_version": 1, "strategy": strategy}
    for field in ("include", "exclude"):
        value = profile.get(field, [])
        if not isinstance(value, list):
            raise ValueError(f"profile {field} must be an array of repository-relative path prefixes")
        paths = set()
        for item in value:
            if (not isinstance(item, str) or "\0" in item or "\\" in item
                    or PureWindowsPath(item).drive):
                raise ValueError(f"profile {field} requires relative paths with forward slashes")
            paths.add(normalize_prefix(item))
        normalized[field] = sorted(paths)
    return normalized


def adapt_command(repo, *flags):
    args = [sys.executable, str(KIT / "adapt.py"), str(repo), *flags]
    return subprocess.list2cmdline(args) if os.name == "nt" else shlex.join(args)


def profile_from_record(repo, record):
    """The saved commit is a cheap checkout identity check even if a filesystem reuses inode IDs."""
    if not isinstance(record, dict) or set(record) != {"anchor_commit", "profile"}:
        raise ValueError("invalid saved profile record; rerun adapt.py with --replace and a selection")
    anchor = record["anchor_commit"]
    if not isinstance(anchor, str) or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", anchor):
        raise ValueError("invalid saved commit; rerun adapt.py with --replace and a selection")
    # A different clone may occupy the old directory. This checks one object without a history walk.
    kind = subprocess.run(["git", "-C", repo, "cat-file", "--batch-check=%(objecttype)"],
                          input=(anchor + "\n").encode("ascii"), stdout=subprocess.PIPE,
                          env=GIT_ENV, check=True).stdout
    return checked_profile(record["profile"]) if kind == b"commit\n" else None


def registered_profile(repo, path):
    try:
        record = read_json(path)
    except FileNotFoundError:
        return None
    return profile_from_record(repo, record)


def profile_to_apply(repo, path):
    data = read_json(path)
    if isinstance(data, dict) and "anchor_commit" in data:
        profile = profile_from_record(repo, data)
        if profile is None:
            raise ValueError("the saved profile's setup commit is absent from this checkout")
        return profile
    return checked_profile(data)


def load_profile(repo, rev=None):
    """Return the registered, normalized profile. An unadapted checkout stops retrieval."""
    root = checkout_root(repo)
    profile = registered_profile(root, profile_path(root))
    if profile is None:
        command = adapt_command(root, "--rev", rev) if rev is not None else adapt_command(root)
        raise ValueError("First use: adapt this checkout before searching. "
                         f"Inspect its layout and setup options by running {command}")
    return profile


def inventory(repo, revision):
    commit = git(repo, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    directories, root_files, other = [], [], []
    for record in git(repo, "ls-tree", "-z", "--full-tree", commit).split(b"\0"):
        if record:
            meta, name = record.split(b"\t", 1)
            mode = meta.split(b" ", 1)[0]
            if mode == b"040000":
                directories.append(os.fsdecode(name))
            elif mode in (b"100644", b"100755"):
                root_files.append(os.fsdecode(name))
            else:
                other.append(os.fsdecode(name))
    return {"commit": commit, "directories": directories, "root_files": root_files, "other_entries": other}


def register(path, profile, anchor, replace):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with lock(path.with_suffix(".lock")):
        if os.path.lexists(path) and not replace:
            raise ValueError("this checkout already has a profile; use --replace to reconfigure it")
        # A temporary sibling and atomic rename give readers either the old or the complete new file.
        fd, staged = tempfile.mkstemp(dir=path.parent, prefix=".adapt-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump({"anchor_commit": anchor, "profile": profile}, stream, ensure_ascii=True, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(staged, path)
        finally:
            Path(staged).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--rev", default="HEAD", help="committed revision to inspect")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--apply", type=Path, metavar="PROFILE.json", help="register a template or saved profile record")
    actions.add_argument("--use-defaults", action="store_true", help="explicitly select full-tree portable text search")
    parser.add_argument("--replace", action="store_true", help="allow replacing the saved selection")
    args = parser.parse_args()
    if args.replace and not (args.apply or args.use_defaults):
        parser.error("--replace requires --apply or --use-defaults")
    repo = checkout_root(args.repo)
    path = profile_path(repo)
    layout = inventory(repo, args.rev)
    status = {"checkout": str(repo), "profile_path": str(path), "inventory": layout}
    if args.apply or args.use_defaults:
        profile = profile_to_apply(repo, args.apply) if args.apply else {
            "schema_version": 1, "strategy": "portable", "include": [], "exclude": []}
        register(path, profile, layout["commit"], args.replace)
        status.update(status="ready", profile=profile)
    else:
        profile = registered_profile(repo, path)
        if profile is not None:
            status.update(status="ready", profile=profile)
        else:
            replacement = ["--replace"] if os.path.lexists(path) else []
            if replacement:
                status["reason"] = "The saved setup commit is absent from this checkout. Inspect and renew the profile."
            status.update(status="adaptation_required", instructions=[
                "Before searching, inspect this revision's README, source, test and build layout.",
                "Choose portable for general text and documents, or code-context for implementation questions. "
                "Select include/exclude path prefixes when the repository layout warrants it.",
                "Save a JSON template and register it with apply_command, or select portable defaults with defaults_command. "
                "Then retry the original lookup. Subsequent lookups reuse this checkout's saved profile."],
                template={"schema_version": 1, "strategy": "portable", "include": [], "exclude": []},
                apply_command=adapt_command(repo, "--rev", args.rev, "--apply", "TEMPLATE.json", *replacement),
                defaults_command=adapt_command(repo, "--rev", args.rev, "--use-defaults", *replacement))
            legacy = KIT / ".profiles" / path.name
            if not replacement and not os.environ.get("SRCNAV_PROFILES") and legacy.is_file():
                status.update(legacy_profile_path=str(legacy),
                              migration_command=adapt_command(repo, "--rev", args.rev, "--apply", str(legacy)))
    print(json.dumps(status, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))

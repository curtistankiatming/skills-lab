"""Run Repo Trace integration checks against a disposable local Git repository."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

KIT = Path(__file__).resolve().parent


def check_installed_state(work, repo, env, old_profile):
    """Exercise default locations and a 0.2.1 registration across two independent installs."""
    env = env.copy()
    del env["SRCNAV_CACHE"], env["SRCNAV_PROFILES"]
    env.update(XDG_STATE_HOME=str(work / "state"), XDG_CACHE_HOME=str(work / "cache"),
               LOCALAPPDATA=str(work / "local"))
    if os.name == "nt":
        profiles = work / "local/repo-trace/profiles"
        cache = work / "local/repo-trace/cache"
    else:
        profiles = work / "state/repo-trace/profiles"
        cache = work / "cache/repo-trace"

    def run(install, script, *options):
        return json.loads(subprocess.check_output(
            [sys.executable, install / script, repo, *options], cwd=work, env=env))

    installs = [work / name / "scripts" for name in ("first install", "recopied install")]
    files = [*KIT.glob("*.py"), KIT / "requirements.lock"]
    for install in installs:
        install.mkdir(parents=True)
        for source in files:
            shutil.copyfile(source, install / source.name)
    first, second = installs
    legacy = first / ".profiles" / old_profile.name
    legacy.parent.mkdir()
    shutil.copyfile(old_profile, legacy)
    original = legacy.read_bytes()
    status = run(first, "adapt.py")
    assert status["status"] == "adaptation_required" and not profiles.exists()
    assert Path(status["profile_path"]) == profiles / old_profile.name
    assert Path(status["legacy_profile_path"]) == legacy and "--apply" in status["migration_command"]
    imported = run(first, "adapt.py", "--apply", legacy)
    assert imported["profile"] == json.loads(original)["profile"]
    assert run(second, "adapt.py")["profile"] == imported["profile"]
    cold = run(first, "ask.py", "--seed", "narrowScopeProof", "narrowScopeProof")
    hot = run(second, "ask.py", "--seed", "narrowScopeProof", "narrowScopeProof")
    assert cold["files"] and cold["files"] == hot["files"]
    assert cold["cache"] == "built" and hot["cache"] == "hit" and cache.is_dir()
    assert legacy.read_bytes() == original and "migration_command" not in run(first, "adapt.py")
    expected = {source.name for source in files}
    assert {p.name for p in first.iterdir()} == expected | {".profiles"}
    assert {p.name for p in second.iterdir()} == expected
    assert list(legacy.parent.iterdir()) == [legacy]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--related", action="store_true", help="also exercise the pinned Graphify parser")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        repo = work / "example"
        repo.mkdir()
        cache = work / "artifacts"
        env = dict(os.environ, SRCNAV_CACHE=str(cache), SRCNAV_PROFILES=str(work / "profiles"), GIT_CONFIG_NOSYSTEM="1",
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_AUTHOR_NAME="Check", GIT_AUTHOR_EMAIL="check@invalid",
                   GIT_COMMITTER_NAME="Check", GIT_COMMITTER_EMAIL="check@invalid")

        def git(*cmd, at=repo):
            return subprocess.check_output(["git", "-C", at, *cmd], env=env)

        def write(path, data):
            dest = repo / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)

        def paths(result):
            return {f["path"] for f in result["files"]}

        def query(seed, *opts, at=repo):
            out = subprocess.check_output([sys.executable, KIT / "ask.py", at, "--seed", seed,
                                          *opts, seed], env=env)
            result = json.loads(out)
            for item in result["files"]:
                source = git("show", result["commit"] + ":" + item["path"], at=at).decode("utf-8").split("\n")
                for excerpt in item["lines"]:
                    raw = source[excerpt["line"] - 1].removesuffix("\r")
                    start = excerpt.get("column", 1) - 1
                    assert raw[start:start + len(excerpt["text"])] == excerpt["text"]
                    assert bool(excerpt.get("clipped")) == (len(raw) > 300)
            return result

        def adapt(*flags, at=repo):
            return json.loads(subprocess.check_output(
                [sys.executable, KIT / "adapt.py", at, *flags], env=env))

        def batch(seed, *flags, at=repo):
            data = json.dumps([{"seed": seed, "question": seed}]).encode()
            return json.loads(subprocess.check_output(
                [sys.executable, KIT / "batch.py", at, *flags], input=data, env=env))

        def expect_error(script, at, *flags, stdin=b"", message):
            p = subprocess.run([sys.executable, KIT / script, at, *flags],
                               input=stdin, capture_output=True, env=env, timeout=30)
            assert p.returncode != 0 and not p.stdout, p
            assert message in p.stderr.decode("utf-8"), p.stderr

        def first_use(at):
            for script, flags, data in (("ask.py", ["--seed", "x", "x"], b""),
                                        ("batch.py", [], b"[]"),
                                        ("batch.py", [], b"")):
                expect_error(script, at, *flags, stdin=data, message="adapt.py")
            prompt = adapt(at=at)
            assert prompt["status"] == "adaptation_required" and prompt["instructions"]
            assert "--apply" in prompt["apply_command"] and "--use-defaults" in prompt["defaults_command"]
            return prompt

        git("init", "-q")
        git("commit", "--allow-empty", "-qm", "empty")
        prompt = first_use(repo)
        assert prompt["inventory"]["commit"] == git("rev-parse", "HEAD").decode().strip()
        assert not cache.exists() and not Path(prompt["profile_path"]).exists()
        assert adapt("--use-defaults")["profile"]["strategy"] == "portable"
        assert adapt()["status"] == "ready"
        assert not query("quartz", "--related")["files"]
        write("odd chamber/shapes.py", b"def foldQuartz():\r\n    return 17\r\n")
        write("elsewhere/reader.py", b"from shapes import foldQuartz\ndef orbit():\n    return foldQuartz()\n")
        write("odd chamber/also.py", b"narrowScopeProof = 100\n")
        write("elsewhere/other.py", b"narrowScopeProof = 200\n")
        write("third/one.py", b"narrowScopeProof = 300\n")
        write("third/two.py", b"narrowScopeProof = 400\n")
        write(".dots/no-extension", ("x" * 375 + " LongAmberTail\n").encode())
        for path in ("generated/x.py", "vendor/x.py", "package-lock.json", "a/b.min.js"):
            write(path, b"FilteredMarker\n")
        write("odd chamber/made.go", b"// Code generated by a tool. DO NOT EDIT.\nFilteredMarker\n")
        write("odd chamber/binary", b"UnreadableMarker\0")
        write("odd chamber/encoding", b"UnreadableMarker\xff")
        write("odd chamber/big", b"HugeMarker" + b"X" * (2 * 1024 * 1024))
        git("add", ".")
        git("commit", "-qm", "first")
        before = git("rev-parse", "HEAD").decode().strip()
        cold = query("foldQuartz")
        hot = query("foldQuartz")
        assert cold["cache"] == "built" and hot["cache"] == "hit" and cold["files"] == hot["files"]
        assert {item["path"] for item in cold["files"]} == {"odd chamber/shapes.py", "elsewhere/reader.py"}
        assert not any(query(seed)["files"] for seed in ("FilteredMarker", "UnreadableMarker", "HugeMarker"))
        excerpt = query("LongAmberTail")["files"][0]["lines"][0]
        assert excerpt["column"] > 1 and "LongAmberTail" in excerpt["text"]
        narrow = query("foldQuartz", "--include", "odd chamber")
        assert narrow["cache"] == "built" and len(narrow["files"]) == 1
        assert not query("foldQuartz", "--include", "odd chamber", "--exclude", "odd chamber")["files"]

        if args.related:
            related = query("foldQuartz", "--related")
            assert related["graph_cache"] == "built"
            assert query("foldQuartz", "--related")["graph_cache"] == "hit"
            lexical_lines = {(f["path"], e["line"]) for f in cold["files"] for e in f["lines"]}
            related_lines = {(f["path"], e["line"]) for f in related["files"] for e in f["lines"]}
            assert ("elsewhere/reader.py", 2) in related_lines - lexical_lines, related

        write("odd chamber/shapes.py", b"def uncommittedMarker(): pass\n")
        write("untracked", b"uncommittedMarker\n")
        assert not query("uncommittedMarker")["files"]
        git("add", "odd chamber/shapes.py")
        git("commit", "-qm", "second")
        second = query("uncommittedMarker")
        assert second["commit"] != before and second["cache"] == "built" and len(second["files"]) == 1
        assert not query("uncommittedMarker", "--rev", before)["files"]
        other = work / "another"
        git("clone", "-q", "--local", repo, other, at=work)
        second_prompt = first_use(other)
        assert second_prompt["profile_path"] != prompt["profile_path"]
        assert set(second_prompt["inventory"]["directories"]) >= {"odd chamber", "elsewhere", "third"}
        adapt("--use-defaults", at=other)
        assert query("uncommittedMarker", at=other)["cache"] == "built"
        assert batch("uncommittedMarker")[0] == query("uncommittedMarker")

        # A repository profile bounds both entry points. Prefixes contain literal, relative paths.
        template = work / "layout.json"
        profile = {"schema_version": 1, "strategy": "code-context", "include": ["odd chamber", "third"],
                   "exclude": ["third/two.py"]}
        template.write_text(json.dumps(profile), encoding="utf-8")
        expect_error("adapt.py", repo, "--apply", template, message="--replace")
        assert adapt()["profile"]["strategy"] == "portable"
        adapt("--replace", "--apply", template)
        invalid = work / "wrong-field.json"
        invalid.write_text(json.dumps(dict(profile, extra_setting=True)), encoding="utf-8")
        expect_error("adapt.py", repo, "--replace", "--apply", invalid, message="unknown profile field")
        assert adapt()["profile"] == profile
        expected = {"odd chamber/also.py", "third/one.py"}
        assert paths(query("narrowScopeProof")) == expected
        assert paths(query("narrowScopeProof", "--include", "third", "--include", "elsewhere")) == {"third/one.py"}
        assert paths(query("narrowScopeProof", "--exclude", "third/one.py")) == {"odd chamber/also.py"}
        assert not paths(query("narrowScopeProof", "--include", "elsewhere"))
        assert paths(batch("narrowScopeProof")[0]) == expected
        assert not paths(batch("narrowScopeProof", "--include", "elsewhere")[0])
        assert len(paths(query("narrowScopeProof", at=other))) == 4
        check_installed_state(work, repo, env, Path(adapt()["profile_path"]))
        index_state = set(cache.iterdir())
        Path(adapt()["profile_path"]).unlink()
        first_use(repo)
        assert set(cache.iterdir()) == index_state and adapt(at=other)["status"] == "ready"
        adapt("--use-defaults")
        assert len(paths(query("narrowScopeProof"))) == 4
        assert git("status", "--porcelain") == b"?? untracked\n"
        assert git("status", "--porcelain", at=other) == b""
        # A branch switch retains the profile. Reusing the checkout path for another clone does not.
        git("checkout", "-qb", "another-branch", at=other)
        assert adapt(at=other)["status"] == "ready"
        other.rename(work / "previous-clone")
        git("clone", "-q", "--local", repo, other, at=work)
        first_use(other)
        print("Passed first-use, per-checkout profile, reconfiguration, scope, snapshot, cache, filter, "
              "binary, size, excerpt and batch checks" +
              (" and structural neighbor checks." if args.related else "."))


if __name__ == "__main__":
    main()

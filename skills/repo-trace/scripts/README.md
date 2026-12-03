# Repo Trace 0.2.3

Find places to read in a local Git checkout. Supply a seed symbol and a question. Each answer identifies the commit and gives precise source coordinates. Install the skill outside the target repository.

## Optional host fallback

The default skill description directs the agent to Repo Trace for large cross-file investigations where plain search returns too much. For a known line or a few files, the agent opens the source directly. To let the agent reconsider after a focused search leaves a connection unresolved, supply the [host instruction](../references/host-routing.md) at session startup. Installing the skill alone keeps the narrow default.

**Codex.** Copy the paragraph from the host instruction into the consuming project's `AGENTS.md`. Start a new session with the installed skill available. To return to the default, remove that paragraph and start a new session.

**Claude Code with a POSIX shell.** Add the following object to the `hooks.SessionStart` array in your Claude Code settings, alongside any existing entries. The example uses the standard user skill location. For a custom install, set `rule` to the actual absolute path of the installed `references/host-routing.md` and keep the path quoted. The hook prints the instruction when the file exists and is readable.

```json
{
  "hooks": [
    {
      "type": "command",
      "command": "rule=\"$HOME/.claude/skills/repo-trace/references/host-routing.md\"; if [ -f \"$rule\" ] && [ -r \"$rule\" ]; then cat \"$rule\"; fi"
    }
  ]
}
```

Start a new session to use the instruction. To turn it off, remove this hook entry and start a new session. Other SessionStart hooks can continue to run independently.

## Adapt before the first search

Use the absolute path of the installed `SKILL.md` supplied by the host. Substitute the actual skill file and checkout paths. These POSIX shell examples work from any directory. Set the variables again if a command starts a new shell.

```sh
skill_file='/absolute/path/to/repo-trace/SKILL.md'
scripts="$(dirname "$skill_file")/scripts"
checkout='/absolute/path/to/checkout'
python3 "$scripts/adapt.py" "$checkout" --rev HEAD
```

In Windows PowerShell, use the installed Python 3 launcher and absolute paths. Apply the same pattern to the other helpers.

```powershell
$skillFile = 'C:\path to skills\repo-trace\SKILL.md'
$scripts = Join-Path (Split-Path -LiteralPath $skillFile) 'scripts'
$checkout = 'C:\path to checkout'
py -3 "$scripts/adapt.py" "$checkout" --rev HEAD
```

On a fresh checkout it prints `adaptation_required`, the top-level Git inventory and two setup commands. Inspect the project’s README and build or test layout. Use a small declarative JSON file for a specialized profile. A service with implementation and tests in separate directories might use this template.

```json
{
  "schema_version": 1,
  "strategy": "code-context",
  "include": ["services", "tests"],
  "exclude": ["services/generated-examples"]
}
```

Register it with `python3 "$scripts/adapt.py" "$checkout" --apply '/absolute/path/to/profile.json'`. To select regular text search across the entire eligible tree after inspecting the project, run `python3 "$scripts/adapt.py" "$checkout" --use-defaults`. Directory names in the example should be replaced with paths actually present in the checkout. A broad profile can leave both lists empty. Queries do not execute profile code. A search attempted before setup exits with an instruction to run the adaptation command. This works in a headless agent session.

The saved profile has its own schema version. Its fields describe only the ranking strategy and project-wide path selection. Choose `portable` for mixed content or documentation. The `code-context` strategy also considers surrounding source lines, enclosing declarations, file names and definition, call or test cues in the question. It uses a fixed ranking algorithm. Use broad project roles when configuring it, independent of evaluation questions and answer locations.

Run `adapt.py` again to inspect the active selection and its storage path. Ordinary commits and branch changes reuse the choice. A new checkout or linked worktree prompts separately. The registration identifies the checkout and records a setup commit. If Git prunes that object or the checkout is replaced, review setup again. For reuse elsewhere, export the four fields of the `profile` object from status or reuse your original template. Use `--replace` with either registration command for an intentional change. A template can be copied to another machine and applied there after inspecting the destination. The default profile and cache directories live outside the installation and survive replacement of the skill folder. See [storage and upgrades](#cache-reproducibility-and-removal).

## Run a lookup

Text mode requires Git on PATH and Python 3.11 or later with SQLite FTS5. It uses the Python standard library. Use the paths set above and replace the symbol and question.

```sh
python3 "$scripts/ask.py" "$checkout" --seed calculateTotal --rev HEAD 'Where is the total rounded?'
python3 "$scripts/ask.py" "$checkout" --include services --exclude services/legacy --seed calculateTotal 'Which caller uses the total?'
python3 "$scripts/ask.py" --version
```

Both programs accept a Git revision and default to HEAD. A commit ID pins the snapshot across runs. Repeat `--include PATH` to restrict the search to any of several repository-relative files or directories within the saved profile. Lookup includes intersect the profile’s include scope, and both sets of exclusions apply. Repeat `--exclude PATH` to subtract paths from the selection. Use forward slashes. Prefixes are case-sensitive and match complete path components. Standard skips still apply.

Batch mode accepts one JSON array on stdin and returns answers in the same order. It shares the snapshot and cache setup across that invocation.

```sh
printf '%s\n' '[{"seed":"calculateTotal","question":"Where is the total rounded?"}]' | python3 "$scripts/batch.py" "$checkout" --rev HEAD
```

Each answer has `commit`, `cache`, `graph_cache` and `files`. Cache fields use `built`, `hit` or `unused`. Each of up to five files has `path` and `lines`. Each of up to four excerpts per file has a one-based `line` and the original `text` without the line ending. Lines over 300 Unicode characters use a contiguous excerpt plus `clipped: true` and a one-based character `column`. The excerpt centers on the literal seed when present, otherwise the portable strategy centers on a matching question word and code-context favors a distinctive question word. Empty selections and searches without matches return an empty file array. A nonzero process status signals a failure. Review the surrounding source at the returned commit before drawing a conclusion.

## What gets indexed

The kit enumerates regular Git blobs at the resolved commit across the entire tree. File extensions and top-level directory names do not determine text eligibility. Hidden and extensionless files can qualify. Reads use Git object IDs, without a checkout, lazy fetch, or source execution. Dirty files, untracked files, symlinks and submodule contents are outside the snapshot.

Text and Git paths must be UTF-8. The binary check rejects NUL anywhere and non-whitespace low control bytes in the first 8 KiB. Common dependency, build, and generated directories, lockfiles, minified bundles, source maps, generated filenames, and conventional generated-file header comments are skipped. The exact lists are in `storage.py` and the header check is in `ask.py`. Ordinary files in atypical vendor or generated directories can still surface. A single blob above 2 MiB is skipped. The request fails with a narrowing instruction if candidate regular blobs exceed 100,000 files or 256 MiB before content checks. Prefixes are applied before these aggregate limits.

The portable strategy indexes one nonblank source line per row. It tokenizes words and adds the parts of camelCase and snake_case identifiers. SQLite's Porter/unicode61 tokenizer indexes the forms. Unique seed and question terms are combined with OR and ranked by native, unweighted FTS5 BM25. Ties follow Git tree and line order. File order follows the first occurrence of each file in that ranked stream. Within a file, the first four distinct line coordinates win. Common words can match broadly. Source locations are leads, and a missing hit may reflect the snapshot, scope, tokenizer or caps.

## Optional structural neighbors

Use a separate CPython 3.13 environment with Graphify and its version-pinned dependencies. Creating the environment and downloading wheels are explicit setup steps. The supplied lock contains allowed distribution hashes. Install with a matching wheel platform. Set `graph_env` to a new, writable location outside both the checkout and the skill installation.

```sh
graph_env="$HOME/.local/share/repo-trace/graph-venv"
uv --no-config --no-cache venv --no-python-downloads --python 3.13 "$graph_env"
uv --no-config --no-cache pip install --python "$graph_env/bin/python" --require-hashes --no-build -r "$scripts/requirements.lock"
"$graph_env/bin/python" "$scripts/ask.py" "$checkout" --seed calculateTotal --related 'Where is the total rounded?'
```

On Windows, create the environment at a writable absolute path and use its `Scripts\python.exe` as the interpreter. PowerShell invokes it with `& "$graphEnv\Scripts\python.exe" "$scripts/ask.py" "$checkout" --seed calculateTotal --related "Where is the total rounded?"` after setting `$graphEnv` to that path. Batch mode accepts the same `--related` switch. The runtime checks every installed package version in the lock. The structural path was exercised on Linux with CPython 3.13. The availability of the locked wheels and equivalent behavior on other operating systems require local verification.

In related mode a private staging directory contains copies of the selected text blobs with their committed paths. An isolated Python process calls the Graphify 0.9.119 static extraction API, `graphify.extract.extract`, for extensions in that version's parser registry. Python bytecode writing, parallel parser workers, Python-audited external process launches, and sockets are disabled in the worker. The lookup uses local Git and static parsers. It does not launch a project build, an agent, or a model. Unsupported syntax and static resolver ambiguity can yield missing or mistaken links.

The kit matches the exact case-sensitive Graphify label or its terminal name after a dot or double colon, with optional trailing parentheses. For all matching nodes it takes one hop in either direction, collecting the other endpoint's location and the edge's recorded source location. It keeps distinct, ordered (path, line) pairs that exist as nonblank lines in the committed text index. In portable mode the kit alternates one BM25 hit and one structural coordinate, starting with BM25, then drains the remaining stream. The five-file and four-line caps apply to this combined order. In code-context mode a structural match increases the score of a candidate line or file. Thus related mode can promote a line or file that shares no terms with the question, or displace a lexical hit. A returned line is a literal source excerpt. The JSON does not distinguish inferred and direct relationships.

## Cache, reproducibility and removal

Profiles hold the checkout's chosen strategy and scope. Indexes are disposable. Both default to per-user locations.

| Platform | Profile directory | Cache directory |
| --- | --- | --- |
| Linux / WSL | `$XDG_STATE_HOME/repo-trace/profiles` (normally `~/.local/state/repo-trace/profiles`) | `$XDG_CACHE_HOME/repo-trace` (normally `~/.cache/repo-trace`) |
| macOS | `~/Library/Application Support/repo-trace/profiles` | `~/Library/Caches/repo-trace` |
| Windows | `%LOCALAPPDATA%\repo-trace\profiles` | `%LOCALAPPDATA%\repo-trace\cache` |

On Linux and macOS, absolute `XDG_STATE_HOME` and `XDG_CACHE_HOME` values select the base directories for profiles and indexes. Empty or relative values use each platform’s defaults. Windows falls back to `AppData\Local` under the user directory. Set `SRCNAV_PROFILES` or `SRCNAV_CACHE` to override either location. Choose private writable directories outside the skill and target checkout. For a host that discards its session filesystem, use a persistent writable volume to retain state between sessions.

**Upgrading from 0.2.2.** The new version reuses the saved checkout profile. The first lookup builds an index under the new version key. Later lookups with the same inputs reuse that index.

**Upgrading from 0.2.1.** Existing external profiles configured with `SRCNAV_PROFILES` continue to work. For an in-place upgrade, run the new adaptation status command. If it finds a prior install-local profile for this checkout, POSIX shells can use the printed `migration_command`. In PowerShell, capture the status with `$status = py -3 "$scripts/adapt.py" "$checkout" --rev HEAD | ConvertFrom-Json`, then import it with `py -3 "$scripts/adapt.py" "$checkout" --apply $status.legacy_profile_path`. If your installer replaces the whole skill folder, save the old `scripts/.profiles` directory first. Use the filename in the new status output’s `profile_path` to find the saved JSON file. Apply it with `python3 "$scripts/adapt.py" "$checkout" --apply '/absolute/path/to/saved/.profiles/PROFILE.json'`, substituting that filename. The saved setup commit must exist in this checkout. A fresh setup is also available. Old indexes can be discarded.

Indexes contain source excerpts and file paths. Use a private cache directory. Git reads, indexing and static extraction leave the target working tree untouched. Intermediate Graphify source copies and parser caches live in staging and are removed on publication. A killed process may leave them in that cache until the next build of the same key or manual removal.

The cache key includes the release version, all runtime source files, the exact dependency lock, resolved repository path, commit, candidate paths and blob IDs, the ranking strategy, normalized inclusion/exclusion settings, and Python/platform/SQLite versions. Separate checkout paths get separate keys even for identical commits. Build locking is per key, with separate SQLite and structural artifacts. On use, each requested artifact is checked against its recorded SHA-256. A missing or changed artifact rebuilds from the commit. OS locks release when a process exits.

For reproducible results record the kit version and checksums, dependency lock, platform, Python and SQLite versions, Git commit, path filters, seed, question, and related-mode flag. Run `python3 "$scripts/check.py"` for a disposable local regression check and `"$graph_env/bin/python" "$scripts/check.py" --related` to include actual static neighbors. Use a fresh dedicated cache for cold timings and the same path and parameters for warm timings. The cache fields in a batch describe its shared setup.

Once active lookups exit, remove the dedicated cache directory to clear all indexes. To prompt setup again for one checkout, remove the saved JSON file named by its adaptation status after active commands finish. Removing the kit, its dedicated profile and index directories, and its optional environment uninstalls it. No hooks, service, user-level integration, or repository configuration is installed by the lookup.

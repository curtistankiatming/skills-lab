"""Find committed source lines using a seed symbol and a question."""
import argparse
from collections import OrderedDict
from contextlib import closing
from importlib.metadata import version
from itertools import zip_longest
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

sys.dont_write_bytecode = True
import code_context
from adapt import load_profile
from storage import KIT, VERSION, blobs, clear, ensure, lock, snapshot

WORDS = re.compile(r"[^\W_]+(?:_[^\W_]+)*", re.UNICODE)
CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|_+")
GENERATED = re.compile(r"(?im)^\s*(?://|#|/\*+|\*|<!--|--)\s*(?:@generated\b|code generated [^\r\n]*do not edit\b)")
FILE_LIMIT, LINE_LIMIT, EXCERPT = 5, 4, 300


def tokens(text):
    for word in WORDS.findall(text):
        yield word.casefold()
        parts = CAMEL.split(word)
        if len(parts) > 1:
            yield from (part.casefold() for part in parts)


def readable(blob):
    if b"\0" in blob or any(c < 9 or 13 < c < 32 for c in blob[:8192]):
        return None
    try:
        text = blob.decode("utf-8")
        return None if GENERATED.search(text[:2048]) else text
    except UnicodeDecodeError:
        return None


def index_files(stage, repo, files, strategy):
    with closing(sqlite3.connect(stage / "lines.db")) as db, db, blobs(repo) as read:
        db.execute("CREATE TABLE file(id INTEGER PRIMARY KEY, path TEXT UNIQUE)")
        specialized = strategy == "code-context"
        if specialized:
            code_context.create_index(db)
        else:
            db.executescript("""
                CREATE TABLE line(id INTEGER PRIMARY KEY, file_id INTEGER, num INTEGER, raw TEXT,
                                  UNIQUE(file_id,num));
                CREATE VIRTUAL TABLE search USING fts5(terms, content='', tokenize="porter unicode61 tokenchars '_'");
            """)
        row_id = 0
        for file_id, (path, oid) in enumerate(files.items(), start=1):
            content = readable(read(oid))
            if content is None:
                continue
            db.execute("INSERT INTO file VALUES (?,?)", (file_id, path))
            if specialized:
                code_context.index_file(db, path, content)
                continue
            for num, raw in enumerate(content.split("\n"), 1):
                raw = raw.removesuffix("\r")
                if not raw.strip():
                    continue
                row_id += 1
                db.execute("INSERT INTO line VALUES (?,?,?,?)", (row_id, file_id, num, raw))
                db.execute("INSERT INTO search(rowid,terms) VALUES (?,?)",
                           (row_id, " ".join(tokens(raw))))
        if specialized:
            code_context.finish_index(db)


def lexical(db, seed, question):
    terms = sorted(set(tokens(seed + " " + question)))
    if not terms:
        return
    match = " OR ".join('"' + term + '"' for term in terms)
    # One native BM25 ranking; stable row IDs follow Git tree and line order.
    rows = db.execute("""SELECT file.path,line.num,line.raw FROM search
                         JOIN line ON line.id=search.rowid JOIN file ON file.id=line.file_id
                         WHERE search MATCH ? ORDER BY search.rank,search.rowid""", (match,))
    yield from rows


def graph_cache(base, repo, files, db):
    for package, required in re.findall(r"^([\w.-]+)==([\w.+-]+)", (KIT / "requirements.lock").read_text(), re.M):
        if version(package) != required:
            raise ValueError(f"related mode requires {package}=={required} from requirements.lock")

    def build(stage):
        source = stage / "source"
        source.mkdir()
        with blobs(repo) as read:
            for (path,) in db.execute("SELECT path FROM file ORDER BY id"):
                dest = (source / path).resolve()
                if not dest.is_relative_to(source) or dest == source:
                    raise ValueError("Git path cannot be materialized on this host")
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open("xb") as out:
                    out.write(read(files[path]))
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "LANG", "HOME", "USERPROFILE") if k in os.environ}
        env.update(TMPDIR=str(stage), TMP=str(stage), TEMP=str(stage),
                   XDG_CACHE_HOME=str(stage / "cache"), XDG_CONFIG_HOME=str(stage / "config"),
                   GRAPHIFY_OUT=str(stage / "output"),
                   GRAPHIFY_BACKEND="none", GRAPHIFY_QUERY_LOG_DISABLE="1", PATH="")
        proc = subprocess.run([sys.executable, "-I", "-B", KIT / "graph_worker.py", stage], cwd=stage,
                              env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode:
            raise RuntimeError((proc.stderr or proc.stdout or "Graphify extraction failed").strip())
        for item in stage.iterdir():
            if item.name != "neighbors.json":
                clear(item)

    root = base.with_suffix(".graph")
    state = ensure(root, "neighbors.json", build)
    return state, json.loads((root / "neighbors.json").read_bytes())


def structural(db, graph, seed):
    for path, num in graph.get(seed.removesuffix("()"), ()):
        row = db.execute("""SELECT file.path,line.num,line.raw FROM file
                            JOIN line ON file.id=line.file_id WHERE file.path=? AND line.num=?""",
                         (path, num)).fetchone()
        if row:
            yield row


def excerpt(num, raw, seed, query_terms):
    if len(raw) <= EXCERPT:
        return {"line": num, "text": raw}
    hit = raw.find(seed)
    if hit < 0:
        match = max((m for m in WORDS.finditer(raw) if query_terms.intersection(tokens(m[0]))),
                    key=lambda m: len(m[0]), default=None)
        hit = match.start() if match else 0
    start = min(len(raw) - EXCERPT, max(0, hit - EXCERPT // 2))
    return {"line": num, "text": raw[start:start + EXCERPT], "column": start + 1, "clipped": True}


def results(db, graph, seed, question):
    paths = OrderedDict()
    query_terms = set(tokens(seed + " " + question))
    words = lexical(db, seed, question)
    neighbors = structural(db, graph, seed)
    for pair in zip_longest(words, neighbors):
        for row in pair:
            if row is None:
                continue
            path, num, raw = row
            if path not in paths and len(paths) == FILE_LIMIT:
                continue
            lines = paths.setdefault(path, {})
            if len(lines) < LINE_LIMIT and num not in lines:
                lines[num] = excerpt(num, raw, seed, query_terms)
        if len(paths) == FILE_LIMIT and all(len(lines) == LINE_LIMIT for lines in paths.values()):
            break
    return [{"path": path, "lines": list(lines.values())} for path, lines in paths.items()]


def run(args, queries, profile=None):
    if profile is None:
        profile = load_profile(args.repo, rev=args.rev)
    strategy = profile["strategy"]
    rank = code_context.results if strategy == "code-context" else results
    for q in queries:
        if (not isinstance(q, dict) or any(not isinstance(q.get(k), str) or not q[k].strip()
                                           for k in ("seed", "question"))):
            raise ValueError("each query needs a nonempty seed and question")
        if len(q["seed"]) + len(q["question"]) > 8192:
            raise ValueError("seed and question together must fit in 8192 characters")
    repo, commit, files, base = snapshot(args, profile)
    index = base.with_suffix(".text")
    with lock(base.with_suffix(".lock")):
        state = ensure(index, "lines.db", lambda stage: index_files(stage, repo, files, strategy))
        uri = (index / "lines.db").as_uri() + "?mode=ro&immutable=1"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            graph_state, graph = "unused", {}
            if args.related and db.execute("SELECT 1 FROM file LIMIT 1").fetchone():
                graph_state, graph = graph_cache(base, repo, files, db)
            return [{"commit": commit, "cache": state, "graph_cache": graph_state,
                     "files": rank(db, graph, q["seed"], q["question"])} for q in queries]


def parser_for(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--rev", default="HEAD")
    parser.add_argument("--related", action="store_true")
    parser.add_argument("--include", action="append", default=[], metavar="PATH")
    parser.add_argument("--exclude", action="append", default=[], metavar="PATH")
    return parser


def main():
    parser = parser_for(__doc__)
    parser.add_argument("--seed", required=True)
    parser.add_argument("question")
    args = parser.parse_args()
    print(json.dumps(run(args, [{"seed": args.seed, "question": args.question}])[0]))


ERRORS = (OSError, ValueError, sqlite3.Error, RuntimeError, ImportError, subprocess.CalledProcessError)

if __name__ == "__main__":
    try:
        main()
    except ERRORS as exc:
        sys.exit(str(exc))

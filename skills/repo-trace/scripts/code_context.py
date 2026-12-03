"""Opt-in lexical ranking with enclosing declarations, neighboring lines and source paths."""
from collections import defaultdict
from functools import lru_cache
import math
import re

WORDS = re.compile(r"[^\W_]+(?:_[^\W_]+)*", re.UNICODE)
BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|_+")
STOP = set("""a an and are as at be by can could did do does for from had has have how i if in
into is it its me of on or our should show so some than that the their them then there these
they this those to us was we what when where which while who why will with would you your
code source file files line lines point find locate function symbol""".split())
DECL = re.compile(r"\b(?:function|class|def|(?:const|let|var)(?=\s+\w+\s*=\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*=>)))\s+([\w$]+)", re.I)
SQL_DECL = re.compile(r"\bcreate\s+(?:or\s+replace\s+)?(?:function|table|view|trigger)\s+([\w.]+)", re.I)
SIGNPOSTS = {
    "test": {"test", "assert", "check", "coverage", "verify", "validation"},
    "def": {"define", "definition", "declare", "declaration", "implement"},
    "call": {"call", "caller", "invoke", "invocation", "consume", "usage", "use"},
}


@lru_cache(32768)
def forms(word):
    def stem(part):
        if len(part) > 4 and part.endswith("ies"):
            return part[:-3] + "y"
        if len(part) > 3 and part.endswith("s") and not part.endswith(("ss", "us", "is")):
            return part[:-1]
        return part
    return tuple(dict.fromkeys(stem(p.lower()) for p in [word, *BOUNDARY.split(word)] if p))


def terms(text):
    return {part for word in WORDS.findall(text) for part in forms(word) if part not in STOP}


def create_index(db):
    db.execute("""CREATE VIRTUAL TABLE src USING fts5(body, near, scope, names,
                  path UNINDEXED, num UNINDEXED, raw UNINDEXED)""")


def index_file(db, path, content):
    lines = content.split("\n")
    bodies = [terms(line) for line in lines]
    names = " ".join(sorted(terms(path)))
    rows = []
    scope = ""
    last_decl = -100
    for i, line in enumerate(lines):
        definition = DECL.search(line) or SQL_DECL.search(line)
        if definition:
            scope = " ".join(sorted(terms(definition[1])))
            last_decl = i
        if not line.strip():
            continue
        context = set().union(*bodies[max(0, i-2):i], *bodies[i+1:i+3])
        rows.append((" ".join(sorted(bodies[i])), " ".join(sorted(context)),
                     scope if i - last_decl <= 60 else "", names,
                     path, i + 1, line.removesuffix("\r")))
    db.executemany("INSERT INTO src VALUES (?,?,?,?,?,?,?)", rows)


def finish_index(db):
    db.execute("CREATE VIRTUAL TABLE vocab USING fts5vocab(src, row)")
    db.execute("CREATE TABLE stats AS SELECT count(*) AS n FROM src")


def retrieve(db, query_terms, seed_terms):
    # FTS chooses the same pool in both modes. A separate seed search protects rare exact hits.
    rows = {}
    for group, limit in ((query_terms | seed_terms, 550), (seed_terms, 150)):
        if group:
            match = " OR ".join('"' + term.replace('"', '""') + '"' for term in sorted(group))
            found = db.execute("""SELECT rowid, body, near, scope, names, path, num, raw FROM src
                               WHERE src MATCH ? ORDER BY bm25(src, 4, 0.8, 1.1, 0.5),rowid
                               LIMIT ?""", (match, limit))
            rows.update((row[0], row[1:]) for row in found)
    return list(rows.values())


def rarity(db, words):
    count, = db.execute("SELECT n FROM stats").fetchone()
    return {word: min(5, 1 + math.log((count + 1) / (frequency + 1)))
            for word in words
            for (frequency,) in db.execute("SELECT doc FROM vocab WHERE term = ?", (word,))}


def score_rows(db, seed, question, graph):
    seed_terms = terms(seed)
    question_terms = terms(question)
    qterms = question_terms - seed_terms
    pool = retrieve(db, qterms, seed_terms)
    weights = rarity(db, qterms)
    total = max(1, math.sqrt(sum(weights.values())))
    literal = re.compile(r"(?<!\w)" + re.escape(seed) + r"(?!\w)")
    call = re.compile(re.escape(seed) + r"\s*\(")
    intent = {name for name, words in SIGNPOSTS.items() if question_terms & words}
    groups = defaultdict(list)
    for body, near, scope, names, path, num, raw in pool:
        body, near, scope, names = (set(field.split()) for field in (body, near, scope, names))
        direct = bool(literal.search(raw))
        # A name in the enclosing declaration or near a line can connect an implementation
        # detail to the question even when that line omits the name.
        seed_score = 3.0 if direct else 0.0
        if seed_terms:
            overlap = lambda region: len(seed_terms & region) / len(seed_terms)
            seed_score = max(seed_score, 1.7 * overlap(body), 1.4 * overlap(scope),
                             1.1 * overlap(near), 0.6 * overlap(names))
        if not direct and not (body & (qterms | seed_terms)):
            continue
        evidence = sum(w * max(1.0 if t in body else 0, 0.42 if t in near else 0,
                               0.35 if t in scope else 0, 0.28 if t in names else 0)
                       for t, w in weights.items()) / total
        declaration = DECL.search(raw) or SQL_DECL.search(raw)
        signpost = 0.0
        if "test" in intent:
            signpost += 0.8 * ("test" in names) + 0.6 * bool(body & {"assert", "expect", "check"})
        if "def" in intent and declaration and literal.search(declaration[1]):
            signpost += 1.25
        if "call" in intent and call.search(raw) and not (declaration and literal.search(declaration[1])):
            signpost += 1.0
        # Structural evidence is intentionally weaker than an exact name or strong word match.
        graph_bonus = 0.0
        if path in graph:
            graph_bonus = 0.22
            if num in graph[path]:
                graph_bonus += 0.65
        groups[path].append((seed_score + evidence + signpost + graph_bonus, num, raw, body))
    return groups, weights


def excerpt(number, text, seed, weights):
    item = {"line": number, "text": text}
    if len(text) > 300:
        hit = text.find(seed)
        if hit < 0:
            # Anchor a long line around its most distinctive question word.
            hit = max(WORDS.finditer(text),
                      key=lambda m: max((weights.get(w, 0) for w in forms(m[0])), default=0),
                      default=None)
            hit = hit.start() if hit else 0
        start = min(len(text) - 300, max(0, hit - 100))
        item.update(text=text[start:start + 300], column=start + 1, clipped=True)
    return item


def format_results(groups, seed, weights):
    for lines in groups.values():
        lines.sort(key=lambda line: (-line[0], line[1]))
    def file_order(path):
        top = groups[path][:3]
        # Reward corroboration slightly without letting large files win by hit count.
        return -(top[0][0] + .08 * sum(line[0] for line in top[1:])), path
    result = []
    for path in sorted(groups, key=file_order)[:5]:
        chosen = []
        for score, n, text, body in groups[path]:
            if any(text.strip() == previous.strip() for _, previous in chosen):
                continue
            chosen.append((n, text))
            if len(chosen) == 4:
                break
        result.append({"path": path, "lines": [excerpt(n, text, seed, weights) for n, text in chosen]})
    return result


def results(db, graph, seed, question):
    neighbors = defaultdict(set)
    for path, line in graph.get(seed.removesuffix("()"), ()):
        neighbors[path].add(line)
    groups, weights = score_rows(db, seed, question, neighbors)
    return format_results(groups, seed, weights)

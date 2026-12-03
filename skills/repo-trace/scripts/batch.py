"""Answer a JSON array of seed/question objects against one committed snapshot."""
import json
import sys

sys.dont_write_bytecode = True
from adapt import load_profile
from ask import ERRORS, parser_for, run

if __name__ == "__main__":
    try:
        args = parser_for(__doc__).parse_args()
        profile = load_profile(args.repo, rev=args.rev)
        queries = json.load(sys.stdin)
        if not isinstance(queries, list):
            raise ValueError("stdin must contain an array of seed/question objects")
        print(json.dumps(run(args, queries, profile)))
    except ERRORS as exc:
        sys.exit(str(exc))

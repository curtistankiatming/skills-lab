set -eu
: "${GITINIT:?Set GITINIT to the collection fixture helper}"
mkdir library tests
cat > README.md <<'EOF'
# Library loans

The renewal rule lives in library/. The desk and the returns kiosk have
separate entry points at the repository root. Regression tests live in tests/.
EOF
cat > library/loans.py <<'EOF'
def renew_loan(has_hold):
    if has_hold:
        return "blocked"
    return "renewed"
EOF
cat > desk.py <<'EOF'
from library.loans import renew_loan

def renew_at_desk(record):
    return renew_loan(record["has_hold"])
EOF
cat > kiosk.py <<'EOF'
def submit_renewal(queue, card):
    # A desk operator can run renew_loan after collecting the request.
    queue.append(card)
    return "queued"
EOF
cat > tests/test_desk.py <<'EOF'
from desk import renew_at_desk

def test_held_loan():
    assert renew_at_desk({"has_hold": True}) == "blocked"
EOF
. "$GITINIT"

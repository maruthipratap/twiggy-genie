"""Review numbered recommendations independently of cart success. Run in backend."""
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

from scripts.run_evals import Oracle


def audit(rows, intents, oracle):
    index = defaultdict(list)
    for did, dish in oracle.dishes.items():
        venue = oracle.rests[dish['restaurant_id']]['name']
        label = f"{dish['name']} at {venue} · Rs {dish['price']}"
        index[label].append(did)
    checked = 0
    issues = {}
    for row in rows:
        intent = intents[row['id']]
        if row['text'] != intent['text']:
            raise ValueError('Report and intent text do not match')
        for line in row['reply'].splitlines():
            offer = re.fullmatch(r'[0-9]+[.] (.+) · [0-9]+ min', line.strip())
            if not offer:
                continue
            checked += 1
            ids = index.get(offer[1], [])
            problems = set()
            if not ids:
                problems.add('unverified listing')
            cap = min(intent['profile'].get('budget', 500), intent['expect'].get('max_total', float('inf')))
            for did in ids:
                problems.update(oracle.request_errors(intent, did))
                if oracle.dishes[did]['price'] > cap:
                    problems.add('price above cap')
            if problems:
                issues.setdefault(row['id'], []).append(dict(offer=offer[1], problems=sorted(problems)))
    return dict(numbered_offers_checked=checked, flagged_intents=len(issues), issues=issues)


if __name__ == '__main__':
    intents = {item['id']: item for item in json.loads(Path('data/intents.json').read_text())}
    rows = json.loads(Path(sys.argv[1]).read_text())['results']
    print(json.dumps(audit(rows, intents, Oracle('data')), indent=2, ensure_ascii=False))

"""Re-apply the reviewed option rewrites in tools/option_fixes.json to a built bank.

The Dec 2026 content review rewrote far-fetched, giveaway and duplicate options
across the Y1/Y2/Y3 banks. Y1 (data/mcqs.js) is hand-maintained so its rewrites
live in the file itself, but data/y2/mcqs.js and data/y3/mcqs.js are generated,
so their build scripts call apply() to put the rewrites back on every rebuild.

Each record is {"id", "old", "new"}:
  old == "STEM" -> replaces the question text
  old == "ADD"  -> appends an option
  otherwise     -> `old` is a case-sensitive prefix that must match exactly one
                   option; that option's text is replaced in place

Answer indices never move. A record whose question is not in this bank, or whose
option text no longer matches (because the source question itself changed), is
skipped and reported, so an edit upstream is never silently reverted.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, 'option_fixes.json')


def apply(rows, verbose=True):
    """Apply the fixes to `rows` (a list of bank rows) in place. Returns (applied, skipped)."""
    if not os.path.exists(PATH):
        return 0, []
    fixes = json.load(open(PATH, encoding='utf-8'))
    index = {r[9]: r for r in rows}
    applied, skipped = 0, []
    for f in fixes:
        row = index.get(f['id'])
        if row is None:
            continue  # belongs to another year's bank
        old, new = f['old'], f['new']
        if old == 'STEM':
            row[3] = new
            applied += 1
            continue
        opts = row[4]
        if old == 'ADD':
            if new not in opts:
                opts.append(new)
                applied += 1
            continue
        if new in opts:
            continue  # already applied
        hits = [k for k, o in enumerate(opts) if o.startswith(old)]
        if len(hits) != 1:
            skipped.append((f['id'], old))
            continue
        opts[hits[0]] = new
        applied += 1
    if verbose:
        print('option_fixes: applied %d' % applied)
        for qid, old in skipped:
            print('  SKIPPED id %s: %r no longer matches one option' % (qid, old))
    return applied, skipped

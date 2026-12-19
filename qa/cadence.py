"""All-turn latency accounting from real harness traces. Output one CSV row per finished game."""
import csv
import json
import math
import sys
from pathlib import Path

def percentile(values,q):
    return sorted(values)[math.ceil(len(values)*q)-1] if values else None

def metrics(run):
    for ep in sorted(run.glob('*/episode.json')):
        episode=json.loads(ep.read_text())
        rows=[json.loads(line) for line in ep.with_name('steps.jsonl').read_text().splitlines()]
        gaps=[r['effect_frame']-r['frame'] for r in rows if r.get('ok') is True and
              isinstance(r.get('effect_frame'),int) and isinstance(r.get('frame'),int)]
        times=[r['meta']['decision_ms'] for r in rows if 'decision_ms' in (r.get('meta') or {})]
        yield dict(run=run.name,game=episode['game'],seconds=episode['elapsed_s'],rows=len(rows),
                   valid_timed=len(gaps),missing_or_ineligible=len(rows)-len(gaps),
                   next_grid=sum(g==4 for g in gaps),next_grid_share=round(sum(g==4 for g in gaps)/len(gaps),4) if gaps else None,
                   skip_share=round(sum(r['tool']=='skip' for r in rows)/len(rows),4) if rows else None,
                   gap_p95=percentile(gaps,.95),decision_samples=len(times),decision_p50_ms=percentile(times,.5),
                   decision_p95_ms=percentile(times,.95),
                   agent_fallback_rows=sum(bool((r.get('meta') or {}).get('fallback')) for r in rows))

if __name__=='__main__':
    results=[row for arg in sys.argv[1:] for row in metrics(Path(arg))]
    if not results:sys.exit("No episode summaries")
    w=csv.DictWriter(sys.stdout,fieldnames=results[0]);w.writeheader();w.writerows(results)

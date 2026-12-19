"""Observe retained allocations at equivalent boundaries in a single long-lived policy."""
import csv
import gc
import sys
import tracemalloc
from pathlib import Path

from switch_replay import Agent, run

def rss_kib():
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1])
    return None

if __name__ == "__main__":
    policy = Agent()
    tracemalloc.start(1)
    writer = csv.writer(sys.stdout)
    writer.writerow(["batch", "cumulative_fake_episodes", "cumulative_calls", "live_python_kib",
                     "current_rss_kib", "visit_keys", "blocked_edges"])
    episodes = calls = 0
    for batch in range(1, 9):
        result = run(policy)
        episodes += result["replayed_episodes"]
        calls += result["calls"]
        gc.collect()
        live = tracemalloc.get_traced_memory()[0]
        writer.writerow([batch, episodes, calls, round(live/1024, 1), rss_kib(),
                         len(policy.visits), len(policy.grid_blocked)])
        sys.stdout.flush()

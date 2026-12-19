# Update habit

Claude cannot reach GitHub from its sandbox, so every milestone ends with a commit
made in the repo and handed over as an incremental bundle:

    git pull /path/to/update.bundle main   # fast-forwards your clone
    git push                               # publishes it
    git tag -f synced && git push -f origin synced

Commit rules: one idea per commit, say what was measured and how many runs it rests on.
Direct pushes are possible if the repo is cloned where Claude has network access
(for example Claude Code on your machine).

# What only Kaggle can tell us (do these on your account)

The sandbox I work in has 1 CPU and no GPU, runs real games at 0.1-1x speed and cannot reach Kaggle's
hosted scorer. These are the measurements that need your account, in order of value. Send the output back.

## 1. Environment probe (5 minutes)
In a Kaggle notebook with the competition dataset attached, in the same session as this repo (upload it as a
dataset or clone it):

    !python scripts/kaggle_probe.py --kit /kaggle/input/<the folder that contains the gga package>

Why: it reports CPU count, RAM, GPU, whether Tesseract and PyTorch exist, and how long one agent decision takes.
If there is a GPU or PyTorch, a small learned model becomes possible; if not, the hand-written design stays.

## 2. Notebook runs end to end (10 minutes)
Run every cell of `GGA_Offline_Agent.ipynb` (it writes agent.py, then starts the competition server).
Report: any red error, and how long the server cell runs before it reports ready.

## 3. One real soak (about 1 hour wall time)
    !python qa/local_soak.py --agent /kaggle/working/agent.py --out /kaggle/working/soak --minutes 10 --games off_line blarglike

Report: final score frames, the cadence line in each `episode.json` (replies, refused, behind, lag), and the wall
time per game. This is the only real evidence on 10-minute stability and speed.

## 4. Hosted submission (when 2 and 3 are clean)
Submit the notebook. Report the public score and any per-game breakdown shown.

Do not tune anything against the public score; it covers only 16 of 32 games.

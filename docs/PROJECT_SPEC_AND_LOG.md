# Haris’s offline Generalist Gaming Agent

**Checkpoint • 14 December 2026 • Work paused at Haris’s request**

The last requested run finished. One frozen release agent played Off Line, Blarglike, Cavebots and Asteroid Capitalist in sequence for 30 game seconds each. Across 595 accepted replies there were zero refusals, dropped inputs, reloads, relaunches or agent-worker restarts. 594 replies reached the next decision point. This verifies a short four-game transition. The ten-minute-per-game shared-instance test is still open. No external submission was made. Resume work only when Haris asks.

### Choose a reading path

- **New AI or teammate.** Read the current task, policy, results and [remaining work](#remaining-work-by-game-and-by-decision) before acting. The checkpoint is paused.
- **Developer or tester.** Use the reproduction commands, [execution sequence](#execution-sequence-once-haris-explicitly-resumes), and [original milestone specification](#appendix-a--milestone-1-specification). It includes the full F01–F36 register, tests and proposed promotion criteria.
- **Haris learning alongside the build.** Start with [how we learn](#how-we-learn-by-building), then read the [learning companion](#appendix-b--original-learning-companion) and [journal lessons](#appendix-c--the-21-journal-lessons). Both are included as text so a future AI can teach from the same material.
- **Interpreting history.** The first part of this file gives the current release and results. The December 5 design and early journal entries record what was known then. Their future-tense tasks and earlier counts are historical. The current workload table determines what is still open.

## Start here in a new chat

Haris is building one offline agent for Kaggle’s Generalist Gaming Agent competition and learning agentic AI through the development process. He wants implementation, testing, diagnosis, reproducible evidence and teaching together. You can understand the project from this README. To **run or edit** it you also need the source archive and competition dataset. To continue the journal you need the original Word document. Private file links may require Haris’s account. If a new AI cannot access them, ask for those specific attachments. A missing scratch directory alone does not mean the project is lost.

| File | What to do with it |
|---|---|
| [GGA_Overnight_Build.zip](https://chatgpt.com/library?file_id=libfile_fde3_f-0565c4cdb4348191b7da363b12d6db8c_21390f80c76c8191aa30242655ea04b3&account_id=personal) | Extract as the project. Contains this README, release, experimental policies, frozen baselines, notebook, tests, run evidence and dated handoff. |
| [generalist-gaming-agent.zip](https://chatgpt.com/library?file_id=libfile_4e2f1b03d1a081918a02a7ecac097f93&account_id=personal) | Extract separately. Locate the directory containing games.json, gga/, kaggle_evaluation/, kit/ and assets/. Only four practice games are distributed. |
| [GGA_Offline_Agent.ipynb](https://chatgpt.com/library?file_id=libfile_fde3_f-66ab13e32bd48191b6900f2fa19a81d0_21390f80c76c8191aa30242655ea04b3&account_id=personal) | Kaggle notebook with the frozen release embedded. The same notebook is inside the build. |
| [GGA_Learning_Companion_01.md](https://chatgpt.com/library?file_id=libfile_07d9b5f3e03c8191988f7ffbe4e62f33&account_id=personal) | Original design lesson, architecture and training alternatives, exercises and future teaching format. Full text in Appendix B. |
| [Agentic_AI_Learning_Journal.docx](https://chatgpt.com/library?file_id=libfile_fde3_f-a2fdc7d6a7dc819184c1c69270c3668a_21390f80c76c8191aa30242655ea04b3&account_id=personal) | Append lessons to this same document. Chapters 18–21 cover survival, reward evidence, recovery, matched comparisons and the checkpoint. |
| [GGA_Milestone_1_Development_and_Test_Spec.md](https://chatgpt.com/library?file_id=libfile_4eb6ebc9867c8191a1bc284796cea572&account_id=personal) | Acceptance criteria, failure cases F01–F36, sampling rules, test suites and per-game progress definitions. |

Use the newest dated entry in HANDOFF.md and the associated raw records. Older entries and docs/BUILD_HISTORY.md describe earlier releases and can contain superseded next steps. The archive deliberately retains failed experiments. A policy appearing under experiments/ does not mean the notebook uses it.

## The task and the agent’s boundary

One agent instance must play 32 real-time games across 10 genres, back to back for ten minutes per game. Four practice games expose their identities. The 28 hidden games provide pixels, an objective and controls. Public and private leaderboards each average 16 normalized game scores. A human baseline maps to 1 and no progress above the floor maps to 0. Local practice reports an unavailable official score. HUD numbers, such as 20 Blarglike points, are evidence in that game’s own units.

The policy entry point is `Agent.step(obs, tools) -> Action` in agent.py. The current frame is a JPEG in viewport coordinates. The protocol also exposes recent frames and up to eight historical images, timing, held inputs and feedback. The engine runs at 20 frames per second with a decision opportunity every four frames. A slow answer lands at a later opportunity. The 90-second deadline is an outer limit; in ordinary play even a fraction of a second matters. All startup must fit within 15 minutes.

| Input family | Semantics that matter |
|---|---|
| click, move, drag, scroll | Match coordinates to the native viewport after downsampling. |
| press_key, hold_keys, key_down, key_up | Use bindings from the controls and account for held keys and interrupted holds. |
| sequence | A short timed program runs while the agent thinks. An empty final input state can release held inputs. The protocol allows up to 200 steps. |
| skip and wait | Skip preserves a running program. Wait replaces the running program and idles. A refused action leaves existing input alone. Inspect the next observation before assigning credit or retrying. |

The deployed policy uses the supplied brief, pixels, timing and action feedback. Keep DOM access, game internals, evaluator scores, raw labels and QA instrumentation outside it. Use game IDs only in the external test runner and reports. On a new game clear per-game state. After an in-game restart clear attempt state. On input failure clear pending movement predictions so a refused key is never learned as a wall. The agent must work offline.

## What is shipped and why

**Frozen release SHA-256** `3c22b5919e19efc11324aee776900e49d7e261974238af0f282acb4325f4a36a`. Compare the actual bytes of agent.py with the notebook write cell before changing either. The release is a CPU policy using NumPy, SciPy and Pillow. It uses optional local Tesseract for occasional menu text. It has no model weights or remote inference service.

| Component in agent.py | How the release makes a decision | Main weakness |
|---|---|---|
| parse_brief and lifecycle logic | Read objective and control words, select a skill, identify key bindings, and keep one agent instance across games. | Unusual wording or multiple goals can select the wrong skill. |
| line | Estimate the player, track and hazards. Compare short future movement sequences and apply the first part of the preferred one. | Color and motion estimates can drift with a different camera or presentation. |
| grid | Locate the avatar, infer tile spacing and search reachable cells. Favor adjacent stairs, resources and new cells. Compare predicted and observed movement to learn blocked edges. | Detours can be more valuable than adjacent stairs. A dead avatar can remain visible. |
| aim | Find the player and candidate targets through colors, components and frame changes. Aim, move and hold fire together. | A colorful projectile or background object can resemble an enemy. |
| construct | Identify likely dig targets and try construction actions using visible feedback. | A tooltip can resemble a menu button. Q is hard-coded in the frozen construction skill. |
| fallback exploration | Use parsed keys or visual pointer targets when no specialized skill applies. | An input can cause visible motion without advancing the actual goal. |

This architecture made perception, decisions and failures inspectable within the 200 ms cadence. A local vision-language model could interpret unfamiliar instructions and scenes more flexibly but needs weights, startup budget and latency measurements. An imitation or reinforcement-learning policy would need representative demonstrations or meaningful training rewards. A hybrid could keep a fast controller and ask a slower planner for occasional advice, with stale plans discarded after a state change. These remain alternatives. No live result in this project establishes their ranking.

## What the measurements support

| Game or check | Verified result | Where to inspect it |
|---|---|---|
| Off Line | One complete 600-second matched pair. Release first attempt 432, best displayed 433. Start-only first and best 46. Both runs had 2,999 replies. Final live release counter 324. | evidence/completed/offline_endurance, evidence/completed/control_retry, evidence/menus |
| Blarglike | At the same 189-second game time, flower-detour 20, release 4, started-idle 0. At 20 seconds both active policies had 4. By 40 seconds the flower policy had 16 and the release had exhausted its battery. All three nominal ten-minute jobs wall-capped. | evidence/dec13/matched/hud.csv and source crops; release, flower and start_only episode summaries |
| Blarglike recovery | Experimental flower_stall_v2 reached floor 5 with four nutrients in normal play. In a separate controlled 51-second trial it pressed R at 35.8 s with zero battery, had 46 battery at 40.0 s and finished on floor 2. A test lead-in induced the terminal state. | evidence/dec13/induced, induced_frames, short_matched, stall_replay.csv |
| Cavebots | At 1.0 harness seconds both battles were visible. Start-only defeat was visible by 95.8 s and its own panel read 90 s. The active flower-and-brief revision still had a live Core at 179.8 s. This gives a conservative advantage of about 83 seconds on one pair. Its exact death time is unknown. | evidence/dec13/cave_survival, evidence/scan_control, evidence/scan_active |
| Asteroid Capitalist | In the frozen release recording at 5.4–5.8 s, a projectile approached an enemy, an explosion appeared and cash rose from $0 to $20. A separate induced recovery probe showed re-entry into active play after the final-life menu. | evidence/dec13/asteroid_reward, evidence/completed/release_transition, evidence/ast_warm_frames |
| Reliability and transfer | 14 regression and endurance-gate tests passed. An extended replay used 256 fabricated episodes and 1,024 decisions on one agent. The build-key experiment passed 13 authored brief cases and three recorded-frame action checks. Toy goal-distance tests succeeded on eight color/binding cases. | tests/, evidence/dec13/release_tests.txt, reset_memory.csv, binding_transfer.csv, evidence/goal_distance.csv |
| Four-game checkpoint | Release completed 30 seconds each in order Off Line, Blarglike, Cavebots, Asteroid Capitalist. Accepted replies 149, 148, 149 and 149. Zero lost inputs or worker restarts. A separate 600-second-per-game attempt ended during Off Line at trace time 397.6 s without an episode summary. | evidence/dec13/soak_retry and soak_incomplete |
| Submission packaging | Real IPython setup and writefile succeeded in three temporary directory layouts, producing identical source. The final cell unconditionally calls server.run(). Earlier direct adapter tests used a transport stand-in. Hosted startup, placeholder parquet and hidden-game scores remain unverified. | qa/notebook_cells.py, evidence/dec13/notebook_cells.json, evidence/adapter_result.json |

Only **1 of the 12** requested full candidate/control pairs is verified. The Cavebots survival advantage belongs to the earlier active revision. The production notebook still uses the frozen release. All Blarglike comparisons used the public daily board. Timing changes can produce different trajectories. Sample-specific tests, repeated screenshots and repeated runs on the same board supply different kinds of evidence.

## Experiments worth retaining

- **Flower detour** — experiments/flower_and_brief.py, hash prefix c8a23521ad778f99. Strongest matched Blarglike comparator. It can pass up a staircase beside the avatar. Test whether the score gain survives timing repeats and other layouts.
- **Recovery** — experiments/grid_message.py uses cropped OCR. experiments/flower_stall_recovery.py initially required too many pale pixels. experiments/flower_stall_v2.py, prefix 4700f36be616192f, combines three distinct failed directions, a margin message and an explicit restart binding. It passed the induced live recovery check. A text-like tooltip can still fool it.
- **Cavebots menus** — experiments/menu_context.py also checks the surrounding screen before treating a shape as a button. It reduced observed menu intents from 11 to one in the recorded comparison. The lifetime gain attributable to this change is unknown.
- **Unfamiliar controls** — experiments/brief_bindings.py grounds build keys in the brief. The recorded controller issued K and B when instructed and omitted the build key when unspecified. experiments/explore_goal_distance.py used a goal-related signal where an explorer rewarding local pixel change kept toggling a lamp. The synthetic fixture has explicit colors and simple dynamics.
- **Baselines** — use baselines/start_only.py to repeat the exact earlier Off Line control. baselines/open_and_idle.py opens the four published control styles and then skips. baselines/idle.py is neutral from the outset. Starting a game can itself produce points; these baselines answer different questions.

## Reproduce from another machine

Use Python 3.11+ and a compatible headless Chromium environment. The latest development runtime used Python 3.12, NumPy, SciPy and Pillow. Local runner dependencies include Playwright 1.60.0, FastAPI and Uvicorn; install the browser’s system libraries if needed. FFmpeg and Tesseract are used for offline video/HUD analysis. IPython is needed for the notebook-cell check. The hosted evaluation package also imports gRPC and Polars. Inspect the attached kit before installing anything in a disconnected notebook.

Set PROJECT to the extracted build and DATASET to the directory containing games.json. Use a **fresh output directory** for every run. The following Bash commands use the normal shipped harness.

```bash
export PROJECT=/absolute/path/to/extracted-build
export DATASET=/absolute/path/to/extracted-dataset
export PYTHONPATH="$DATASET:$PROJECT"
export GGA_HEADLESS=1
export OPENBLAS_NUM_THREADS=1
# On compatible Linux hosts using the extracted bundled browser
export PLAYWRIGHT_BROWSERS_PATH="$DATASET/kit/browsers"
cd "$PROJECT"
sha256sum agent.py
python -m unittest discover -s tests -v
python qa/notebook_cells.py "$DATASET"
python qa/check_adapter.py --dataset "$DATASET"
python qa/stalled_grid.py
python qa/binding_transfer.py
python qa/switch_replay.py
python qa/reset_memory.py
```

To verify the controller with actual pixels and reproduce a matched trial:

```bash
cd "$DATASET"
python -m gga.runner --game blarglike --agent "$PROJECT/experiments/flower_and_brief.py" --minutes 1 --out /tmp/gga_flower_fresh
cd "$PROJECT"
python qa/run_pair.py --dataset "$DATASET" --game off_line --minutes 10 --control "$PROJECT/baselines/start_only.py" --out /tmp/gga_offline_pair_fresh
python qa/summarize.py /tmp/gga_offline_pair_fresh/start_only /tmp/gga_offline_pair_fresh/candidate
python qa/cadence.py /tmp/gga_offline_pair_fresh/start_only /tmp/gga_offline_pair_fresh/candidate
```

For the shorter four-game checkpoint use the following command. The local test uses the shipped Game class, AgentSession and turn loop, a single persistent worker, sparse screenshots and a separate wall-time allowance. For a full local soak change minutes to 10, use a fresh output and allow enough uninterrupted wall time. Keep the official runner results labeled separately.

```bash
python qa/local_soak.py --agent "$PROJECT/agent.py" --out /tmp/gga_soak_fresh --minutes .5 --wall-s 360 --games off_line blarglike cavebots asteroid_capitalist
```

To reproduce the induced recovery test, set GGA_QA_EVIDENCE to a fresh writable directory and run gga.runner on blarglike using qa/flower_recovery_probe.py for .85 minutes. That QA wrapper intentionally drains the battery and hands the terminal scene to the candidate. Exclude the wrapper from the competition notebook. For matched video HUD extraction, qa/blarglike_hud.py expects completed POLICY/blarglike run directories with their original WebM files. The compact archive includes selected crops, input traces and hashes. Exact original videos may need to be recovered from the original machine, or new recordings made.

## Evidence and release discipline

1. Before a run, check existing processes, source hashes, run.json, steps.jsonl and episode.json. On the original machine inspect work/endurance/cave_control, work/cave_tactical_trial, work/nutrient_trial, work/revision, work/check03 and work/dec13 under /workspace/scratch/32d8dfbe3fd3. Look in the packaged evidence first on a new machine.
2. Record the question, game, policy, comparator, seed, duration, order and instrumentation. Use one browser job at a time for performance comparisons. Match first attempts separately from full episodes. A successful restart can improve the latter without improving the former.
3. A missing episode summary means incomplete. A runner can report “ok” after hitting its wall cap. Read elapsed_s and wall_capped_s. Preserve the partial trace and retry in a new directory. Never stitch two partial attempts into one full episode.
4. Record accepted, refused, dropped, fallback and late replies. Check both game time and wall time. The HUD is the game evidence; input logs show intent and delivery. Use nearby screenshots to verify a state change. A score of null is unknown locally. Never add individual life scores or infer a victory from activity alone.
5. Keep changes in a separately named candidate until tested. Check the intended task, controls, regressions, decision latency, cross-game resets and false recoveries. Preserve the strongest verified source and comparator. For a promotion, update the notebook write cell and verify the full source hash again.
6. After meaningful work, update HANDOFF.md, this README if the project state changes, and the same Word journal. Package source, evidence, commands, limitations and next-run priorities. Deliver durable copies and verify archive integrity, notebook parity and rendered document pages.

## Next work when Haris resumes

1. Choose the validation lane before changing code. **Release endurance:** collect the other two matched Off Line pairs on the frozen hash, then three matched pairs for each remaining game. **Blarglike improvement:** freeze a flower/recovery challenger and compare first-attempt and full-episode results against both release and started-idle. Keep denominators and source hashes separate.
2. Run the full four-game, ten-minutes-each, one-instance soak on a sustained machine. Repeat with a fresh process and examine memory at matching boundaries, valid replies and restarts. If rendering runs slowly, report actual wall and game time and label any extended wall budget.
3. Test natural recovery repeatedly. Probe misleading overlays and delayed inputs. Test unfamiliar wording, control remapping, distractors and goals that require temporarily moving away from the target. Keep a held-out set before tuning. Hidden games remain unavailable.
4. Verify the notebook in an authorized offline Kaggle environment with the competition dataset attached. Its final cell must run the real inference server. An ordinary saved run should generate the placeholder submission.parquet. Only an official competition rerun evaluates all 32 games. External submission, payments and credit renewals require separate authorization.

## How Haris wants to learn and collaborate

Use simple English alongside working code. For each new or modified concept, explain what it is, where it appears in this agent, why we chose it, how it works, the benefit, the failure mode, a realistic alternative, what would change under that alternative, what we actually tested, and where Haris could reuse it. Separate a test result from a prediction. Connect engineering decisions to agentic concepts such as observation, state, planning, action, feedback, credit assignment, recovery and transfer. Keep the explanations cumulative in the journal. Disagree when evidence contradicts a proposed idea.

**Example lesson.** A wall and a dead avatar both look like “my move did nothing.” One failed move gives weak evidence. Three different failed directions, a message on screen and a declared restart key give a stronger reason to try R. Seeing battery return to 46 verifies what the action accomplished. A browser agent can use the same reasoning after Save by looking for the newly persisted record. A high-cost action such as a purchase needs a stronger success check before a retry.

## Remaining work by game and by decision

Haris asked how much work is left. The code exists and has played every published practice game. **Validation is the largest remaining job.** A pair means two complete episodes with matching settings, one using the candidate and one using start-only. Keep the original Off Line control for repeated comparisons.

| Practice game | Verified full pairs / target | Still to run | Primary comparison | Trap to check in the evidence |
|---|---:|---:|---|---|
| Off Line | 1 / 3 | 2 pairs, 4 episodes | First-attempt score and best displayed score over a full episode | Idle after start earns points. Restart clears the current counter. |
| Blarglike | 0 / 3 | 3 pairs, 6 episodes | Changes in floor, nutrients and the displayed score | The avatar remains visible after death. Picking up a battery alone does not establish objective progress. |
| Cavebots | 0 / 3 | 3 pairs, 6 episodes | First and best single-Core survival; document confirmed digging or building | A battle that is still running has only a lower bound on its lifetime. Use the same clock for both sides. |
| Asteroid Capitalist | 0 / 3 | 3 pairs, 6 episodes | Cash and visible kill-associated rewards | A fired shot can miss. Tie at least one reward to an actual target and a before/after cash reading. |

That leaves **11 pairs, 22 episodes, 220 minutes (3 h 40 min) of game time**. The separate endurance requirement is two four-game sessions, each using one agent instance for 10 minutes per game, with a fresh process for the second session. That is **another 80 minutes**. If run separately as planned, the combined lower bound is **five hours of game time**, before loading, slower rendering, failed trials, evidence review or hosted validation. We have no reliable wall-time or credit estimate. The 30-second checkpoint and induced recovery probes answer useful questions but earn no ten-minute pair. A percentage of pairs completed is not a percentage of the whole project.

### Execution sequence once Haris explicitly resumes

| Order | What to do | What to record or deliver | How the outcome changes the next decision |
|---|---|---|---|
| 1. Recover the exact experiment | Open the latest README, HANDOFF.md and original Milestone 1 criteria. Verify the notebook and agent hash, environment, previous results, current processes and any scheduled-run reports. | A ledger of completed, capped, interrupted and missing runs; one owner for each output directory. | Reuse evidence for the same build and settings. Preserve partial work and give genuine retries new paths. |
| 2. Freeze a comparison | State one question. For timing repeats use the same release, comparator, dataset, seed, duration and instrumentation. Keep experimental policies in a separate lane. | Full hashes, trial number, seed/salt, declared proxy, planned attempts, game-clock budget and actual host conditions. | A different policy hash begins a different series. One lucky challenger cannot inherit the release's earlier results. |
| 3. Establish control and progress | Run the two missing Off Line repeats, then work through the other three rows of the table. Run heavy browser jobs sequentially. Record first attempts and full episodes separately. | Both episode summaries and traces; objective crops, first confirmed active scene, number of recoveries, raw progress and paired deltas. | With three comparable pairs, report all three deltas and their median for that game. Keep tied, unreadable or censored outcomes explicit. |
| 4. Resolve candidate questions | Compare the strong flower route with the release and the calibrated restart candidate. Probe terminal and live lookalike screens. Compare Cavebots menu filtering under matched game conditions. | Original failure, changed rule, old and new behavior on the same case, false restarts, natural and induced recovery opportunities and cadence. | Promote a change only when its intended benefit survives the comparison and earlier behavior has been tested. Otherwise keep it experimental and record why. |
| 5. Exercise the same instance over time | Run all four real games in sequence for the full budget twice. Collect memory and action statistics at comparable boundaries. Use distinct output roots for the two sessions. | Ordered game summaries, actual elapsed times, process restart counts, memory samples, p50/p95 decision time, next-grid share, skip share and missing receipts. | Inspect stale state after switches, retained memory and degradation over time. Synthetic resets are useful for isolating a bug; real sessions establish endurance. |
| 6. Challenge transfer | Set aside new descriptions, controls and scenes before tuning. Change one factor at a time, then combine changes. Include decoys and goals that require a temporary detour. | A labeled holdout list, expected behavior, failures and counterexamples. Record whether a salted run actually changed the visible layout. | If failure is recognition, test a perceptual change; if the target is recognized but reached too late, investigate timing or control. |
| 7. Package and verify | Run the regression suite, compare notebook/source bytes, load the agent through the adapter and check eager startup in an authorized offline Kaggle environment. | Exact artifact versions, cold startup duration, real server readiness and a placeholder parquet from an ordinary saved run. | Packaging readiness, gameplay evidence and an official leaderboard result have distinct gates. Leave external submission to Haris unless separately authorized. |

Record a change to the order when evidence warrants it. A host that wall-caps both policies needs diagnosis before spending another pair on it. No new training stage has been committed. The next architecture should follow a measured failure the present approach cannot resolve.

### How to read one trial like a tester

1. Read run.json for the source hash, game list, seed and requested time. Read episode.json for status, actual time, cap and cadence. With a missing summary, record the last trace time and mark the trial incomplete.
2. Pick one input in steps.jsonl. Read its source frame, tool, parameters, acceptance, effect frame and any replacement or dropped input. `effect_frame − frame` is the action delay in game frames. Four frames are 200 ms. It measures a different part of the system from `meta.decision_ms`.
3. Locate the outcome using a later observation or align the recorded video using `action_sent_wall_s − video_start_s`. Read the visible HUD crop. A menu transition, an accepted request and progress toward the goal are three separate claims.
4. Compare the same game time on both sides. For the shared Blarglike reading the test used 189 seconds although all three runs requested 600. For the Cavebots comparison report the lower bound; for the induced test record the first playable state after R. Preserve raw crops even if OCR fails.
5. Write the narrowest supported conclusion and the test that could overturn it. Example: the flower policy improved displayed score on the tested daily board. A different layout, reply timing or low-battery detour could reverse that ranking.

### Submission and version selection

The competition brief describes selecting up to two final submissions, with the better private score used for the final ranking. The four practice games are on the public side. The brief reports typical rerun variation of about 0.001–0.01 for submissions whose sampling or timing changes; this is competition context, not a measured noise level for our agent. In an authorized Kaggle run, attach the dataset and any offline dependencies, write /kaggle/working/agent.py and run the notebook's unconditional final server cell. Save & Run All produces the placeholder required by the version viewer. The competition rerun plays all 32 games; the brief estimates about six hours for a result. The current checkpoint has no official submission or rank.

## How we learn by building

There are two learners here. **Haris learns** by predicting what code will do, inspecting an actual trace and explaining the result in his own words. **The agent adapts** by recording observations such as a failed movement direction and using that memory on the next decision. Most release logic is programmed; those updates do not train neural-network weights. Preserve that distinction when using phrases like “the agent learned.”

A future collaborator should teach at the point of a change, including a revision to an old idea. Use straightforward English and then name the precise AI concept. Keep work moving while Haris is away. Leave worked examples and self-checks he can revisit without holding up authorized tests.

| Part of each lesson | What to put in the same learning journal |
|---|---|
| What and why | Name the practical problem, explain the agentic concept in one sentence and connect it to the objective. |
| How it works here | Give the file and function, the input, the state remembered, the choice it makes and the next observation that could confirm it. Explain any new library operation that changes the behavior. |
| Choice and tradeoff | State the benefit, resource cost and failure mode. Compare a credible alternative. Explain its expected behavior on this case and label the expectation as a prediction until tested. |
| Build and test | Record the baseline, hypothesis, implementation, settings, expected result, actual result, evidence path, surprises and next decision. For an edit, show the old and new results on the same case and check for regressions. |
| Transfer | Give a concrete future assignment with a different interface. State what the same principle would verify there and what assumption would break. |
| Recall | Give one trace-reading or prediction question, a worked answer and a short interview question that Haris can answer without memorizing code. Revisit it when the concept next appears. |

**Worked lesson — credit assignment.** A key makes a lamp flash. Did that key help the agent reach the gate? The flashing proves that the key affected the scene. In the toy exercise, rewarding local change encouraged the explorer to toggle the lamp. Measuring whether the player approached the stated gate led to success on eight simple combinations. Distance has its own failure mode: a wall can make the best first move lead away from the gate. A search over a usable map could account for that detour, at the cost of constructing the map. In a document assistant, a spinning indicator proves the interface responded; checking the saved document's requested field gives evidence of task progress.

**Worked lesson — state estimation and recovery.** Read evidence/dec13/induced_frames/00716_after.jpg and 00800_after.jpg. The first shows zero battery when the candidate requested R; the second shows 46 battery. The HUD and later movement support a successful restart. One failed direction alone could be a wall, and a pale line alone could be a tooltip. The candidate combines both clues with an explicit binding in the brief. OCR could read the actual word “restart,” but a text reader adds computation and a deployment dependency. For a future booking agent, a pending payment is a much more costly retry: look up the transaction first and verify its status before repeating the action.

**Worked lesson — real-time planning.** A fast planner can still send a late command. The earlier delay probe observed all twelve undelayed and all twelve 50 ms inputs at the next four-frame grid, while all twelve 150 ms inputs landed eight frames later on that host. The probe skipped its deliberately expired 300 ms plans. Ask Haris to calculate what eight frames mean at 20 fps. Answer: 400 ms of game time. Changing the detector makes sense if recognition is slow; it does little for a stale result already sitting in a queue. A live desktop assistant can similarly attach the source window and screen version to a proposed click and discard it if the dialog has changed.

### Transfer to future agents and assignments

| Reusable idea | Example assignment | Observable success signal | Where the analogy breaks |
|---|---|---|---|
| Brief grounding and tool selection | A support agent reads a request to amend a draft and chooses an edit tool. | The requested field changes to the specified value in the correct draft. | A word like “send” in quoted text may describe someone else's request. |
| Working memory and task boundaries | A tutoring agent carries the current exercise, learner answer and misconception through a lesson. | Its follow-up addresses the same exercise and a new student's session starts cleanly. | Persistent preferences and temporary answers have different lifetimes. |
| Planning and feedback | A warehouse robot routes around a blocked aisle and observes its position after each move. | The robot and package reach the intended bay. | A moving person makes a previously valid route unsafe. |
| Verification and uncertainty | A retrieval assistant answers a question using a manual. | The cited passage actually supports the claimed answer. | Retrieving a similar paragraph can still give the wrong version or procedure. |
| Causal baselines and testing | An automation claims to speed up ticket handling. | Compare matched cases against the ordinary workflow and track incorrect resolutions as well as time. | Easier tickets assigned to one side can create a false advantage. |
| Bounded retries | A form agent sees a timeout after creating a record. | Query the saved record or request identifier before another attempt. | A mistaken retry can create duplicates, unlike a harmless local game restart. |

### A short handoff instruction Haris can paste into a new chat

> Read this README through the current checkpoint and workload table first. Treat the appendices as the design and learning record. Explain the frozen agent and first unfinished comparison to me in plain English. Tell me which claims are measured, which are experimental, and which evidence you would inspect first. Work is paused until I ask you to resume. When I do, build, test and teach together; preserve the release, update the same Word journal and save reproducible evidence after each meaningful change. Ask only when a genuine blocker or an authorization decision needs me. Never submit externally, purchase anything, renew credits or start duplicate jobs on my behalf without the required authorization.

## Source and experiment map

The code, screenshots and input logs travel with the build. The separate competition archive supplies the game engine. A new AI with only this README can explain the plan and results; it needs the linked files to inspect pixels or execute the agent.

| Question to investigate | First place to look |
|---|---|
| How did the first playable controller become the current one? | docs/BUILD_HISTORY.md, HANDOFF.md and the dated journal lessons below. baselines/first_playable.py, grid_before_normalization.py and floor3_adaptive.py preserve intermediate implementations. |
| Was the experimental survival benefit attributable to a particular build? | Compare run.json hashes for the started-idle and active recordings. Use qa/cave_defeats.py, qa/cave_survival_clock.py and evidence/dec13/cave_survival. The tactical partial trace without a summary earns no full trial. |
| Which change improved the Blarglike score? | Compare experiments/flower_only.py, flower_and_brief.py, flower_stall_recovery.py, flower_stall_v2.py and the frozen grid code. Compare matched timing and check outcomes before attributing the difference to any one edit. |
| Can the controller recover after failure? | qa/off_line_recovery.py, asteroid_recovery.py, cave_recovery.py, grid_message_recovery.py and flower_recovery_probe.py. Retain grid_recovery_original.py as the earlier full-frame OCR test failure. |
| Which frames actually show progress? | qa/off_line_menus.py, off_line_score_samples.py, asteroid_reward.py, blarglike_hud.py and restart_events.py. The archive carries original traces and selected crops. A blank OCR value stays unknown. |
| Does a rule transfer beyond its calibration examples? | qa/grid_robustness.py, menu_context.py, binding_transfer.py, toy_controls.py and goal_distance.py. Keep track of which scenes were used to tune thresholds. |
| Is a slowdown in policy logic, transport or browser rendering? | qa/latency_probe.py, cadence.py and the timing fields of the matching steps.jsonl. Record whether the run saves frames and whether other browsers were active. |
| Can the same process play the next game cleanly? | qa/switch_replay.py, reset_memory.py, local_soak.py, the short retry summaries and the incomplete long trace. |
| Which tests say anything about Kaggle deployment? | qa/notebook_cells.py, qa/check_adapter.py and the notebook final cell. The local adapter test replaces the transport base. Only the authorized hosted check establishes actual deployment readiness. |

When diagnosing a reported failure, retain the specific failed command, policy hash, first relevant frame, error text and actual time reached. Fix the smallest demonstrated cause, safely retry in a fresh directory and record both runs. For an overnight request, inspect previous jobs and reports before starting work. Stop on cancellation, a requested checkpoint, verified exhaustion of the current allowance or completion. A harness wall cap concerns one game's elapsed wall time and does not establish account-credit exhaustion. No purchases, renewals, external submission or duplicate scheduled jobs were authorized. The current pause takes precedence over the earlier overnight instruction.

## Appendix A — Milestone 1 specification

Original design and test specification from 5 December. Read its proposed component breakdown and gate thresholds as planned engineering choices. The release-status table above gives the later measured results.

<details>
<summary>Read the full text</summary>

### Generalist Gaming Agent — Milestone 1 development and test specification

**Decision.** Build a CPU-first, identity-blind baseline that reads a game brief, starts play, executes and observes short actions, recognizes progress, and recovers. The deliverable is a runnable controller plus evidence showing exactly where it succeeds or fails. One external interface, one agent instance, and one set of selection rules serve all four public games.

**Basis.** Uploaded public distribution `v0.1.3-266-g5069720`, protocol 1.3, and the supplied competition brief. Timing targets, trial counts, retry limits and promotion criteria below are proposed engineering choices. Status at specification time is source inspection plus seven static validator probes. Gameplay, latency, recovery rates, startup and packaging are unmeasured.

#### 1. What the milestone proves

1. Given only the documented hidden-game observation fields and tool schemas, the agent can infer a usable goal, start binding, and at least one gameplay binding. Unsupported wording produces an explicit unknown.
2. The agent enters active play, uses the advertised inputs, and verifies a resulting change relevant to the objective on each public game.
3. It distinguishes acceptance, physical response, and progress. It can give a reason for a move, wait for its visible effect, and change tactics when evidence contradicts the current hypothesis.
4. It recovers from a real restart screen, a refused input, and a simulated reload without confusing an attempt with a new game. The same agent survives sequential games without carrying held keys, old coordinates or plans between them.
5. Its fast control loop has measured action-landing delay. Every pass can be audited with a trace and frames or video. A missing measurement is recorded as unknown.

This milestone tests the architecture on public examples under identity masking. Those games have already been examined. Transfer to truly unseen games and a private leaderboard score remain separate questions. A new model, training pipeline, public leaderboard target, specialist keyed on game ID, and full game mastery are deferred.

#### 2. Harness facts and apparent inconsistencies

| Issue | Reconciliation and consequence |
|---|---|
| Windows development and the full local runner have different platform needs | The shipped runner uses POSIX signals, process groups and inherited file descriptors. The worker shutdown also refers to SIGKILL. Use Windows VS Code for editing and pure-policy tests, and a Linux session for official harness evidence. In headless mode the runner can omit Xvfb. It checks for at least 2 GB free under the output directory. |
| The runner advertises named built-ins | `gga/agent_worker.py::load_agent` says the participant package omits the repository's `agents/` directory. The ZIP confirms that. Use `submission/agent.py` for the packaged baseline. Supply explicit local files for idle, start-only and the candidate. |
| The 200 ms grid sounds like a 200 ms processing allowance | The reply must reach the harness in time for the next eligible point. The protocol quotes up to roughly 150 ms and the starter gives about 130 ms as practical guidance. The 90 s timeout is a separate failure boundary. Instrument the actual effect frame. |
| A screenshot and its accompanying inputs look simultaneous | The grid image is normally drawn before the new input is applied. Held inputs, program and acknowledgment are post-application. Some HTML/CSS reactions can appear early. For causal tests, inspect later rendered frames. |
| `obs.frames` sounds like all frames since the last decision | It is the most recent grid's frames, typically four. `image` duplicates the last one. `history` fills the earlier gap with up to eight samples, which can be uneven in time. Use timestamps and track missing intervals. |
| An accepted action appears successful | `ok` establishes protocol acceptance only. A legal press can occur during an animation, point at an empty tile, or trigger an irrelevant menu. Verify an expected consequence. |
| Idle, skip, release and waiting appear equivalent | `skip` preserves the existing program. A valid non-skip normally replaces it. A refused action preserves the old program. `wait` can preserve some held inputs. `wait(release_inputs=True)` explicitly releases everything. |
| A sequence duration appears to end a hold automatically | Steps describe the complete held state. The last state may persist until the watchdog, ten seconds after program end. End a bounded movement with an explicit empty state. `skip` does not refresh the watchdog. |
| A local score column implies reward access | The public reader registry is empty. Local runner score fields can be null. The private evaluator, HUD readings, and independently labeled proxy values are separate. |
| A successful Kaggle save appears to verify gameplay | The ordinary gateway writes a placeholder parquet. A cold offline import, live local game test and scored Kaggle rerun answer distinct questions. |
| Local timeouts look recoverable | The local supervisor can play skip and discard the late reply. Evaluation ends that game on a decision timeout. Reject a candidate with a local deadline violation. |
| Deterministic games imply identical repeated runs | Receipt timing, action sampling, render speed and host/local differences can change trajectories. Off Line also resets its own course generator per attempt. Timing repeats on one course are not independent layouts. |
| Full debug and timing runs appear comparable | With `--frames`, the runner saves images before calling the agent. Its agent-duration field excludes some of that cost, while game time advances. Time the release configuration separately from detailed diagnostic runs. |

#### 3. Components and build order

Keep `Agent.__init__()` and `Agent.step(obs, tools)` as the public interface. The logical components below can live together initially. Separate them when tests or profiling justify it.

| Order | Component and interface | Implementation details | Evidence before moving on |
|---|---|---|---|
| 1 | Reproduce the harness and establish comparators | Record archive version, OS, CPU, Python, Pillow, Playwright, Chromium and dependencies. Run the shipped file by path. Add two QA-only policies: always skip, and start once from the brief then idle with neutral inputs. Freeze both before tuning. | One trace and a playable recording. Start-only successfully starts, has no unintended holds, and takes no gameplay action afterward. |
| 2 | Observation adapter and state lifetime | Give the policy an allowlisted copy of the documented fields. Omit sample IDs, titles, genres, runner paths and experiment labels. Decode newest JPEG once. Carry actual timestamps, viewport and inverse transforms. Store compact tracks and a bounded ring buffer. | Same decision under ID deletion, arbitrary replacement and reordering of unrelated metadata. Two games back-to-back start with empty state. |
| 3 | Brief parser and scene recognition | Produce objective, start/restart bindings, gameplay bindings including target/button/order, candidate progress cues, and unknowns. Handle synonyms, negation, literal quoted controls, and tap versus hold. Classify menu, active, transition, terminal, unknown with confidence and frame ID. Use cropped OCR or visual button proposals only where needed. | A table of expected parsed fields for the four briefs and independently written paraphrases. Confirm entry and terminal scenes with real labeled screenshots. |
| 4 | Intent compiler | Translate intent into tool parameters using active viewport and tool schema. Support key taps/holds, complete simultaneous states, pointing/clicking, bounded sequences, explicit release and skip. Carry expected consequence and expiry in internal state. Use the harness validator in unit/trace tests. Cheap checks in the hot loop may replace full validation after equivalence tests. | Boundary, malformed-input, hold/release, interrupted action and coordinate round-trip tests pass. |
| 5 | Minimal reusable gameplay skills | Implement following a visible line and recovering from deviation, tracking an object while holding a button, moving one grid cell with confirmation, selecting a target using pointer plus key or click. Route from parsed bindings and visible evidence. Share targeting, tracking and acknowledgment across skills. | Each selected skill produces an effect that a reviewer can identify. Route also works with paraphrased briefs and masked metadata. |
| 6 | Progress and recovery | Give each active hypothesis an expected visual effect, a time window, and a test for contradiction. Maintain attempt best, session best, confidence and unknown fields. Handle terminal menus, refusal, dropped codes, frozen pixels and no progress. | Scripted failure traces pass, then one real terminal/start recovery per public game. |
| 7 | Measure, compare, package | Add compact, JSON-serializable metadata. Collect paired baseline and candidate runs. Render evidence from selected traces. Export the identical tested policy into the offline submission notebook and cold-start it. | Per-game scorecard, lag distributions, failure list, session soak and offline readiness evidence. |

##### State owned by the agent

| Lifetime | Examples | Clear or reconcile when |
|---|---|---|
| Process | Read-only configuration, available model weights if ever added, schema caches keyed by viewport, instrumentation settings | Process ends or configuration changes |
| Game | Parsed brief, frame/time anchor, viewport transform, skill hypotheses, per-game best visible progress | Elapsed time drops; also equal elapsed time with empty last action on a new first observation. An ordinary equal timestamp alone cannot reset the game. |
| Attempt | UI state, map/track estimates, current HUD reading, restart budget, current tactic | Confirmed ordinary death/restart, page reload or relaunch. Keep the episode clock and per-game best on a mid-game restart. Bound restart retries across a failed opening. |
| Action | Source frame, target, expected effect, deadline, proposed vs acknowledged action, predicted hold | Reconcile with `held`, `program`, `last_action`, cancellation or new scene. A lost input invalidates dependent predictions. |

##### A decision in execution order

1. Detect a new game. Separately interpret prior action reports and any dropped input. A reload or relaunch requires re-establishing the scene. An input or release failure requires reconciling held state and reacquiring the intended target.
2. Capture the current viewport, frame number and timestamps. Decode the latest image once and inspect additional samples only when the active tracker needs them. Reject stale targets after a transition or transform change.
3. Update any outstanding action using frames acquired after its effect point. Keep acceptance, observed physical effect and objective progress as separate fields.
4. In a menu or terminal state, execute the documented start or restart procedure. Confirm a scene transition. If it fails, try a different evidence-supported target. Do not repeatedly issue the same start action.
5. In active play, use the current skill while it is making progress or completing a legitimate wait. If evidence is weak, choose one short, brief-supported probe. An incomplete action may continue with skip; explicitly neutralize a hazardous outstanding hold when the scene changes.
6. Compile one valid reply. Attach compact diagnostic metadata. On an internal failure record the cause and use a bounded fallback determined by the current held state. Count every fallback. A caught exception still fails the clean-run gate.

**Proposed initial defaults.** Give a menu action up to two game seconds to show its expected transition, then reacquire the target. Allow two unsuccessful attempts at the same target before changing strategy. Require two distinct pieces of evidence, such as stable text and a consistent layout, before declaring a terminal scene from a noisy single image. For kinetic skills, begin with one- to four-frame actions and tune by measured effect. Turn-based animation, resource production, and waiting for danger use skill-specific timeouts. These values must be configurable and recorded with each run.

#### 4. Failure register

P0 invalidates the run or its evidence. P1 materially degrades play. P2 affects efficiency or maintainability. Priorities are initial triage. A recurring P1 that zeros a game is release-blocking.

| ID | Failure and how it appears | Prevention or response | Test or observable signal |
|---|---|---|---|
| F01 P0 | Missing package, browser binary, wrong Python ABI or Linux wheels on Windows prevents startup | Separate the local Windows environment from the offline Linux notebook. Pin compatible artifacts and test cold starts. | Run policy tests on the development machine and launch the harness on Linux. Cold-test the notebook offline. |
| F02 P0 | Wrong agent loaded, wrong working directory, missing supporting module, hidden lazy download or first-call model initialization | Use an explicit path, frozen artifact manifest, and a fresh-process smoke test. Package any necessary auxiliary files. | Record controller build ID, cold startup, and first-decision latency. |
| F03 P0 | Runner advertises a missing baseline, or version mismatch changes action behavior | Use explicit files and record the archive and protocol version. | Launch all comparators from the extracted ZIP in a clean directory. |
| F04 P0 | Exception becomes silent skip; malformed metadata fails serialization; timeout continues locally | Allow only JSON-native finite values and string keys, limit metadata sizes, count fallback reasons. | Test NumPy integers, bytes and NaN at the serialization boundary. Inspect exception logs and timeout notices. |
| F05 P0 | A blocked worker, slow OCR, initialization or unbounded queue consumes a game | Keep foreground CPU-only initially, bound work, expire requests, retain the last viable bounded action. | Inject a slow dependency. Inspect high-percentile latency, effect lag and deadline violations. |
| F06 P0 | New game inherits the last target, retry budget, keys, map or score | Explicit process/game/attempt/action lifetimes. Clear on the documented clock boundary. | Test decreasing clock, equal clock with empty report, and same instance across four games. |
| F07 P1 | A normal death is mistaken for a new game, or reload is ignored because elapsed time keeps increasing | Use visual terminal state and dropped codes separately. | Fixture for ordinary death, reload, relaunch, and input/release failure; verify correct state survives. |
| F08 P0 | Hidden identity leaks via title, genre, ID, exact brief fingerprint, seed, file path, game order or hardcoded public coordinates | Allowlist inputs; route on parsed semantics and geometry; keep QA labels outside the policy. | Mask and spoof IDs, paraphrase briefs, change order, review policy dependencies. |
| F09 P1 | Wrong objective or polarity: survival substitutes for kills, visible motion for progress, avoiding for collecting | Parse objective separately from helpful tactics. Store goal, unit, desired direction and contrary evidence. | Positive and negative brief pairs; an agent that survives without earning dollars must fail the combat progress test. |
| F10 P1 | Wrong key alias, tap/hold semantics, mouse button or ordering for a combined action | Parse bindings with verb, target, modifiers and release behavior. | Compare hover-then-key, right-click, held fire and single-step motion on real observations. |
| F11 P1 | Low confidence triggers random input, endless skip, or repeated clicks that reopen or leave a game | Use a bounded set of brief-supported probes with expiry and an explicit unknown state. | Count identical failed attempts, time to change strategy and time in unknown. |
| F12 P1 | Start, loading, terminal and play are confused; positive-sounding mission text hides a restart prompt | Combine text, persistent layout and visual transitions. | Menu and terminal fixtures include small prompts, hover states, animation and a still-active quiet screen. |
| F13 P1 | Wrong color channel, sprite scale, JPEG noise or changed object color defeats detection | Test RGB/BGR conversions, tolerate color ranges, combine shape, location and history. | Off Line re-acquisition after line color changes, JPEG recompression and scaled replay crops. |
| F14 P1 | Full-screen downsampling erases small text or the actor; HUD, cursor, particle or background becomes a target | Low-resolution scene pass plus high-resolution candidate crops, temporal persistence and confidence. | Label small text, cursor, decoys, hit flashes, and true target in selected frames. |
| F15 P1 | Mouse misses due to letterboxing, crop offset, resize, swapped axes, DPI assumptions or inclusive bounds | Keep one forward/inverse transform and native viewport coordinates. Reject materially inconsistent targets. | Pixel round trips at center, edges and crop corners on 640×640, 1600×900 and 1600×1000. |
| F16 P1 | Ego motion mistaken for enemy motion or progress; a pointer parked at the edge scrolls Cavebots | Estimate global motion separately; park the pointer inside a verified inert region after the action when appropriate. | Deliberate edge hover and camera pan must not generate a build/dig event. |
| F17 P1 | Duplicate, sparse or repeated pictures produce false velocity or frozen-screen alarms | Use actual episode timestamps; detect repeated samples; degrade confidence across long gaps. | Empty history, duplicate content, nonuniform history, repeated timestamp and stationary playable scene. |
| F18 P1 | An action is judged on its pre-input image, or a late plan aims at a vanished target | Associate source, effect, observation and expiry frames; confirm on a later appropriate frame. | Delay injections and a target that disappears between decision and application. |
| F19 P0 | Malformed tool, unknown key, invalid coordinate, excessive keys or conflicting durations is refused while a previous hazardous action continues | Validate tool and parameter bounds. Reconcile the running program before attempting recovery. | Known valid/invalid cases; after refusal verify the pre-existing program still runs. |
| F20 P1 | Model emits legal but useless long sequences; missing final release, duplicate taps or held fire after death | Short complete-state sequences with explicit terminal release when required; use skip intentionally. | Inspect held state across program end, watchdog, replacements and terminal transitions. |
| F21 P1 | Pointer movement drops held fire, interrupts a drag, or successive programs release keys unexpectedly | Represent concurrent inputs as complete desired state. Inspect actual held state at the next turn. | Steer while aiming/firing; interrupt and also complete a drag; verify release coordinates. |
| F22 P1 | Timing assumptions fail under key re-press, frame rounding, queued edges or animations | Prefer frame units for motor skills; require feedback for discrete grid movement. | Compare intended and actual frame transitions, check a wall bump and an ignored animation-time press. |
| F23 P1 | Progress proxy reads a high score, menu number, cash balance change unrelated to goal, or clock across attempts | Record source crop, confidence, units, attempt ID and best-so-far semantics. | Manually label increments, plateaus, resets and a misleading HUD. Report unknown when unreadable. |
| F24 P1 | Positive feedback loop rewards flashy animation, camera changes, repeated menu opening or inactivity that passively scores | Define a causal gameplay event and compare with start-only under matched conditions. | Visible score plateau with lots of motion, and score increase in a completely idle started game. |
| F25 P1 | Recovery never triggers, or recovery triggers while waiting legitimately | Use expected effects and skill-specific timeouts. Bound retries per distinct target/scene; back off and reacquire. | Slow animation, resource waiting, repeated wall bumps, no-op clicks and a genuine game-over. |
| F26 P0 | A trainer, debug runner or helper feeds DOM, internal state, evaluator score, file paths or raw host labels back to the actor | Keep the policy's input adapter narrow. Development labels and score calculations live on the evaluator side. | Dependency review and record/replay through the same policy boundary. |
| F27 P0 | Empty local score is treated as zero, high score as current attempt, or repeated lives are summed | Define the public-game proxy and store official score as unavailable locally. Separate attempt, episode and best. | Known reset fixture, missing-reader run and reviewer audit. |
| F28 P0 | Debug I/O, replay rendering, heavy frame dumps or disk exhaustion alters timing and hides regressions | Full frames for selected diagnostics. Minimal trace for performance. Render annotated video after the run. | Compare debug on/off with the same controller; monitor peak disk usage. |
| F29 P1 | Full JPEG observations or GPU tensors accumulate through the session; stale worker answers cross games | Bound queues and histories; store compact state; tag work with game/attempt/frame and reject expired results. | Sequential four-game soak, repeat references, sample memory at equal lifecycle points. |
| F30 P0 | Baseline is accidentally stronger/weaker, or instrumentation differs between competitors | Freeze comparator versions and initialize neutral inputs identically. Match runtime, instrumentation, trial length and seeds. | Review baseline replay and compare run manifests before calculating differences. |
| F31 P0 | Training/test screenshot leakage, tuning on holdouts, or pooling all rows hides one failing game | Split by episode/game; preserve a held-back challenge and per-game denominators. | Fresh brief paraphrases and held-out replay fixtures. Report every trial, including zero and unknown. |
| F32 P1 | Score improvement on one deterministic course is generalized to new games or independent seeds | Label timing repeats, layout diversity and held-out games separately. | Off Line repeated-course label, shuffled order, stress variants and external-game follow-up if rules permit. |
| F33 P0 | Placeholder submission, server readiness or 90-second survival is recorded as proof of policy quality | Run packaging, functionality, real-time performance and gameplay as distinct gates. | Separate pass/fail status and evidence for each gate. |
| F34 P1 | Missing trace fields, wrong clock basis or a terminal action without a later observation corrupts results | Join by game, attempt and frame; use runner clock fields for their documented purpose. Mark unobserved outcomes explicitly. | Compare a replay with trace metadata and report eligible/missing counts. |
| F35 P1 | Overstated confidence from a small sample, a single lucky kill, or testing only successful restarts | Freeze trial counts and report per-game raw outcomes, natural recovery opportunities and failure clips. | Publish each matched result and denominator. Controlled rare-event tests remain separately labeled. |
| F36 P1 | New mechanics, ambiguous instructions or unseen UI exceed the skill vocabulary | Surface an unknown reason, try a brief-supported hypothesis, record evidence and change tactics after a bounded trial. | Withhold a mechanic or synonym; agent should remain valid and explain what it could establish. |

#### 5. Game-specific acceptance and comparators

Name and label each game only in the test runner and report. The policy receives its normal descriptive brief and screen. Idle means a permanently neutral agent. Start-only means enter the first attempt and remain neutral afterward. For a fair test of post-start skill, compare matched **first attempts** separately from full episodes, where a working restart handler can itself yield a gain.

| Game | Minimum active-control evidence | Visible objective proxy and traps | Recovery evidence |
|---|---|---|---|
| Off Line | A verified avoidance or corrective movement followed by reacquisition of the line and resumed progress | Current-run HUD increase and best displayed current-run value; label the separate high-score field. The player begins on the line, so standing still already earns progress. | Observe the return menu, issue Space once, confirm new active scene and a fresh attempt counter. |
| Asteroid Capitalist | Show a tracked target, actual aim plus held fire, and at least one verified kill-associated reward event | Use visible dollar gain where legible; manually verify the kill/reward association in replay. Shots, aim movement, or survival alone are insufficient. | Show menu after loss of the final life, click Play and verify new active play. |
| Blarglike | Show a confirmed one-cell move and acquisition that raises the objective above the attempt's initial value | Read floor and nutrients where feasible, else document manually verified progress. A wall bump or battery pickup alone does not prove a gain in floor × nutrients. | Detect the small restart prompt at the left edge, press R and verify fresh playable state. |
| Cavebots | Show confirmed digging or construction and continuing survival of the same Core | Estimate time from confirmed battle entry to observed defeat or observation end. Report censored runs as a lower bound. Record best single battle; prompt start already earns survival. | After defeat, handle OK then PLAY and verify a second battle with its own clock. |

**Functional gate.** Use three matched ten-minute candidate runs and three start-only runs per game. Freeze config before these runs. For each public game require successful first entry and its specified active-control/objective evidence in at least two of three candidate trials. Report all four game results individually. Require one observed live recovery per game; arrange a separate controlled short-lived attempt if normal trials never reach a terminal state. Label the induced lead-in and give control back to the unmodified candidate before the restart prompt. Fixtures alone cannot establish live recovery.

**Incremental value.** Report matched candidate/start-only first-attempt and full-episode deltas on a comparable progress measure. For a claim of improved gameplay require a positive median paired delta on the stated measure for that game. Ties, censoring and indeterminate proxies are inconclusive. A verified Cavebots build plus tied survival demonstrates control, while leaving the survival benefit open. Three trials are a feasibility check, not a statistical claim about unseen games.

#### 6. Test execution and failure injection

| Suite | Cases | Expected result |
|---|---|---|
| Unit contracts | Valid and invalid viewport corners, malformed durations, unavailable tool, too many keys, unset pointer, empty history, finite JSON telemetry | Known cases pass or are rejected identically to the shipped contract. Fallback reason is visible. |
| Input semantics | Pre-existing hold + refusal, skip vs neutral wait, interrupted drag, final release, simultaneous move/fire, watchdog expiry | Physical held state agrees with the intended timeline at observed boundaries. Record late or canceled events. |
| Lifecycle | Fresh first frame, same elapsed time plus empty last action, mid-game reload/relaunch, normal restart, refused action, late callback | Correct state reset scope; no old target or stale worker result executes. |
| Perception and logic | RGB/BGR, native-crop remap, repeated JPEG, sparse history, tiny restart prompt, HUD plateau, occlusion, camera pan, quiet scene | Expected target/scene or explicit uncertainty. Progress is never credited solely from motion. |
| Integration | Starter then candidate, masked identities, paraphrased controls, full gameplay traces, diagnostic frame captures for selected cases | The candidate uses the normal entry point. Confirm each game-specific oracle and any refusal. |
| Timing | Fast path without frame dumps, fresh and warm starts, and separate 50/150/300 ms injected delays | Measured effect gap worsens across the relevant boundaries; expired actions are suppressed. Record raw counts along with p50/p95 and tail behavior. |
| Soak | Four games sequentially using one instance, ten game minutes each, repeat with fresh process; shuffle game order in a separate development driver if needed | No cross-game state leak, unbounded memory growth, unreported fallback or crash. Compare memory at equivalent reset boundaries. |
| Offline notebook | Fresh offline process, package dependencies and controller, generate working agent file, instantiate eager server, run official final cell | Startup below the competition limit, placeholder created in a saved ordinary run, submission status labeled separately from gameplay. |

**Static checks actually exercised in this review at 640×640.** The shipped validator accepted click (639,639), explicit release via wait, and two-frame right movement followed by an empty zero-duration release step. It rejected click (640,639), a step missing duration, a step supplying both duration units, and nine held keys. Static acceptance does not verify the resulting browser behavior. Runtime state can still affect legality.

##### Local commands for the eventual implementation

Use a clean extracted dataset root. These commands are for the future implementation. Only the shipped starter exists in the original archive. Use distinct output directories for comparators, trials and instrumentation modes.

On Windows, use VS Code as the editor and a Linux terminal or Linux notebook for the harness. Initial online setup on a compatible Linux machine with Python 3.11+ can use these commands. Playwright's system dependency installer requires suitable host permissions. On Kaggle, use preattached, compatible assets for any sample play.
 
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install playwright==1.60.0 pillow fastapi uvicorn
python -m playwright install --with-deps chromium
export GGA_HEADLESS=1
python -m gga.game --game off_line --agent submission/agent.py --minutes 1
python -m gga.runner --game off_line --agent milestone/agent.py --minutes 1 --frames --out runs/m1_debug
python -m gga.runner --games all --agent milestone/agent.py --minutes 10 --out runs/m1_soak_a
```

Add the chosen perception dependencies to the project lockfile. For an annotated recording, run `python -m gga.replay <per-game-run-directory>` with FFmpeg available; keep the original video and JSONL if rendering fails.

#### 7. Metrics, evidence and release gates

| Metric | Definition | Proposed initial pass or reporting rule |
|---|---|---|
| Entry | First confirmed active frame minus first actionable menu frame, in game seconds | Enter in at least 2/3 trials per game. Report delays separately so loading is visible. |
| Control and progress | Per-game oracle in section 5 as judged from trace and pixels | At least 2/3 candidate trials per game. Unreadable or ambiguous cases remain unknown until corroborated. |
| Recovery | First confirmed new active frame minus first confirmed terminal/restart opportunity; also report action count and failures | At least one verified live recovery per public game. Report successful/opportunities for every trial; a game with no observed terminal has no natural recovery estimate. |
| Action validity | Count rejected policy actions, serialization failures, uncaught/caught internal errors, and worker timeouts | Zero in clean candidate acceptance runs. Injected failures must be detected, reconciled and reported separately. |
| Responsive control | `latency_frames = effect_frame - frame` from the runner. Next-grid share = eligible replies with gap equal to `grid_frames` divided by eligible replies. | On the declared reference host, proposed fast-path targets: p95 in-policy work ≤80 ms and ≥90% of valid fast-path replies land on the next grid per game. Report all-turn numbers, sample counts, missing data and slow paths. Include skip share to prevent gaming this metric. |
| Timing integrity | Distinguish in-policy time, runner agent/IPC time, handout-to-receipt wall latency, and grid effect lag | Instrument with a monotonic timer; do not infer compute time from effect lag. Undefined final-turn receipts stay missing. Compare debug-off performance. |
| Memory and endurance | RSS at startup, after warmup, after each game reset, peak RSS, buffer and queue counts, and disk use | Bounded buffers and stable behavior through two four-game sessions; investigate sustained growth at equivalent boundaries. Require enough disk/memory headroom on the target host. |
| Offline deployment | Startup to readiness, first-step time, offline dependency availability and correct final cell | Less than 15 minutes to server readiness and no decision reaching 90 seconds. Record elapsed times, platform and artifact versions. |

The speed targets are engineering targets, not host guarantees. If start-only misses the next grid on a slow host, record an infrastructure limitation, profile it, and retest on a documented host. Do not quietly lower the bar or claim the candidate passed. Functional and timing outcomes can be reported independently.

**Per-decision record.** Reuse runner fields `frame`, `effect_frame`, `latency_frames`, `received_frame`, `reply_s`, `timings_s`, `wall_latency_s`, `tool`, `params`, `ok`, `error`, `replaced`, and `dropped`. In `Action.meta` add a compact policy version, game/attempt counters, scene/confidence, skill, intent source frame, expected effect/expiry, fallback reason, and in-policy duration. Attach observed consequence and proxy reading to a later trace row referencing the original decision. Never fill a future fact into the original decision.

**Experiment record.** Save policy version, harness version, environment, mode, seed/salt label, trial/game, actual observation duration, comparator, instrumentation settings, raw trial outcomes, progress proxy/unit, confidence, natural vs induced recovery, and reviewer evidence references. Use matched game budgets and report early-ended trials as such. Keep a separate error list for environment/setup failures.

**Triage order.** If the game never starts, inspect the file path, import, scene classification, transformed coordinates and held inputs. If it starts and never progresses, inspect the objective, applied input and next-frame consequence. If it progresses but loses to start-only, inspect wasted actions and the proxy. If it works locally and stalls on Kaggle, inspect cold startup, offline packaging, first-step latency, serializability and whether only the placeholder has run.

**Definition of done.** Deliver the runnable agent, explicit comparator policies, reproducible environment and commands, identity-masking adapter, automated contract/lifecycle tests, per-game matched results, annotated recovery/progress evidence, timing and soak reports, and offline notebook smoke evidence. Record pass/fail/unknown on each gate. Model selection or training becomes justified when the failures are traceable to scene interpretation, motor timing, action coverage, or planning depth.

##### Source map

The primary references are inside the supplied archive. Use `dataset_provenance.json` for the revision; `games.json` and public game assets for objectives and local behavior; `gga/protocol.py`, `gga/game.py`, `gga/lockstep.py` and `gga/inputs.py` for timing and actions; `gga/agent_worker.py`, `gga/runner.py` and `gga/replay.py` for local diagnostics; `gga/readers/__init__.py` and `gga/scoring.py` for score availability and normalization; and `kaggle_evaluation/gga/gga_inference_server.py` and `kaggle_evaluation/gga_gateway.py` for submission and host behavior.

</details>

## Appendix B — Original learning companion

First lesson from the design stage. It covers the agent loop, perception, action timing, architecture and training options, testing, deployment, failure exercises and how to teach each subsequent change. Its final suggested experiment was subsequently performed.

<details>
<summary>Read the full text</summary>

### Learning to build a real-time gaming agent

#### Lesson 1 · From the competition brief to a testable first milestone

Haris, imagine that we press Space in *Off Line*, leave the keyboard alone, and watch the score rise. What have we learned? The game started, the character spawned on the line, and the score rewards time there. We still need an experiment to tell us whether steering helps. This single example explains why our first milestone includes a control group, an action trace, and a replay before it includes a trained model.

**Where we stand.** We examined the uploaded public harness, traced its input and timing rules, checked the four game briefs, designed Milestone 1, and specified 36 ways its implementation or testing could fail. Seven example actions were checked with the supplied validator. The candidate agent, matched gameplay runs, recovery demonstrations, measured latency, offline notebook test and competition score are future work. Numerical examples labeled “worked example” below are for learning.

**How to use the guide.** Read sections 1–6 in order to follow one decision from pixels to evidence. Sections 7–10 explain the design choices, learning methods, testing and deployment. Section 11 lets you practice debugging. At the end is the format for every new implementation lesson and every revision.

#### 1. What makes this an agent?

In supervised learning, you may give a model house features and ask it to predict a price. Its prediction does not move the house or change the next row of your dataset. Here, predicting “press right” and actually pressing right can put the character in a new place, expose different pixels, or end the attempt. The agent partly creates the data it will see next. A mistake can lead into screens that never appeared in its training examples.

| Term | What it means here | Example |
|---|---|---|
| Environment | The world that changes and responds | The running browser game |
| State | Everything that would describe the world at a moment | Positions, health, unseen enemies, inventory and game rules |
| Observation | The evidence made available to the agent | JPEG pixels, recent frames, brief, timing and input feedback |
| Action | An input the agent asks the environment to apply | A click, key press or timed sequence |
| Policy | The rule or model that chooses an action from observations and memory | Move back toward a visible line when the character drifts away |
| Objective | What good play is meant to achieve | Dollars from kills in *Asteroid Capitalist* |
| Episode and attempt | An episode is one timed game session. Several lives or restarts may occur within it. | Dying and pressing Space again starts another attempt during the same ten-minute episode. |

**Partial observability** means the observation leaves some state unknown. One screenshot may locate a square but reveal little about its speed. Two pictures can show movement, although camera motion or a long gap can still mislead us. A policy using only the current image is simple and cheap. A small memory can estimate direction and remember a failed click. Keeping every full-resolution image would consume memory and increase processing costs across 32 games.

**Open-loop and closed-loop control.** In open-loop control we commit to a series of inputs without checking the result between them. This works for a known short gesture. A closed-loop controller observes the result and corrects its next move. That helps when speed changes or an obstacle appears. Our proposed choice combines short input programs with fresh observations. Very long programs save decisions but leave us exposed to changes. Sending only isolated taps limits simultaneous actions and can make continuous movement jerky.

**Offline operation** means the submitted agent has to run with its tools and weights already available. A local model server can still run on the same machine. Calling a hosted vision model on each move depends on a network connection unavailable during evaluation.

#### 2. What the harness does and where the boundary lies

Think of the harness as the software running the match. It launches the game, captures pictures, delivers observations, applies input and records what happened. The agent is the player. Keeping those roles separate lets different agents play under the same conditions.

| Source | Concept to learn | Why the distinction changes our design |
|---|---|---|
| `gga/protocol.py` | A contract defines the fields and valid replies shared by two components. A schema describes allowed parameters, types and bounds. | The actor can query legitimate tools and use the current viewport. |
| `gga/game.py`, `gga/lockstep.py` | Scheduling determines which game frame receives an input. | We must measure when an action lands. |
| `gga/inputs.py` | An abstract action becomes physical changes to keys, buttons and pointer. | A valid command may cancel part of an earlier command. |
| `gga/runner.py`, `gga/replay.py` | Instrumentation records events and lets us review them. | These are development aids. Reading runner records inside the policy would give it a different interface from competition play. |
| `games.json`, `gga/scoring.py`, `gga/readers/` | The registry and formula describe progress. The public package omits the actual score readers. | We can verify arithmetic locally and label visible progress. Official local score remains unavailable. |
| `submission/agent.py`, inference server, gateway | The template defines the participant entry point. The server loads the agent. The gateway sends observations and receives replies. | The constructor runs once. Loading a model on each turn would waste playing time. |

**Generalization** means carrying useful behavior into a game the agent has never seen. Four games reveal their identity. The other 28 supply pixels and a brief. An identity-blind adapter gives our candidate only the fields available on hidden games. A specialist keyed on a public title is easy to debug and might raise a public result. It gives us little evidence about a new title. A brief-dependent rule such as “hover the indicated spot and use its listed key” can transfer. Hiding names alone is weak evidence if code secretly recognizes an exact brief or a fixed screen size. Paraphrases and changed layouts test that weakness.

#### 3. Follow one observation through time

The harness runs at 20 frames per second. One frame therefore lasts 1/20 second, or **50 ms**. A decision point comes every four frames, or **200 ms**. A successful fast controller could receive roughly five decisions per game second. The game continues between them. A ten-minute game has about 3,000 such opportunities at most. The 90-second limit is the point at which one excessively slow decision can end the evaluated game.

**Worked example.** At episode frame 100 we see an approaching obstacle. Assume the reply counts as received at frame 103 and the next grid has not been processed. Its action takes effect at 104. The runner records an effect gap of 4 frames, or 200 ms. If it counts as received at 104, the first grid strictly after receipt is 108. The new gap is 8 frames, or 400 ms. A small timing difference at the boundary cost a whole decision interval. These gaps include scheduling. Neither value is a measurement of the time our Python function spent computing.

The protocol describes a next-grid window of up to about 150 ms and the starter gives roughly 130 ms as practical guidance including transport. Our proposed 80 ms p95 in-policy target leaves some room for other work. Only measurement on a named host will show whether that is enough.

**What each field buys us**

| Field | Plain meaning | Benefit, cost or trap |
|---|---|---|
| `image`, `frame`, `elapsed_s` | Latest image, its episode frame number, and game time | Use these together so targets have an age. A JPEG is compressed image bytes and must be decoded before pixel processing. |
| `frames` | Recent frames of the latest decision grid, normally four | Good for short-term motion. Its last image is already `image`; repeated decoding costs time. |
| `history` | Up to eight earlier pictures covering the gap since our last observation | Helps when a slow decision skipped several grid points. Timestamp spacing may vary. |
| `info` | Goal, controls, remaining time, dimensions, timing and input limits | Parse the brief once per game. Public identifiers are optional fields. |
| `held`, `program`, `program_left_s` | What is pressed now and what the running sequence is scheduled to do | Checking these helps avoid releasing fire or interrupting a drag unintentionally. |
| `last_action` | Outcome of our previous reply, including refusal, timing or dropped input when applicable | Acceptance, a physical consequence, and objective progress require separate evidence. |

**Which image confirms the action?** The image at 104 generally shows the frame drawn before the input applied there. The held state at 104 already reflects that input. An HTML hover style can react sooner. To confirm that a character moved, inspect a later game frame after enough time for its animation. If we judge too early, we may send another press, move twice and blame the path planner.

**Wall time and game time.** Wall time is measured by a real clock. Game time follows episode frames. A machine that renders slowly does not give our policy free thinking time. The harness also accounts for how far a full-speed game would have advanced since handout when it computes receipt. Use a monotonic timer for durations in the agent and frame numbers for action effects.

#### 4. How seeing becomes a physical input

Consider the instruction “click PLAY, aim at a rival, and hold the left button to fire.” A brief parser extracts the opening move, bindings and objective. A scene recognizer decides whether the screen is a menu or active game. A grounding step turns a phrase such as PLAY or rival into a location on the current screen. A controller turns that location into an input. Each stage has a different failure.

**Worked coordinate example.** Suppose a 640×640 screenshot contains a crop starting at native pixel (64,64). We take a 512×512 crop and resize it to 256×256 for detection. A target near working-image coordinate (100,75) maps back to approximately (64 + 2×100, 64 + 2×75) = **(264,214)** under a simple scale-and-offset convention. Clicking (100,75) is within the valid screen bounds, so the validator could accept it while the click misses the target. Exact pixel-center rounding belongs in the implementation tests. The alternative of processing the full frame avoids that transform but spends more compute. Cropping also risks removing a relevant object, so low-confidence detection should trigger a wider view.

| Technique | What it does and when we would use it | Advantage | Cost or alternative |
|---|---|---|---|
| Color and shape detection | Group similar pixels into candidate objects. Use their outlines, size and position to reject noise. | Fast on simple artwork | A hit flash or palette change can remove the target. Reacquire from geometry or recent motion. |
| Tracking and motion prediction | Match an object across frames, estimate displacement divided by elapsed time, and project it forward briefly. | Can aim where an object is likely to be when input lands | Identity swaps, acceleration and camera pans break the estimate. Use a shorter horizon when uncertain. |
| Camera-motion estimation | Compare movement shared by much of the scene with movement of an individual object. | Prevents camera panning from looking like progress | A sparse or animated background gives weak evidence. |
| OCR | Read text in the image, preferably from a small native-resolution crop. | Useful for menus, numbers and tiny restart prompts | Slow or incorrect on stylized fonts. Combine text with layout and check numbers against replay. |
| Learned detection or vision-language grounding | A trained detector proposes boxes, or a multimodal model associates a phrase with a target region. | Better candidate when simple features cannot separate unfamiliar objects | Requires weights, runtime and suitable training coverage. A four-game sprite detector could recognize only familiar art. |

An **intent** expresses what the agent wants, for example “one step right.” An **action compiler** turns it into a protocol-valid reply. This separates choosing a move from spelling it correctly and lets many skills share the same keyboard and coordinate handling. Direct model-generated action JSON is flexible. It gives the model additional ways to fail, including an unsupported parameter or an out-of-bounds location.

| Tools | What they physically do | A decision worth understanding |
|---|---|---|
| `click`, `move` | Click or hover at a native viewport coordinate | Hover may be required before a build key. A valid click on empty pixels has no benefit. |
| `drag`, `scroll` | Move between press and release points, or send wheel deltas at a position | Replacing an active drag early can release it at the wrong point. A wheel delta is a movement amount, not a target coordinate. |
| `press_key`, `hold_keys` | Tap one key or hold several for a duration | A discrete grid step needs a tap. Continuous steering may need a hold. |
| `key_down`, `key_up` | Change the held state of a key | Useful for sustained motion but requires careful release when the scene changes. |
| `sequence` | Schedule complete desired key/button states, optional pointer positions, and step durations | Supports movement and firing together. Omitting a button from the next step releases it. Up to 200 steps are supported, with at most eight held keys. |
| `skip` | Keep the current program running | Useful during an intentional hold. An unwanted hold will also continue. |
| `wait` | Replace the running program and wait | Use explicit `release_inputs=True` when the intended result is neutral input. |

**Read this already-validated example.** This is an illustration of the archive interface, not a new controller.

```python
Action("sequence", {"steps": [
    {"keys": ["ArrowRight"], "duration_frames": 2},
    {"duration_frames": 0}
]})
```

The first step requests right for two frames, nominally 100 ms. The second step describes an empty held state, so it asks for release. The zero duration is intentional because the final desired state is neutral. If the release step were omitted, the last held state could persist until a replacement or the watchdog, which releases inputs ten seconds after the program ends. A later refusal would leave the earlier program running. A sequence step needs exactly one duration unit; supplying both frames and milliseconds makes its meaning ambiguous and the validator rejects it.

#### 5. Four games teach four different definitions of success

| Game | What earns progress | Example of evidence and a tempting false conclusion |
|---|---|---|
| Off Line | Time spent overlapping the line | Verify a correction followed by renewed current-run progress. The player starts on the line. A green-only detector can also lose the line when leaving it changes its color. |
| Asteroid Capitalist | Dollars earned from kills | Look for a tracked target, aimed fire and a kill-associated reward. A ship surviving or firing for a long time can earn little. |
| Blarglike | Floor × nutrients | A confirmed cell move and acquisition can raise the product. Bumping a wall costs battery. Pressing while a step animates can be ignored. A battery pickup may help future success while the immediate product stays unchanged. |
| Cavebots | Best survival duration in one battle, with a win counting as 600 seconds | Verify battle entry, a visible dig/build and survival in that battle. Starting the clock already earns progress. Two 60-second battles do not make one 120-second survival. |

**Objective, tactic and proxy.** The objective describes what is scored. A tactic is one way to achieve it. A proxy is evidence available to us that approximates it. In Asteroid Capitalist, kills earn dollars, moving away from danger is a tactic, and a visible change in the dollar counter is a proxy for progress. A tool reporting success only tells us the command was accepted. When a number is unreadable, record “unknown.” Recording zero would silently invent a result.

**Normalization and leaderboards.** The games use different units. For a maximize game the harness subtracts the floor from the best raw reading and divides by the reference minus the floor, then clips to the interval 0–1. Using Blarglike's floor of 1 and reference of 902, a hypothetical raw 450 gives (450−1)/(902−1) ≈ 0.4983. The archive also supports a minimize metric using reference/value for a positive value. The public registries list maximize objectives for the four samples. Asteroid Capitalist, Cavebots and Off Line have references of 5760, 600 and 781 respectively.

The public leaderboard averages 16 games, including the four samples. The private leaderboard averages the other 16. Perfect scores on only the four samples give 4/16 = 0.25 public and 0 private if all other scores are zero. The competition brief allows selection of up to two final submissions, with the better private result determining rank. Local HUDs remain estimates; the public package supplies no official live reward stream to the actor.

#### 6. How we propose to organize the baseline

We use “agent” for the whole program. It can contain several ordinary functions. Calling each function a separate AI agent would add complexity without explaining how the system works.

| Component | Plain operation | Why choose it now; what the alternative changes |
|---|---|---|
| Observation adapter | Converts incoming objects into one consistent, permitted view, tracks dimensions and frame age. | One boundary makes leakage and transform errors easier to test. Passing the raw object everywhere is shorter initially but spreads assumptions across skills. |
| Brief parser | Extracts objective, controls, target, ordering and restart instruction. Marks uncertain items. | Rules are cheap and inspectable for explicit controls. A language model can handle paraphrases but adds latency and can invent a binding. |
| Scene state machine | Keeps a small set of states such as menu, active, transition, terminal and uncertain. Later evidence changes the state. | A calm active screen and a loading screen can look similar. Keeping prior context helps. Too many rigid states make unknown games difficult. |
| Skill router and controller | Selects bounded behaviors such as aim, correct, step or hover-and-select using the brief and screen. | Several games share these mechanics. One policy per public title is simpler for demos but ties success to recognition of known games. |
| Progress and recovery | Records what a move should change, its deadline and the evidence that would support or contradict it. Changes tactic after bounded failures. | Recovers from a missed click. Retrying immediately can double a move. Waiting forever sacrifices the rest of the game. |
| Evidence recorder | Logs source frame, applied frame, intended move, actual input and later result. | Allows replay-based debugging. Huge image dumps every turn can slow the experiment itself. |

**Memory lifetime.** Process memory includes loaded weights and configuration shared across games. Game memory includes parsed controls and per-game best progress. Attempt memory includes the current map, target tracks and restart scene. Action memory includes one move's origin frame, expected effect and expiry. A new episode can be detected when elapsed time falls, or in the documented edge case of equal elapsed time and an empty last-action report on the new first observation. A reload can restart the game while elapsed time continues. On ordinary death we preserve the episode clock and best progress but discard targets from the lost attempt. Resetting everything loses useful evidence; resetting nothing can click a location from the previous game.

**Online adaptation without weight updates.** Send one short supported input, wait for its causal window, and measure what changed. The controller can learn the distance moved per tap or how long an animation lasts. A contextual bandit is a way to keep estimates for a few tactics and choose between trying an uncertain option and repeating one that worked. It is only useful when the feedback is meaningful. A bandit rewarded for screen change can learn to shake the camera. Our initial choice is a bounded probe and simple recorded estimates. More elaborate exploration must beat that baseline.

**A change we have already made at the design level.** An earlier suggestion mentioned Windows for local play. Inspection showed that the full runner uses POSIX signals, process groups and inherited file descriptors. Native Windows remains useful for editing and pure-policy tests. Linux is the planned evidence platform for the supplied full runner. The benefit is testing the actual entry point. The cost is a second runtime environment. Installing native Windows Chromium alone does not add the missing operating-system behavior. A separate development driver could be ported, but its timing and cleanup would need comparison with the official harness.

#### 7. Why different algorithms solve different parts

Use the failure you observe to choose the algorithm. If the correct target is consistently selected but the click misses by a constant offset, a better language model is an expensive way to leave the coordinate bug intact.

| Approach | How it works | Benefit in this project | Drawback and when it becomes worth trying |
|---|---|---|---|
| Scripted feedback control | Measure error, apply a small correction, then measure again. | Fast line correction and repeatable tests on CPU | Needs a visible target. Use richer perception if the controller cannot recognize it. |
| Graph search | Represent cells as nodes and legal moves as edges. BFS explores by number of steps. A* uses path cost plus an estimate to the goal. Beam search retains only a limited set of promising candidates. | Useful once we can read a dungeon grid. Constraints can exclude impossible moves. | A wrong map produces a wrong route. BFS treats equal steps alike; battery use or hazards can require different costs. Beam search can discard the best route. |
| Model-predictive control | Estimate how the scene responds, predict several short action sequences, execute the beginning of the best, then replan. | Useful for intercepting a moving target or dodging a hazard. | Costs compute and depends on good short-term physics. Start with feedback control while dynamics are uncertain. |
| Generative vision-language model | Reads text and images, then generates a goal or structured action token by token. The Gemma-based Kaggle starter is an example. | Can interpret a novel objective or unfamiliar UI. | Image encoding and generation may miss decision grids; validate output and measure effect lag. |
| Decision model | Scores a supplied set of options. A Drex-style decision starter illustrates this pattern. | Bounded choices simplify validation. The options could be grounded targets or action programs. | If no candidate represents the needed move, perfect ranking still fails. A uniform grid can miss a tiny target. |
| Learned visual policy | A CNN learns local image features; a vision transformer learns relationships between image patches. Temporal memory can combine observations before an action head predicts buttons or coordinates. | After representative training, one forward pass can give quick motor decisions. | Requires demonstrations or reward-bearing training data, with broad enough control coverage. |
| Pretrained gaming policy | Reuse behaviors learned from gameplay, adapt actions to our protocol. NitroGen illustrates a gamepad-based model. SIMA illustrates instruction-conditioned play from vision and keyboard/mouse input. | Can supply movement or visual priors for a new task. | Analog sticks, buttons and absolute screen clicks represent different actions. A research architecture alone does not give us a working competition integration. |
| Learned world model | Learn to predict future representations or outcomes from actions. Evaluate candidate behavior using the predictions. Dreamer illustrates this research direction. | Could support planning without spending every trial in the live game. | Needs substantial varied interactions. Multi-step errors grow when a hidden game behaves differently. |
| Hierarchical hybrid | A slow component chooses the goal. A cheap controller uses fresh pixels to execute it. | Accommodates different time demands of menus and real-time steering. | Routing and stale plans introduce failures. Compare fast-only, planner-only and combined versions before crediting the combination. |

**Synchronous versus background planning.** A synchronous model call occupies the current decision while an already-issued input sequence can continue. Easy to reason about, but the policy cannot handle new visual evidence until the call finishes. A background worker can think while a foreground controller keeps replying. A result tagged “enemy at frame 80” must expire if the enemy has vanished at 120 or the episode has reset. Bound the queue so the worker handles recent observations. Two models competing for one GPU can slow the fast component; simultaneous execution alone proves no speed advantage.

#### 8. How an agent could learn, and what each route costs

| Method | The learning signal and mechanism | What we gain; what could go wrong |
|---|---|---|
| No training | Humans specify visible features, simple actions and feedback rules. | Quick to test and diagnose. Novel artwork or language exposes brittle assumptions. Chosen first for measurement. |
| Behavior cloning | Fit a policy to timestamped expert observations and demonstrated actions. | Familiar supervised learning. Expert runs may contain few mistakes, leaving the policy helpless after its own errors. |
| DAgger-style correction | Let the current policy reach states, have an expert label useful actions there, and add them to training. | Teaches recovery in states the learner actually visits. Requires repeated expert attention and aligned labels. |
| Distillation | Train a small student to imitate a stronger model or planner. | Cheap actions at runtime. The student can inherit teacher errors; replay comparison checks what it retained. |
| Self-supervision and inverse dynamics | Predict missing information from observations. Inverse dynamics asks which action likely moved the world from one frame to another. VPT illustrates using a labeled subset to infer actions in larger video data. | Uses recordings lacking complete labels. Distinct actions can produce identical pixels, especially during animation. |
| Reinforcement learning | Choose actions, receive a reward, and improve the policy toward larger future returns. | Can discover useful motor tactics without an expert choosing every move. Needs many interactions and meaningful rewards; the submitted actor has no direct official reward feed. |
| Offline RL and return conditioning | Learn from past trajectories with outcomes. A return-conditioned policy also receives a desired return as input during action prediction. | Uses existing play data. Poor coverage means little evidence about actions absent from those trajectories. |
| Procedural curriculum and domain randomization | Generate varied levels, visuals, delays and controls, often introducing difficulty progressively. | Tests whether a skill survives changed circumstances. Learning tricks specific to the generator remains possible. |
| Meta-learning | Train across many tasks so a small amount of experience guides behavior in a new one. | Matches the long-term goal of quick adaptation. Requires a broad task distribution and a meaningful held-out evaluation. |

**Why screenshot accuracy is weak evidence.** Adjacent video frames are near duplicates. A random train/test split can place almost identical pictures in both groups. Splitting by episode tests more than splitting by frame. Holding out an entire game asks a harder question. The four public games have already informed our design, even if we later mask their names. Genuine unseen-game transfer remains uncertain.

#### 9. How a tester separates evidence from coincidence

**Three comparators.** An idle agent leaves neutral inputs throughout. Start-only enters the first attempt and stays neutral. The shipped starter tries Space, Enter and a center click, then holds right. The first measures inactivity, the second isolates what starting grants for free, and the third checks compatibility against a known entry point. The advertised built-ins such as idle live in a directory omitted from the ZIP, so the planned comparators need explicit file paths.

**Worked experiment.** Suppose one matched Off Line first attempt produces a visible current-run value of 20 for start-only and 15 for our controller, followed by a longer candidate episode because the controller can restart. The first-attempt comparison is evidence against that steering configuration on this trial. The longer episode can still demonstrate valuable recovery. Calling the entire agent “better at steering” would hide the useful diagnosis. With three paired differences of −5, +2 and +4, the median difference is +2. This is encouraging feasibility evidence, with only three repeats and limited layout diversity.

| Test concept | What we would do | What we learn and what remains open |
|---|---|---|
| Unit and boundary tests | Test small pieces, such as inverse coordinate mapping and the last legal pixel. | Finds precise errors cheaply. A valid command still might miss the intended button. |
| Contract and integration tests | Check tool parameters against the real validator, then play them through the running browser. | Separates “well-formed” from “acted as intended.” |
| Test oracle | Write down the observable event that counts as a pass before running the test. | Prevents moving the goalposts. Cavebots needs a visible dig/build to demonstrate active control. Survival benefit gets a separate comparison. |
| Replay and trace | Store action, source frame, effect frame and later consequence; review selected video. JSONL means one JSON record per line. | Reconstructs a failure. A video by itself may conceal the exact input or its timing. |
| Failure injection and stress | Introduce delay, a refused command, sparse history, an interrupted drag, or a reload. | Tests recovery on demand. Keep induced failures labeled separately from failures during clean play. |
| Ablation | Change one ingredient, for example disable memory while keeping the controller and workload fixed. | Helps attribute improvements. If several settings change together, the cause is unclear. |
| Soak test | Run several whole games in one process and repeat. Inspect memory and state at comparable boundaries. | Exposes resource growth and old plans surviving across games. A single short launch cannot reveal those failures. |
| Censored observation | A Cavebots battle is still running when we stop observing it. | We know it survived at least the observed duration. Its final lifetime is unknown. |
| Regression test | After repairing a failing example, retain it and rerun it on later changes. | Protects an earlier fix. Passing known cases does not cover every future condition. |

**Latency and percentiles.** Sort per-decision processing times. A p95 of 80 ms means about 95% finished within 80 ms under those test conditions. A mean alone can hide occasional slow decisions exactly when a hazard appears. Next-grid share measures how often eligible replies actually landed on the next decision grid. Always report the denominator, missing receipts and skip share. A fast policy that always skips can look excellent on latency while achieving little.

**Evidence levels.** A static validator rejected (640,639) on a 640×640 viewport and accepted (639,639). It accepted explicit release and a two-frame move with terminal release. It rejected a missing duration, two duration units and nine held keys. Those seven probes establish contract behavior. A live action, later visible gameplay progress, a paired benefit over a comparator, and private-game generalization are successively stronger and different claims.

**Proposed gates.** For each public game, three matched ten-minute candidate/start-only trials; successful entry and the specified active-control evidence in at least two candidate trials; one documented live recovery per game; zero controller-generated exceptions, invalid replies and timeouts in clean acceptance runs. For fast-path timing on a declared host, target p95 in-policy work ≤80 ms and ≥90% eligible fast-path replies on the next grid. Four games share one agent in a soak, repeated in a fresh process. These thresholds make the first milestone concrete. None is a measured achievement or official leaderboard cutoff.

#### 10. Engineering tools and deployment choices

| Tool or concept | How it fits | Tradeoff |
|---|---|---|
| Python, Pillow, NumPy and OpenCV | Python matches the entry point. Pillow decodes images; NumPy represents pixel arrays; OpenCV supplies operations such as contours and tracking. | A few CPU operations are easy to time. Repeated conversions and copying whole images can still miss a grid. |
| Playwright, Chromium and headless mode | Playwright controls a real browser for local testing. Chromium renders the game. Headless mode runs it without a visible desktop window. | Tests normal browser behavior. It costs more than testing a Python function in isolation. |
| FastAPI, Uvicorn and FFmpeg | The richer local runner uses a gateway service. FastAPI defines its endpoints and Uvicorn serves them. FFmpeg produces an annotated replay from recorded material. | Separate processes improve realism and debugging but add setup and communication overhead. |
| PyTorch, Transformers and model serving | PyTorch runs tensor operations. Transformers can load a supported model. A compatible local server such as vLLM or llama.cpp is another serving option. | Direct loading is simpler initially. A server may improve scheduling but consumes startup time and needs compatible vision/model support. |
| Export and quantization | Export to a compatible runtime such as ONNX Runtime, or represent weights at lower numerical precision. | Can reduce memory or speed inference. Conversion can change outputs and cannot fix an oversized image-processing pipeline. |
| Offline packaging | Bundle compatible weights, tokenizer, image processor, dependencies and any needed wheels. A wheel is a prebuilt Python package tied in some cases to a Python version and OS. | Avoids runtime downloads. Wrong Linux/Windows or Python-version assumptions can fail even when the code is correct. |
| Notebook submission | Write the tested agent to the expected working path and start the inference server in the last cell. One instance serves all games. | An ordinary saved run produces the required placeholder parquet. The actual scored evaluation happens in a separate rerun. |

Use the 15-minute startup and 90-second per-decision limits for operational checks. Use observed frame lag for gameplay quality. Keep debug screenshots on selected diagnostic runs because the runner can save them before invoking the agent. Use matching instrumentation on compared policies. The first question after poor performance is which phase consumed the time.

#### 11. Revisit the 36 failure cases as lessons

Read each range alongside the numbered register in the milestone specification. For each failure, predict what the player would see, what the trace would show, and which experiment could tell competing explanations apart.

| Register cases | What to look for | Example discriminating test |
|---|---|---|
| F01–F05 · Environment, artifact, baseline, fallback and deadline | An agent can fail to launch, run the wrong build, silently skip or block before its policy is tested. | Cold launch the exact artifact offline, inspect version and fallback count, then inject one slow dependency. |
| F06–F08 · Lifetime and identity | Good behavior can result from retained hints or wrong identity signals. | Run two games with one agent, spoof identifiers and confirm that old targets expire. |
| F09–F12 · Objective, bindings, probes and scenes | A legal action can be semantically wrong. Repeated clicks can keep reopening the same menu. | Change “collect” to “avoid,” or label a quiet active screen and a real restart prompt. Observe which decision changes. |
| F13–F18 · Pixels, coordinates, camera, timestamps and causal order | A legally valid move can point to the wrong place or chase an old target. | Change the crop scale, pan the camera or delay receipt while keeping the original intended target recorded. |
| F19–F22 · Refusals, holds, simultaneous inputs and animation | The program the actor imagines can diverge from the inputs physically held. | Refuse a command while a key is held. Compare intended, acknowledged and later observed states. |
| F23–F27 · Proxy, false progress, recovery, leakage and scores | The report can reward motion, read the wrong number, or merge different attempts. | Review a score plateau during animation and a high-score label after death. Inspect which field reaches the actor. |
| F28–F31 · Instrumentation, resources, fairness and split | The test setup can make a weak change look useful or a useful change look slow. | Run debug off/on with the same controller and compare matched trials using the same instrumentation. |
| F32–F36 · Diversity, deployment, evidence gaps, small samples and unknown mechanics | Repeated success in a familiar setting can encourage a claim the evidence cannot support. | Label repeated courses, distinguish placeholder from gameplay, keep missing outcomes, and try an unseen control paraphrase. |

##### Five short exercises with worked answers

1. **The policy decides in 40 ms. Its input lands eight frames after the observation. Which number measures its in-game delay?** Eight frames × 50 ms = 400 ms. The 40 ms measures policy work. Inspect frame handout, receipt and scheduling before changing the model.
2. **A click at (100,75) passes validation but the intended button is at (264,214). What should we test first?** The inverse crop/resize transform. Both locations are legal. Training a new detector has little value if it already found the right point in working coordinates.
3. **A two-frame right action ends with no release step, then the next reply is refused. Can we assume the player stopped?** No. The prior program can remain active and its last held state can persist. Inspect held keys and explicitly neutralize if that is the desired behavior.
4. **The Cavebots candidate builds once and survives exactly as long as start-only. What passed?** Targeting and construction have direct visual evidence. An improvement in survival is unestablished. Record the two results separately.
5. **A controller gets a perfect result on each of the four samples. What private score can we infer?** No specific private score. Those four samples contribute only to the public split. A private result requires performance on the other 16 games.

#### 12. How subsequent build lessons will work

For every addition, modification, or newly discussed technique in this project, explain it at the point where it matters. Use a real file, input, output, or trace when available. Label a hypothetical example explicitly.

1. **Problem and prior behavior.** Describe what we want the player to do, or what the existing code actually did.
2. **Concept and mechanism.** Define the idea in plain English, then trace the data and decisions through a small example.
3. **Implementation.** Identify the exact changed lines or component, its inputs, outputs and assumptions. Explain any new syntax or library call that affects behavior.
4. **Decision and alternatives.** Compare realistic options, benefits and costs. Say what each alternative would likely do in this game and what evidence could change our choice.
5. **Verification.** Show the test, expected result, actual result and any difference. Separate measured values from predictions. For a revision, compare the old and new behavior on the same example and rerun the earlier case.
6. **Understanding check.** End the lesson with a short prediction, trace-reading exercise, or explanation the learner can give in their own words, followed by a way to check it.

The first future build lesson is the idle/start-only/starter experiment on Off Line. Its learning question is precise: how much progress does the game grant immediately after starting, and what observed action would let us attribute any additional progress to steering?

**Reading references.** Project facts come from the supplied protocol 1.3 public archive, its starter and game registry, the competition brief, and the Milestone 1 specification. Named research systems illustrate methods discussed earlier. Their inclusion does not establish performance in our project.

</details>

## Appendix C — The 21 journal lessons

These are the journal’s chronological lesson texts. Open the linked Word journal for the original figures. Later entries revise earlier findings; the numbered sequence preserves that reasoning for future assignments.

<details>
<summary>1. How an agent decides</summary>

In a house-price assignment, predicting a price leaves the next dataset row unchanged. In a game, an action changes the next observation. Taking one wrong turn can bring the agent to a screen it has never seen. This is why an agent needs a way to respond to consequences.

#### Worked example — a flower, a staircase and limited battery

Imagine a Blarglike player with a flower nearby and stairs farther away. Its score depends on floor × nutrients. Collecting the flower could help. Taking a long detour could use the battery needed to reach the stairs.

Perception and grounding.  Perception identifies a flower-shaped object and a staircase-shaped object in pixels. Grounding connects the word “stairs” in the brief to one particular tile and connects “move right” to a keyboard action.

Belief and memory.  A belief is the current estimate of what is true. A corridor may appear open now, but an earlier failed step is evidence of a wall. Remembering that attempt changes the decision. Partial observability means the true game state is only partly visible.

World model and planning.  A world model predicts the effects of a move. A planner compares possible futures. If the flower lies on the route to the stairs, collecting it costs fewer extra moves. A longer detour deserves a different choice.

Policy and autonomy.  The policy selects the next action using the available evidence. A programmed rule or a trained model can implement a policy. The agent has bounded autonomy because it chooses its route within the objective and available tools.

#### Recognize the failure

Suppose the agent identifies every object correctly and then favors the nearest object, including hazards. First inspect how the policy ranks targets. Spending time training a new detector would leave the ranking rule in place.

Transfer.  In an appointment assistant, grounding links “my earlier appointment” to the correct booking. Planning decides which steps are needed to change it. A system can succeed at one and fail at the other.

</details>

<details>
<summary>2. Turning intent into verifiable action</summary>

Blarglike accepts a key press, yet the player appears to stay in place. Three explanations fit the evidence. The tile may be blocked, a movement animation may still be running, or we may have inspected a picture drawn before the input took effect.

#### What the controller should remember

Worked example. The player is on tile (4, 3). Before sending a right press, record the expected tile (5, 3), the source frame, and the earliest useful later frame. If movement is confirmed, continue the route. If the player remains still, wait for the animation window and reacquire the player. Repeated contrary evidence lowers confidence that the route is open.

Closed-loop control.  Compare the expected outcome with observed evidence, then use the difference to choose the next action. An open-loop sequence is cheaper for a short predictable gesture. It can continue following an obsolete route after a failed move.

Tool use.  An intent such as “move one tile” becomes a legal keyboard or pointer command. A compiler handles viewport bounds, key names, durations and releases. An accepted command proves only that the input request was valid.

Recovery and reflection.  Useful reflection changes a belief or action. If a blocked corridor becomes unlikely to be traversable, try a different route. Repeating the same explanation while pressing the same key creates a loop.

#### What the seven checks established

At 640 × 640, the validator accepted pixel (639, 639), a wait with explicit input release, and a two-frame right movement followed by an empty release step. It rejected pixel (640, 639), a sequence step without a duration, a step with both duration units, and nine held keys.

The empty final step matters because the last held state can persist up to ten seconds after a sequence ends. An intentional skip lets the program continue. A refusal also leaves the previous program running. Test what keys remain physically held after each case.

Transfer.  If a booking request times out, first check for a confirmed appointment before retrying. A repeat game move may waste battery. A repeat booking may create a duplicate.

</details>

<details>
<summary>3. Perception and decisions under a clock</summary>

The game produces 20 frames per second. One frame spans 50 ms, and one decision grid spans four frames or 200 ms. The environment continues running while the policy works. The 90-second decision timeout protects the evaluation from a stalled agent. Good real-time play demands much faster replies.

#### Worked timing example

An agent observes frame 100. If its reply counts as received at 103, the next eligible grid is 104, assuming that grid is still ahead. The action lands four frames after the observation, a 200 ms gap. Receipt at 104 instead makes 108 the next eligible grid, an eight-frame or 400 ms gap. Neither number tells us exactly how long the model spent computing.

At the application boundary, pixels usually show the world before the new input. Held keys already reflect the new action. Confirm movement on a later rendered frame. Recent frames and up to eight earlier history samples help estimate motion. Use their timestamps because spacing can vary.

#### Worked coordinate example

Crop a 512 × 512 region beginning at native pixel (64, 64), then shrink it to 256 × 256. A detector finds the target at (100, 75) in that smaller image. With a simple scale-and-offset convention, the native target is (264, 214). Both coordinates are legal. Only one points to the intended target. Round-trip tests expose this error.

Choosing perception.  Color and shape offer inexpensive first estimates. In Off Line the line can change color after the player leaves it, so geometry and recent motion help recover it. OCR can read a small restart prompt. A vision-language model can interpret unfamiliar menus, at a higher inference cost.

Transfer.  An Urdu RAG assistant faces an analogous grounding problem when text from a chunk must map back to a page and passage. Finding relevant words and citing the wrong page is a mapping failure.

Practice.  If policy work takes 40 ms and effect lag is eight frames, in-game delay is 400 ms. Profile decode, handout, transport and scheduling before replacing the policy.

</details>

<details>
<summary>4. Choosing an architecture</summary>

The four games reward different behavior. Off Line rewards time on a line. Asteroid Capitalist rewards dollars from kills. Blarglike rewards floor × nutrients. Cavebots rewards survival within the best single battle. One universal instruction such as “stay alive” would lead to different results across them.

Reactive controller.  Observe a deviation and correct it. Simple CPU rules are fast and easy to inspect for lane following. They depend on recognizing the player and target. A dungeon route can also require planning beyond the next move.

Search and prediction.  A* ranks paths using cost so far and an estimate of distance to the goal. It is useful on a reliable grid. Model-predictive control predicts several short action sequences, takes the first part of a promising one, and repeats. It can dodge a moving obstacle but depends on accurate short-term motion estimates.

Decision model or generative model.  A decision model ranks candidate moves. It produces bounded choices but cannot pick a missing option. A generative vision-language model can propose new goals from the brief and pixels. Image encoding and text generation can delay an otherwise correct move.

Hierarchical hybrid.  A slower planner chooses a goal such as “return to the line.” A fast controller chooses individual inputs from fresh pixels. Measure fast-only, planner-only and combined versions separately. Add a planner when failures point to interpretation or goal selection.

Memory and stale plans.  Keep shared configuration across the process, controls for one game, maps for one attempt, and expected effects for one action. A reload can restart play while the episode clock continues. Discard the old target. A background planner needs a frame and attempt ID so an old recommendation can expire.

#### When extra architecture earns its cost

A RAG assistant might retrieve a second passage when the first fails to support an answer. Test that loop against one retrieval. A fixed renaming rule, by contrast, can run as ordinary deterministic code. Choose an agent when observing the result can change the next decision.

</details>

<details>
<summary>5. How the agent could learn</summary>

Learning can mean updating a belief during one game or updating model weights across many training examples. Both can change behavior. They require different data, time and evidence.

Online adaptation.  Try a brief-supported tap, observe displacement, and update an estimate of movement per tap. Weights stay fixed. This is inexpensive within a ten-minute game. A camera pan or ignored input can corrupt the estimate, so seek confirmation.

Imitation learning.  Fit a policy to expert observations and actions. It resembles supervised learning and can produce a quick motor controller. Experts rarely visit the states their students reach after mistakes. DAgger-style correction asks an expert for useful actions in those learner-generated states.

Reinforcement learning.  Choose actions that improve expected future rewards. Credit assignment asks which earlier choices contributed to a delayed reward. A battery collected several moves before a staircase may make the eventual gain possible. The actor has no official hidden-game reward stream, so any visible proxy must be tested.

Exploration and exploitation.  Exploration tries a plausible action to learn its effect. Exploitation uses the best currently known tactic. Small probes are worthwhile early. Repeated random keys waste time and make consequences harder to interpret.

Self-supervision and distillation.  Self-supervision can predict movement from consecutive frames without hand-labeling every object. Distillation teaches a small student to imitate a stronger teacher. Motion prediction alone cannot identify the objective, and a student can reproduce a teacher’s mistakes.

Generalization.  Randomly splitting neighboring video frames allows near-identical images into training and testing. Hold out episodes, layouts and eventually games. Masking public names helps test routing, but the four games have already influenced the design.

#### Design decision so far

Start with measurable feedback rules and adaptation through memory. Add training when traces reveal a repeated decision the baseline cannot handle. A bad coordinate transform is a reason to fix geometry. Repeated confusion between visually distinct game states may justify labeled examples.

</details>

<details>
<summary>6. Testing whether the agent helped</summary>

Baseline and attribution.  An idle agent stays neutral. A start-only agent enters play and stays neutral. The packaged starter tries Space, Enter and a center click, then holds right. Comparing the candidate with all three helps separate opening the game, passive progress and active control.

Objective and proxy.  An objective is what good play earns. A proxy is an observable estimate. The public harness omits official score readers. If a HUD reading is unclear, record it as unknown. A missing value and a genuine zero mean different things.

Experimental control.  Freeze the policy and trial setup. Compare matched first attempts separately from entire episodes. If restarting extends the episode, credit recovery separately from steering. Record which runs used frame dumps because debug work can change timing.

Ablation and testing levels.  An ablation removes one component, such as memory, under matched conditions. A unit test checks one function, an integration test exercises the real browser, and a soak test runs multiple games through one agent to expose stale state and memory growth.

#### What would count in the four games?

In Off Line, verify a correction and resumed progress. In Asteroid Capitalist, connect aim and held fire with a visible kill-related reward. In Blarglike, confirm movement and an acquisition that raises the objective. In Cavebots, verify digging or building and continued survival within one battle. A successful build and tied survival show control while leaving its survival benefit open.

#### Evidence ledger

Proposed gates include active control in at least two of three candidate trials per game, one verified live recovery per game, and zero unplanned invalid replies in clean runs. Proposed fast-path targets are p95 policy work at or below 80 ms and at least 90% of eligible replies on the next grid. Report skipped actions and sample counts.

The full local runner uses POSIX facilities, so Linux is our planned reference environment. Windows remains suitable for editing and pure-policy tests. A successful ordinary Kaggle notebook writes a placeholder. Gameplay and scored evaluation need their own evidence.

</details>

<details>
<summary>7. Reusing the ideas in future assignments</summary>

Start with three questions. What can I actually observe? Which next decision could change because of that observation? What would a mistaken retry cost? The answers often reveal which part needs memory, reasoning, a tool, or a plain function.

Appointment agent.  Ground “my earlier appointment” to a booking. After requesting a slot, check the returned ID, person and time. When a reply is ambiguous, look up existing bookings before retrying. A deterministic confirmation check is cheap and easy to audit.

Urdu RAG assistant.  Retrieval selects potentially relevant evidence. Verification asks whether that passage supports the answer and citation. An extra retrieval loop is valuable when it resolves missing support. Measure it against a single retrieval using the same questions and sources.

Data-cleaning agent.  A date parser can finish successfully and misinterpret 03/04. Check source conventions, preserve ambiguous values for review and reconcile row counts. Define success in terms of data meaning as well as tool completion.

Software-testing agent.  Submitting an invalid email should produce a validation message and leave the database unchanged. Here a rejected form is the correct outcome. The test oracle is the observable condition that determines whether the behavior passed.

#### Understanding check

A model identifies a blue item and an orange hazard correctly. The policy still chooses orange because it favors the nearest object. Which component should change? Inspect target ranking and objective interpretation first. The available evidence already supports successful object identification.

#### Journal updates

For each new concept or modification, add a dated lesson with the problem, mechanism, chosen implementation, benefits, drawbacks, realistic alternative and likely consequence. Link to changed code or evidence when available. For a revision, compare old and new behavior on the same case. End with one transfer example and one question the learner can answer.

Next entry — the first Off Line baseline experiment. Record what each of the three policies actually did, what the replay establishes, and which conclusions remain open.

</details>

<details>
<summary>8. First playable agent • 11 December 2026</summary>

Question for this build: after someone starts the game, does the agent’s choice of movements improve the outcome? We ran the supplied browser games, recorded the agent’s replies and inspected the final screens.

#### One controlled experiment

Off Line rewards time spent on the line. We gave each policy 21 game seconds with the same default seed. Idle stayed on the start screen at 0. One Space press followed by idle earned 46. The supplied starter ended at 3. Our controller reached 108 and was still playing. Each run yielded 104 decisions. This is one comparison per policy. Repeat across seeds and full episodes before treating the difference as a typical gain.

*Original figure in the Word journal, at this point in the lesson.*

Final browser frames, left to right: idle, start only, supplied starter and our controller. The number in the fourth frame is the live game counter. Kaggle’s normalized score remains unknown.

#### Why opening the menu needs its own baseline

An idle comparison alone credits the steering policy for pressing Space. A start-only control holds that intervention constant. In your RAG project you could use the same design: keep retrieval and the generator fixed, switch only the verification stage, and compare the same questions. An ablation removes one component to measure what it contributes.

</details>

<details>
<summary>9. How pixels become decisions</summary>

#### Perception and grounding

A JPEG contains colors and locations. It does not name the player. The code reduces each image dimension to one quarter, groups adjacent pixels with similar color properties, then measures the groups. A tall green or purple column suggests the line. A small object near the lower screen suggests the player. Grounding connects those guesses to an actual key or viewport coordinate. Downsampling cuts the pixel count to roughly one sixteenth. A thin object can disappear. A learned detector could recognize more appearances, at the price of training examples and inference time.

#### A short memory under delayed feedback

The observation is taken before the newly scheduled input has visibly moved the player. If two consecutive pictures show the same position, a simple controller may steer twice and overshoot. The line skill remembers the last planned displacement and projects where the player should be when the next command starts. This is a small state estimate. An inaccurate speed or a misidentified object can make the estimate wrong. The next image lets the agent revise it.

#### Model predictive control

Imagine a hazard falling toward the center line. Staying put earns time on the line now. Moving two frames left costs some time but can avoid contact. Agent.line evaluates remaining still and short left or right holds over six blocks of four frames, about 1.2 seconds. It scores predicted positions for line contact and hazard exposure. Dynamic programming reuses the best continuation from each position. The agent sends only the first short move and plans again from fresh pixels. A reactive rule is simpler but sees less of the approaching hazard. A long fixed sequence acts smoothly but cannot revise a bad forecast in time.

#### Transfer and a check for understanding

A camera-guided sorting arm can project where an item on a moving belt will be when the gripper arrives. The reusable idea is estimating the world at action time. If latency doubles and the agent consistently moves too far, inspect when a command actually took effect before changing its speed estimate. The trace provides frame, effect_frame and received_frame for that comparison.

</details>

<details>
<summary>10. Skills, evidence and failure diagnosis</summary>

#### Routing and action selection

The brief selects a skill using words such as “aim” and “grid”. This is a hierarchical policy: a higher-level rule chooses a lower-level controller. Aiming looks for plausible targets and combines pointer and keyboard inputs. Grid navigation uses breadth-first search to expand nearby reachable cells, then ranks possible moves by resource distance and past visits. Construction probes visible mineral patches and tries a build action. The fallback tries controls from the brief. Keyword routing is fast and inspectable. An ambiguous brief can select the wrong skill. A local language model could interpret richer goals, but it would still need reliable pixels and a fast controller.

#### What happened in the other games

The packaged source played Asteroid Capitalist, Blarglike and Cavebots consecutively on one agent instance for 33 seconds each. Their final screens read $420; floor 1, nutrients 1 and score 1; and 11 stone and 0 iron respectively. Resource counts can change due to starting inventory, passive income or spending. These readings alone do not establish the contribution of aiming or digging. Blarglike gave no evidence of reaching floor 2. The fourth game in the shared run was interrupted. Off Line finished separately.

#### What an accepted action proves

The four completed short episodes for the packaged source contain 588 replies in total, with zero refusals. An accepted click means the engine accepted the input. A successful dig needs a world change at the intended tile, and a successful build needs a visible new structure or another reliable confirmation. Inspect paired before/after frames alongside the trace. If the target never moves, test coordinate conversion. If it moves but the game ignores the click, test the game’s eligibility rules.

#### What the tests cover and what comes next

Five automated checks cover hidden identity fields, resetting between games, refused actions, blank frames without OCR and parity between the notebook and standalone source. The highest-priority gameplay change is confirming one grid move from successive frames before planning the next. Compare a started-idle control with the active policy under equal seeds and durations. Then test restart behavior, run three paired full-length trials per game, verify hosted notebook startup and review outcomes on unseen games when evaluation permits.

#### Practice question

A navigation agent issues 100 valid moves and its score stays at 1. Which evidence distinguishes a blocked doorway from a mistaken player detector? Inspect two frames around an accepted move and mark the actual player by eye. If the player moves while the estimated position stays still, repair perception. If both stay still, test a known open neighbor and verify the chosen key.

</details>

<details>
<summary>11. When the map hides the exit</summary>

Overnight build, 11–12 December 2026 (Islamabad). The old agent ended a 33-second run on floor 1 with a score of 1. Inspecting its final frame revealed a yellow avatar standing exactly one square above the blue staircase.

*Original figure in the Word journal, at this point in the lesson.*

Crop of the actual prior run. The yellow outline marks the player. The pale blue stepped square underneath is a reachable destination.

#### Why a valid move can still be a bad move

The original search rejected bright blue tiles as walls. A staircase shares that color, so the planner removed its own goal from the map. The revised policy checks a small square of pixels for stair highlights and resource colors before classifying it as a wall. It searches through neighboring tiles and sends the first key on the best route. This is a perception error propagating into planning. Searching a faulty map more deeply can reinforce the same error.

#### Closed-loop control

Each grid action stores the last observed player position and intended direction. On the next eligible decision the controller measures displacement along that direction. A one-tile movement updates its estimate of tile spacing. When the sprite stays in place, it remembers the suspect direction at that location and tries another route. A slow animation can look like a blocked move. Comparing the effect frame with the observation time would reduce that ambiguity. Repeated open-loop keys would be cheaper, but every wall bump consumes battery.

</details>

<details>
<summary>12. What the comparison can establish</summary>

#### Progress on the first dungeon

At 33 game seconds the revised controller was on floor 2 with score 2, one nutrient and 16 battery. The original controller finished at floor 1, score 1 and one nutrient. The revised run logged 83 decisions and 82 cadence replies, with zero refusals. The harness marked 71 of those replies behind cadence. Timing includes effects of the local rendering environment. A successful trajectory alone does not demonstrate fast decisions under all loads.

#### A seed is an instruction to the harness

We also asked the runner for a different salt, which changes the game seed the harness supplies. We checked the first eight observation hashes on the old policy and compared the last viewport below the HUD. All eight hashes matched, and every pixel in the compared final region matched. The screen displayed the same daily run date. A repeated success on this layout tests repeatability. A generalization test requires visibly different layouts or another held-out game.

#### Checking the objective against a proxy

In Asteroid Capitalist the active run displayed $420 after 33 seconds and the start-only run displayed $0 with the same default seed. In Cavebots the active run displayed 11 stone, 0 iron and 4 energy. Start-only displayed 0 stone, 0 iron and 23 energy. Both were still running at 33 seconds. Stone confirms that the actions changed inventory. The competition objective rewards Core survival, so the longer survival comparison determines whether those actions help.

#### Apply this to another agent

Suppose a scheduling assistant sends more invitations after a change. Invitations sent correspond to stone mined. Meetings actually booked correspond to Core survival. Decide which observable event counts as success before choosing a proxy. For a UI agent, record an expected screen change, allow for response latency, and verify it before repeating the click.

</details>

<details>
<summary>13. Testing visual robustness</summary>

#### Change a nuisance variable and preserve the correct answer

The recorded screenshot gives a simple test oracle: the staircase is below the player, so the correct key remains Down when the image gets darker or smaller. We tried eight variants, including the original re-encoded screenshot. The first stair detector passed four. It chose the wrong target at lower brightness, lower contrast and two smaller sizes. These are transformed copies of a single scene, not eight independently sampled levels.

#### Normalize the input

An experimental detector resizes grid views to a common width and estimates scene brightness from the upper range of blue values. It scales the highlight and wall thresholds to that estimate. All eight fixture decisions then selected the stairs below. This is a form of invariance: the desired decision should survive a change in lighting or resolution. Fixed thresholds are simpler, and normalization adds work. If most of the scene changes color, the brightness estimate can drift. A learned visual encoder is another option but would require representative training examples and time for inference.

#### An optimization we measured

A summed-area table stores cumulative pixel counts. Four table lookups recover the number of bright pixels in any rectangle. We compared this approach with directly checking each tile patch in a replay. Across 83 saved frames both implementations chose identical actions. Over 41 navigation decisions, the median dropped from 17.04 to 14.25 milliseconds, while the 95th percentile stayed around 25.3 milliseconds. We kept the direct patch implementation for this release. The upper-tail result did not justify the additional memory and code yet.

#### Exercise and next experiment

A robot reaches an exit on one map and passes all eight brightness tests. What is still unknown? Whether it recognizes new exit artwork, handles a new map and still acts on time under load. Collect a visually different scene, label the intended action before running the policy, and measure both accuracy and decision latency.

</details>

<details>
<summary>14. Which agent played better?</summary>

12 December 2026. One agent instance completed four 33-second practice games with 646 decisions, zero refused inputs and zero dropped inputs. Its Blarglike screen showed floor 3, four nutrients and score 12. The same run ended with $390 in Asteroid Capitalist, 11 stone in Cavebots and 178 points in Off Line. Each counter belongs to that game.

#### An objective can change the best route

Blarglike multiplies the floor by nutrients. An agent that always chases the stairs can finish floor 3 with one nutrient and 3 points. A flower detour can raise the multiplier across several floors. The 12-point controller sometimes passed up a staircase directly beside it. We kept its source and tested a compromise: take a reachable adjacent exit and prefer nearby flowers elsewhere. That version scored 6 in its first 33-second run and passed all eight visual variants of the stair test. One run per policy leaves the ranking uncertain.

#### Why the failed test matters

The old test asks for Down on a frame where stairs are immediately beneath the player. The flower policy chose Right. This exposed a conflict between the old test and the new objective. We kept the test, preserved both policies, and recorded the choice in the build. For a delivery robot, the same question is whether to collect one more parcel or use a lift before its doors shut. The right test includes the value of both actions.

#### Teaching the agent what failure means

The controller predicts a movement and checks where the avatar appears next. If the harness reports a failed input, that prediction is no longer valid. Remembering the tile as blocked could send the agent down the wrong corridor. The revised code releases inputs and discards the unexecuted movement. Two fault-injection tests exercise this path and the separate case where the page is reloaded. This idea also applies to an assistant that submits a form: establish whether the click reached the browser before trying to fix the form contents.

</details>

<details>
<summary>15. Measuring survival and unfamiliar controls</summary>

#### Read the game clock

The start-only Cavebots defeat screen showed 00:01:30, zero bots created and zero tiles excavated. The test runner kept observing that screen and eventually ended after 304.2 game seconds. A different active run ended with the battle still visible at 92.7 game seconds. That is a censored result: we observed play until a cutoff. It cannot establish an exact first-battle duration. Our analysis script looks for the defeat heading in the video and saves the full frame so a person can read the actual duration.

*Original figure in the Word journal, at this point in the lesson.*

#### Can the agent learn which button does something?

We built a small test with four keys, only one of which moves a square toward a gate. The game gives no reward signal to the policy. It tries keys, remembers screen changes and periodically waits to see what moves on its own. With a quiet background, the policy that measures total pixel change reached the gate for all four possible bindings. With a flashing banner it succeeded for only one. A revision that estimates passive motion and discounts large changing regions succeeded for all four bindings both with and without the banner. This test has one sprite and a simple reward structure. Its results justify trying the method on a different task.

#### The reusable concept is credit assignment

When something changes after an action, how much credit should the action receive? Waiting samples a rough control condition. Looking for a small local change can help distinguish a moving object from an unrelated banner. A full-screen animation caused by a correct action could be wrongly discounted. In a website agent, a persistent order number would be stronger evidence of a purchase than a spinner or a flashing ad.

#### Follow-up evidence

The active controller completed a 180-game-second Cavebots episode with its battle still visible. Reviewing 1,699 sampled video frames found no defeat heading. The 90-second started-idle loss is an exact reading of the battle clock. The active run supplies a survival observation at a 180-second episode horizon. The game did not display its final battle duration, so the exact improvement remains open.

</details>

<details>
<summary>16. When the screen rewards the wrong action</summary>

#### A harder transfer test

We added a lamp to the gate exercise. One key now toggles the lamp and produces a large, localized change, but the square stays in place. The local-change explorer reached the gate in all four flashing-background cases before the lamp was added. With the controllable lamp it reached the gate in zero of four cases and made only five useful presses per case. Waiting can help remove passive background motion. It cannot tell a deliberately activated lamp from task progress.

#### What to build from this failure

The missing concept is a goal-directed progress signal. For a gate task, a possible signal is the distance between the controlled object and the destination. This requires identifying both reliably and checking what happens upon arrival. For an email agent, changing a draft proves that a tool works. Delivery confirmation is stronger evidence that a send task succeeded. We kept the visual-change explorer experimental after the lamp test.

#### Separating controls from decoration

Four gameplay frames in Cavebots contained a tooltip that the controller misread as a menu button. A candidate also checks for the dark surrounding menu screen. On those four frames plus the real opening and defeat screens, it made six appropriate menu decisions. It can still miss a redesigned menu with a bright backdrop. Treat this result as a targeted repair and compare survival under the same input conditions.

#### A cheap stress test before long runs

We passed one agent through 32 fabricated episode boundaries using real recorded images, four image sizes and eight briefs. We injected 32 refusals and 32 reloads across 128 decisions. Every reply was schema-valid and the checks confirmed per-episode memory resets. This isolates software recovery. Testing whether the agent can recover and make progress in a live game takes an actual episode.

#### Endurance observations

The release finished all 600 game seconds of Off Line. Each of its 2,999 replies landed at the next decision point, including 2,345 skips. Its final screen showed 324 points. The initial long control was interrupted. A fresh complete control is reported in the next entry. After induced losses, the same running agent restarted Off Line in 0.4 game seconds and returned to battle in Asteroid Capitalist in 0.4 game seconds. A separate Cavebots recovery test reached its wall-time limit before defeat. In the lamp exercise, measuring movement toward the explicitly described goal succeeded in eight of eight tests across two scenes and four key bindings. This gives the agent a reason to prefer moving the player over flashing the lamp.

</details>

<details>
<summary>17. Verifying a restart from pixels</summary>

#### Why a visible player can be misleading

After Blarglike drains its battery, the last dungeon and player remain on screen. The restart instruction is a small line of text over the board. A test observer running OCR on the entire noisy screenshot timed out. Cropping alone removed the timeout but still missed the lettering. We selected pale, nearly neutral text in a narrow strip, which separated the message from the colored wall texture. The experimental controller reads that strip only when the margin looks like it contains text and the controls give a restart key.

*Original figure in the Word journal, at this point in the lesson.*

#### What counted as recovery

A test lead-in repeatedly moved left until the battery reached zero. At 32.8 game seconds, an independent image check handed the terminal screen back to the warmed experimental agent. The agent recognized the message and pressed R. The next retained HUD shows 47 battery and active play. This verifies that the restart actually affected the game. The original detector and the higher-scoring flower policy remain available for comparison.

#### Timing is part of the action

In a separate live timing probe, all 12 undelayed and all 12 deliberately delayed 50 ms inputs landed four frames after their source frame. At 150 ms, all 12 landed eight frames later on this host. A 300 ms delay exceeded the probe’s 200 ms lifetime, so it sent skip each time. The experiment shows how observation delivery and dispatch consume part of the 200 ms between decisions. The skip rule was part of this diagnostic probe.

#### Transfer to a software agent

A stale screenshot may still show a button after a transaction finishes. Before clicking, look for a small piece of evidence tied to the current state, such as a fresh confirmation number. After acting, verify the consequence. Restarting a game is low-cost. For a payment or order, use a transaction identifier or status lookup to prevent duplicate actions.

#### Matched ten-minute comparison

Off Line’s high score was 433 versus 46 in one complete 600-second pair. The first attempts scored 432 and 46. Both runs had 2,999 replies. Two more pairs are needed. Cavebots also recovered on retry: defeat at 95.0 seconds, menu at 95.6 and battle at 104.6.

</details>

<details>
<summary>18. Did the agent actually help?</summary>

#### Put both agents on the same clock

13 December 2026. In Cavebots, the game displays battle duration only after defeat. The active Core was still alive at the end, so it had no final time to read. We found both battles in progress at 1.0 harness game seconds. The idle control showed its defeat panel by 95.8 seconds. The active Core was still playing at 179.8 seconds. Counting only its observed span gives 178.8 seconds. Giving the idle control the whole 95.8 seconds gives a conservative advantage of about 83 seconds on this pair. The control’s own defeat panel reports 90 seconds of battle time.

*Original figure in the Word journal, at this point in the lesson.*

#### Censoring and fair comparisons

Censoring means that observation ended before the event we wanted to time. The active Core might survive much longer. Waiting for its defeat would give an exact result but would take longer and might hit the time limit again. In a robot test, two robots can share a stopwatch even when only the first one has run out of power.

#### Find the event behind the counter

An agent can fire for a long time and hit nothing. Three consecutive views from the frozen release show a projectile near an enemy at 5.4 s, an explosion and $20 at 5.6 s, and the fading explosion at 5.8 s. The recorded inputs show that it aimed and held fire. This is one example of useful action. To evaluate consistency we need independent runs.

*Original figure in the Word journal, at this point in the lesson.*

</details>

<details>
<summary>19. When the agent presses a key and nothing moves</summary>

#### Use action history as evidence

A single failed move often means the avatar hit a wall. The experimental Blarglike agent remembers which directions failed to move it. A successful movement clears that memory. If three different directions fail, the agent checks for a pale line in the screen margin and an explicit restart key in the controls. These clues together can justify trying a restart. A refused input clears its pending prediction because it cannot tell us anything about the wall.

#### Why combine clues?

A timer alone could restart a live run while a player thinks or a door opens. Reading the restart message with OCR gives stronger evidence of its meaning, but running a text reader costs time and requires additional software. The cheaper detector checks only the appearance of text. A tooltip or a changed layout can fool it. A live test must show zero battery before the input and replenished battery afterward.

#### Why an isolated test failed

The first threshold required 16 pale pixels on one downsampled row. Two recorded terminal screens had only about 7 to 10. The detector therefore missed a genuine prompt. We adjusted the threshold and replayed six frames under three conditions each. Both terminal examples triggered with an explicit binding and accepted inputs. Frozen live views, missing restart bindings and refused inputs produced no retry. We used the same pictures during development, so this test measures a specific repair.

#### Ground an action in the instructions

One construction skill always pressed Q. It happened to fit the sample brief. We built a separate candidate that reads “Build with B” and “Press K to build” and uses the stated key. When the brief has no build key it omits that keypress. A browser agent faces the same issue when keyboard shortcuts change across applications. A small parser is quick and easy to test. A language model could cover more wording, at higher compute cost and with a need to verify the tool it proposes.

</details>

<details>
<summary>20. What the longer Blarglike trials showed</summary>

#### A detour earned a higher score

On the same public daily board, both policies showed 4 points after 20 game seconds. By 40 seconds the release had used up its battery. The flower-seeking agent still had 20 battery and had reached 16 points. At the last shared reading, 189 seconds, the flower agent showed 20, the release showed 4, and the agent that only opened the game showed 0. A flower can make later floors more valuable. Spending battery to reach one still carries the risk of missing an exit.

#### Why compare the same part of each recording?

We asked for 600 seconds. The three browsers ran concurrently and stopped at different game times between 189 and 199 seconds. The computer spent several seconds rendering one second of play. We lined up each recording with its input log and used the latest whole second all three had reached. This comparison supports a decision on this board. It leaves the full ten-minute endurance test open.

#### Check what happened after the keypress

The revised candidate reached score 20 in a separate normal trial. In a controlled recovery trial we deliberately drained its battery. After the candidate tried three different movement directions and saw a pale message line, it pressed R at 35.8 seconds. At 40 seconds battery read 46, and it reached floor 2 by the end. This verifies recovery when given that specific problem. For an agent filling in forms, the same principle is to check the accepted record after pressing Save.

*Original figure in the Word journal, at this point in the lesson.*

</details>

<details>
<summary>21. One agent, four games</summary>

#### What a game switch tests

14 December 2026. The same release played Off Line, Blarglike, Cavebots and Asteroid Capitalist for 30 seconds each. It made 595 accepted replies, and 594 reached the next decision point. There were no refused or dropped inputs and the agent worker stayed alive across all four games. A fresh process for each game would hide bugs caused by old targets, keys or map memory carrying into the next task.

#### Why keep the incomplete run?

An earlier attempt was meant to run each game for ten minutes. Its last observation was at 397.6 seconds of Off Line and it had no episode summary. The shorter retry answers whether the same agent can switch tasks successfully over two minutes of combined game time. Longer runs are still needed to test slow memory growth, repeated deaths and rare failures.

#### Check the program that will actually run

We executed the notebook setup and IPython write cell using three example attachment layouts. All three produced exactly the same bytes as the frozen release. This catches packaging errors that gameplay tests cannot see. The Kaggle server and its placeholder file still require a hosted run. A similar check helps a support agent whose development script and deployed service might load different tools.

#### Where to resume

The standalone handoff README gives the exact source hash, evidence directories, reproduction commands and remaining milestone tests. At this checkpoint one of the twelve requested full candidate and control pairs is verified. Keep the comparison fair by recording the same objective, seed and game time for both policies.

</details>

**End of historical material.** Return to the [remaining work and current run counts](#remaining-work-by-game-and-by-decision) before resuming.

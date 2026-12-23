"""Run the whole pipeline on TIP, in the right order, with one command.

    python run_all.py                          # every step, Step 0 to Step 6, the results summary, then the tests
    python run_all.py --validation-sample 100  # also draw a new sample of families to label (Step 0)
    python run_all.py --from 04_score          # resume from a step (earlier outputs must be up to date)
    python run_all.py --only landscape         # run a single step
    python run_all.py --list                   # show the steps and stop

Every step's printed output is shown on screen and saved to outputs/logs/<step>.log (plus outputs/logs/run_all.log
with all of them), so the numbers printed by the scripts (sector size, inventor-applicants dropped, ...) are kept.
The run stops at the first step that fails; fix it and resume with --from <that step>.
The precision report of the query (src/01b_validation_report.py) is not run here: it needs the hand-labelled
sample. Run it after labelling, or pass --validation-file <labelled file> to run it at the end.
"""
import argparse
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOGS = ROOT / "outputs" / "logs"

# (name, script and arguments). Step 4's extract comes before Step 3's score: Step 3 reads the office of first
# filing from it.
STEPS = [
    ("01_extract", ["src/01_extract.py"]),
    ("02_clean", ["src/02_clean.py"]),
    ("landscape", ["src/landscape.py"]),
    ("04_extract", ["src/04_present_score.py", "extract"]),
    ("05_extract", ["src/05_future_score.py", "extract"]),
    ("04_score", ["src/04_present_score.py", "score"]),
    ("05_score", ["src/05_future_score.py", "score"]),
    ("05_fairness", ["src/05_future_score.py", "fairness"]),
    ("06_quadrant", ["src/06_magic_quadrant.py"]),
    ("07_recommendation", ["src/07_recommendation.py"]),
    ("08_results", ["src/08_results_summary.py"]),
    ("tests", ["-m", "unittest", "discover", "-s", "tests", "-v"]),
]
NAMES = [name for name, _ in STEPS]


def run(name, args, combined):
    """Run one step from the project root, echo and save its output; return its exit code."""
    command = [sys.executable, "-u", *args]
    header = f"\n{'=' * 100}\n[{datetime.now():%H:%M:%S}] {name}: {' '.join(command[2:])}\n{'=' * 100}\n"
    print(header, end="", flush=True)
    combined.write(header)
    start = time.time()
    with open(LOGS / f"{name}.log", "w", encoding="utf-8") as log:
        process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace", bufsize=1)
        for line in process.stdout:
            sys.stdout.write(line)
            log.write(line)
            combined.write(line)
        code = process.wait()
    footer = f"[{name}] {'done' if code == 0 else f'FAILED (exit code {code})'} in {time.time() - start:.0f}s\n"
    print(footer, end="", flush=True)
    combined.write(footer)
    combined.flush()
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="start", choices=NAMES, help="start from this step")
    parser.add_argument("--only", choices=NAMES, help="run only this step")
    parser.add_argument("--skip-tests", action="store_true", help="do not run the tests at the end")
    parser.add_argument("--validation-sample", type=int, default=0, metavar="N",
                        help="Step 0: also draw a new sample of N families to label by hand")
    parser.add_argument("--validation-file", metavar="PATH",
                        help="labelled sample: run src/01b_validation_report.py on it at the end")
    parser.add_argument("--list", action="store_true", help="list the steps and stop")
    args = parser.parse_args()

    steps = [(n, list(a)) for n, a in STEPS]
    if args.validation_sample > 0:
        steps[0][1].extend(["--validation-sample", str(args.validation_sample)])
    if args.validation_file:
        steps.append(("01b_validation", ["src/01b_validation_report.py", args.validation_file]))
    if args.only:
        steps = [s for s in steps if s[0] == args.only]
    elif args.start:
        steps = steps[[n for n, _ in steps].index(args.start):]
    if args.skip_tests:
        steps = [s for s in steps if s[0] != "tests"]

    if args.list:
        for name, a in steps:
            print(f"{name:<20} python {' '.join(a)}")
        return 0

    LOGS.mkdir(parents=True, exist_ok=True)
    started = time.time()
    with open(LOGS / "run_all.log", "a", encoding="utf-8") as combined:
        combined.write(f"\n\n##### run_all.py started {datetime.now():%Y-%m-%d %H:%M:%S} "
                       f"(steps: {', '.join(n for n, _ in steps)})\n")
        for name, a in steps:
            code = run(name, a, combined)
            if code != 0:
                print(f"\nStopped at '{name}'. Its output is in outputs/logs/{name}.log. "
                      f"After fixing it, resume with:  python run_all.py --from {name}")
                return code
    print(f"\nAll {len(steps)} steps finished in {(time.time() - started) / 60:.1f} min. "
          f"Logs in outputs/logs/. To download the results without the caches:\n"
          f"  zip -r results.zip outputs -x \"*/cache/*\"")
    return 0


if __name__ == "__main__":
    sys.exit(main())

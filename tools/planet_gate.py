"""May the results of the planet round of January 2027 be read? (docs/plans/planet-tests-january.md, section 9)

The round started before the owner had answered two questions: are today's constants right for it, and which runs are judged. The frozen
winner.toml.txt says "pending" for them, for good. The answer goes ONCE into answers.toml.txt beside it, committed before anything is read:

    constants = "yes, <date>"        # or "no, <date>": then the runs are made again, and these are not read
    judged = "i3_hab1 i3_ben1"       # or "none"
    date = "<date of the answer>"

Every tool that reads a run calls argv(): it refuses a path in out/planets_jan until then.   python3 tools/planet_gate.py test | show
"""
import pathlib
import subprocess
import sys
import tempfile
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
HERE = "cases/bench/planets_jan"
KEYS = ("constants", "judged")


def pending(text):
    return text.startswith("pending")


def answers(root=ROOT):
    """(constants, judged) as answered; stops if an answer is pending, not committed, or was changed after its first commit."""
    said = tomllib.loads((root / HERE / "winner.toml.txt").read_text())["answers"]
    if any(pending(said[k]) for k in KEYS):
        f, name = root / HERE / "answers.toml.txt", f"{HERE}/answers.toml.txt"
        if not f.exists():
            raise SystemExit(f"NOTHING IS READ: the owner's answers are pending ({name} is not there)")

        def git(*a):
            return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True).stdout.split()

        if git("status", "--porcelain", "--", name):
            raise SystemExit(f"NOTHING IS READ: {name} is not committed as it stands")
        if len(n := git("log", "--format=%H", "--", name)) != 1:
            raise SystemExit(f"NOTHING IS READ: {name} was changed after its first commit ({len(n)} commits); the answer is given once")
        late = tomllib.loads(f.read_text())
        if set(late) != {*KEYS, "date"} or any(not isinstance(v, str) or v.strip() in ("", "?") or pending(v) for v in late.values()):
            raise SystemExit(f"NOTHING IS READ: {name} needs constants, judged and date, each answered")
        said = {k: late[k] if pending(said[k]) else said[k] for k in KEYS}
    if said["constants"].split(",")[0] != "yes":
        raise SystemExit("NOTHING IS READ: the owner has not said yes to the constants; the runs are made again")
    return said["constants"], said["judged"]


def argv():
    """For the single-run tools: refuses if an argument lies in the round's folder and the answers are not there."""
    for a in sys.argv[1:]:
        p = pathlib.Path(a.rsplit("=", 1)[-1]).resolve()
        if p.is_relative_to(ROOT / "out/planets_jan"):
            answers()


def self_test():
    with tempfile.TemporaryDirectory() as t:
        root = pathlib.Path(t)
        d = root / HERE
        d.mkdir(parents=True)

        def git(*a):
            subprocess.run(["git", "-C", t, "-c", "user.name=t", "-c", "user.email=t", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True)

        def refused(why):
            try:
                answers(root)
            except SystemExit as e:
                assert why in str(e), (why, str(e))
            else:
                raise AssertionError(f"read although: {why}")

        git("init", "-q")
        (d / "winner.toml.txt").write_text('[answers]\nconstants = "pending, x"\njudged = "pending, x"\n')
        refused("pending")
        f = d / "answers.toml.txt"
        f.write_text('constants = "yes, x"\njudged = "none"\n')
        refused("not committed")
        git("add", "."), git("commit", "-qm", "1")
        refused("needs constants")
        git("rm", "-q", "--cached", str(f)), f.unlink()
        for text, why in (('constants = "yes, x"\njudged = "i3_hab1"\ndate = "x"\n', None), ('constants = "no, x"\njudged = "none"\ndate = "x"\n', "made again")):
            subprocess.run(["rm", "-rf", str(root / ".git")], check=True)
            git("init", "-q")
            f.write_text(text)
            git("add", "."), git("commit", "-qm", "1")
            if why:
                refused(why)
            else:
                assert answers(root) == ("yes, x", "i3_hab1")
                f.write_text(text.replace("i3_hab1", "none"))
                refused("not committed")
                git("commit", "-qam", "2")
                refused("changed after")
        (d / "winner.toml.txt").write_text('[answers]\nconstants = "yes, x"\njudged = "none"\n')
        assert answers(root) == ("yes, x", "none")


if __name__ == "__main__":
    self_test()
    print("self-test passed" if sys.argv[1:] != ["show"] else answers())

"""7. 再チェック の手順を、git・gh・python を偽物に置き換えて動かし、失敗したときにマージしないことを確かめる。"""
import pathlib
import shutil
import subprocess

import pytest
import yaml

WF = pathlib.Path(__file__).resolve().parents[1] / ".github" / "workflows" / "7-recheck.yml"
STEPS = {s.get("id") or s.get("name"): s for s in yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["recheck"]["steps"]}
BASH = shutil.which("bash")
pytestmark = pytest.mark.skipif(not BASH, reason="bash が無い")

FAKE = """
export GITHUB_OUTPUT=out.txt
python() { echo "python $*" >> calls.txt; case "$*" in *" check "*) return ${CHECK_RC:-0};; *" review "*) return ${REVIEW_RC:-0};; esac; return 0; }
git() { echo "git $*" >> calls.txt; case "$1 $2" in "merge --no-edit") return ${MERGE_RC:-0};; "diff --cached") return 1;; "rev-parse HEAD") echo sha1;; esac
  case "$1" in push) return ${PUSH_RC:-0};; commit) return ${COMMIT_RC:-0};; esac; return 0; }
gh() { echo "gh $*" >> calls.txt; [ "$2" = view ] && echo sha1; return 0; }
sleep() { :; }
"""


def step(tmp_path, key, **env):
    sets = "".join(f"export {k}='{v}'\n" for k, v in env.items())
    script = tmp_path / "step.sh"
    script.write_text(sets + FAKE + STEPS[key]["run"], encoding="utf-8", newline="\n")
    rc = subprocess.run([BASH, "-e", "step.sh"], cwd=tmp_path, capture_output=True).returncode
    calls = tmp_path / "calls.txt"
    return rc, calls.read_text(encoding="utf-8") if calls.exists() else ""


def test_failed_check_never_reaches_gate(tmp_path):
    rc, calls = step(tmp_path, "gate", SLUGS="a", AUTOFIX="false", CHECK_RC=1)
    assert rc != 0 and " check " in calls and " gate " not in calls


def test_gate_step_passes_only_when_every_article_passes(tmp_path):
    assert step(tmp_path, "gate", SLUGS="a b", AUTOFIX="false")[0] == 0
    assert step(tmp_path, "gate", SLUGS="a", AUTOFIX="true", REVIEW_RC=2)[0] != 0
    assert step(tmp_path, "gate", SLUGS=" ", AUTOFIX="false")[0] != 0


@pytest.mark.parametrize("merge_rc, ok", [(0, "true"), (1, "false")])
def test_main_merge_result_is_recorded(tmp_path, merge_rc, ok):
    assert step(tmp_path, "main", MERGE_RC=merge_rc)[0] == 0
    assert (tmp_path / "out.txt").read_text().strip() == f"ok={ok}"


@pytest.mark.parametrize("env", [{"MAIN_OK": "false"}, {"MAIN_OK": ""}, {"PUSH_RC": 1}, {"COMMIT_RC": 1}, {"GATE": "failure"}])
def test_result_step_does_not_merge_on_failure(tmp_path, env):
    rc, calls = step(tmp_path, "結果を反映", **{"PR": 1, "SLUGS": "a", "GATE": "success", "MAIN_OK": "true", **env})
    assert "gh pr comment" in calls and "gh pr merge" not in calls and "--remove-label" not in calls
    assert (rc == 0) == ("GATE" in env)


def test_result_step_merges_only_the_checked_commit(tmp_path):
    rc, calls = step(tmp_path, "結果を反映", PR=1, SLUGS="a", GATE="success", MAIN_OK="true")
    assert rc == 0 and "gh pr merge 1 --squash --delete-branch --match-head-commit sha1" in calls

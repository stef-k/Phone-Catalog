"""Offline publication checks. No request, tag or release leaves this process."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import pytest

from scripts import promote
from test_package import package_members


def archive(files):
    data = BytesIO()
    with ZipFile(data, "w") as bundle:
        for name, value in files.items():
            bundle.writestr(name, value)
    return data.getvalue()


@pytest.fixture
def candidate(monkeypatch):
    commit = "b" * 40
    package = archive({"Katalogos/" + name: data for name, data in package_members().items()})
    digest = sha256(package).hexdigest()
    files = {"Katalogos.zip": package, "SHA256SUMS": f"{digest}  Katalogos.zip\n".encode()}
    for key, value in dict(GITHUB_REPOSITORY="example/catalog", GITHUB_REF="refs/heads/main",
                           GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_SHA=commit, QUALIFIED="true",
                           VERSION="v2.0.0", VERIFY_RUN="22", VERIFY_ATTEMPT="3", ARTIFACT_ID="7",
                           ZIP_SHA256=digest).items():
        monkeypatch.setenv(key, value)
    repo = {"full_name": "example/catalog"}
    run = dict(id=22, repository=repo, head_repository=repo, head_branch="main", event="push", head_sha=commit,
               run_attempt=3, status="completed", conclusion="success", workflow_id=88,
               path=".github/workflows/catalog-release.yml")
    job = dict(run_id=22, head_sha=commit, run_attempt=3, name="verify", conclusion="success",
               steps=[dict(name="Preserve the verified Windows archive", conclusion="success")])
    artifact = dict(id=7, name="Katalogos-windows-22-3", expired=False, workflow_run=run)
    main = dict(sha=commit)
    tags, writes = [], []
    replies = {
        "actions/workflows/catalog-release.yml": {"id": 88},
        "actions/runs/22": run,
        "actions/runs/22/attempts/3/jobs": {"jobs": [job]},
        "actions/artifacts/7": artifact,
        "git/ref/heads/main": {"object": main},
        "git/matching-refs/tags/v2.0.0": tags,
        "releases?per_page=100": [[]],
    }

    def offline(*args):
        if args[0] == "api":
            path = args[1].removeprefix("repos/example/catalog/")
            if path == "actions/artifacts/7/zip":
                return archive(files)
            if path != "git/refs":
                return json.dumps(replies[path]).encode()
            tags.append({"ref": "refs/tags/v2.0.0", "object": dict(sha=commit)})
        if args[:2] == ("release", "upload"):
            assert {Path(name).name: Path(name).read_bytes() for name in args[3:]} == files
        writes.append(args)
        return b"{}"

    monkeypatch.setattr(promote, "gh", offline)
    return run, job, artifact, main, files, tags, writes


def test_reject_unqualified_attempt_or_changed_assets(candidate, monkeypatch):
    run, job, artifact, main, files, tags, writes = candidate
    promote.promote(write=False)
    for target, key, wrong in (
        (run, "event", "pull_request"), (run, "event", "workflow_dispatch"), (run, "head_branch", "feature/catalog-v2"),
        (run, "head_sha", "old"), (run, "workflow_id", 9), (run, "run_attempt", 4), (run, "conclusion", "failure"),
        (job, "run_attempt", 2), (job, "steps", []), (job, "conclusion", "failure"), (main, "sha", "moved"),
        (artifact, "id", 8), (artifact, "name", "Katalogos-windows-22-2"), (artifact, "expired", True),
        (artifact, "workflow_run", {"id": 21}), (files, "extra", b""), (files, "SHA256SUMS", files["SHA256SUMS"] * 2),
        (files, "Katalogos.zip", b"broken"),
    ):
        with monkeypatch.context() as patch:
            patch.setitem(target, key, wrong)
            with pytest.raises((ValueError, BadZipFile)):
                promote.promote(write=True)
    for name, value in (("GITHUB_REF", "refs/heads/feature/catalog-v2"), ("QUALIFIED", "false"),
                        ("ZIP_SHA256", "0" * 64), ("VERSION", "invalid")):
        with monkeypatch.context() as patch:
            patch.setenv(name, value)
            with pytest.raises(ValueError):
                promote.promote(write=True)
    for tag in ("v0.9.0", "v2.0.0-rc.1"):
        monkeypatch.setenv("VERSION", tag)
        assert promote.Candidate.from_dispatch().prerelease
    assert not tags and not writes


def test_promote_exact_files_once(candidate):
    *_, tags, writes = candidate
    promote.promote(write=True)
    tag, draft, upload, publish = writes
    assert tag[0] == "api" and tag[-3] == "ref=refs/tags/v2.0.0" and tag[-1] == "sha=" + "b" * 40
    assert "--draft" in draft and "--prerelease" not in draft
    assert upload[:3] == ("release", "upload", "v2.0.0")
    assert "--draft=false" in publish
    with pytest.raises(ValueError, match="already exists"):
        promote.promote(write=True)
    assert len(writes) == 4 and len(tags) == 1


def test_failed_publication_preserves_tag_and_reports_state(candidate, monkeypatch, capsys):
    *_, tags, writes = candidate
    offline = promote.gh

    def fail_upload(*args):
        result = offline(*args)
        if args[:2] == ("release", "upload"):
            raise OSError("interrupted upload")
        return result

    monkeypatch.setattr(promote, "gh", fail_upload)
    with pytest.raises(OSError):
        promote.promote(write=True)
    assert len(tags) == 1 and len(writes) == 3
    output = capsys.readouterr().out
    assert "Tag commits" in output and "Matching releases" in output and "manually" in output

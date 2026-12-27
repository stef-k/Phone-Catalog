"""Promote a qualified Windows artifact without rebuilding or modifying its files."""
from dataclasses import dataclass
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from .package import validate_package

WORKFLOW = "catalog-release.yml"
ASSETS = ("Katalogos.zip", "SHA256SUMS")


def gh(*args):
    return subprocess.check_output(["gh", *args])


def api(path, *args):
    return json.loads(gh("api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}", *args))


def validate_tag(tag: str) -> None:
    """Follow WebApp-Starter v1.2.0's tag format, then check the Git ref."""
    if not re.fullmatch(r"v\d+\.\d+\.\d+(?:-[A-Za-z0-9][A-Za-z0-9.-]*)?", tag, re.ASCII):
        raise ValueError("Release tag must be vMAJOR.MINOR.PATCH with an optional prerelease suffix")
    subprocess.run(["git", "check-ref-format", f"refs/tags/{tag}"], check=True)


@dataclass(frozen=True)
class Candidate:
    tag: str
    sha: str
    run: int
    attempt: int
    artifact: int
    digest: str

    @property
    def prerelease(self):
        return self.tag.startswith("v0.") or "-" in self.tag

    @classmethod
    def from_dispatch(cls):
        """Check dispatch context before interpreting any operator input as a path or ref."""
        env = os.environ
        if env["GITHUB_EVENT_NAME"] != "workflow_dispatch" or env["GITHUB_REF"] != "refs/heads/main":
            raise ValueError("Select main in the manual release workflow")
        if env["QUALIFIED"] != "true":
            raise ValueError("Confirm the completed qualification record")
        validate_tag(env["VERSION"])
        if not re.fullmatch("[0-9a-f]{64}", env["ZIP_SHA256"]):
            raise ValueError("Supply the qualified lowercase Katalogos.zip SHA-256")
        ids = [env[key] for key in ("VERIFY_RUN", "VERIFY_ATTEMPT", "ARTIFACT_ID")]
        if not all(re.fullmatch("[1-9][0-9]*", value) for value in ids):
            raise ValueError("Expected positive decimal run, attempt and artifact IDs")
        return cls(env["VERSION"], env["GITHUB_SHA"], *map(int, ids), env["ZIP_SHA256"])


def check_run(candidate):
    """Only the current successful push attempt can supply the archive."""
    workflow = api(f"actions/workflows/{WORKFLOW}")
    run = api(f"actions/runs/{candidate.run}")
    repo = os.environ["GITHUB_REPOSITORY"]
    expected = dict(id=candidate.run, run_attempt=candidate.attempt, workflow_id=workflow["id"],
                    path=f".github/workflows/{WORKFLOW}", head_branch="main", event="push",
                    head_sha=candidate.sha, status="completed", conclusion="success")
    if (run["repository"]["full_name"] != repo or run["head_repository"]["full_name"] != repo
            or any(run[key] != value for key, value in expected.items())):
        raise ValueError("Require the latest successful verification attempt for this main push")


def check_upload(candidate):
    """A partial rerun can succeed without executing the original upload job again."""
    path = f"actions/runs/{candidate.run}/attempts/{candidate.attempt}/jobs"
    jobs = [job for job in api(path)["jobs"] if job["name"] == "verify"]
    if len(jobs) != 1:
        raise ValueError("Expected the verification job for this attempt")
    job = jobs[0]
    if (job["run_id"] != candidate.run or job["run_attempt"] != candidate.attempt
            or job["head_sha"] != candidate.sha or job["conclusion"] != "success"
            or not any(step["name"] == "Preserve the verified Windows archive" and step["conclusion"] == "success"
                       for step in job["steps"])):
        raise ValueError("Require a successful archive upload in the selected attempt")


def download(candidate, folder):
    """Fetch by immutable ID and validate both delivered files before use."""
    path = f"actions/artifacts/{candidate.artifact}"
    artifact = api(path)
    origin = artifact["workflow_run"]
    if (artifact["id"] != candidate.artifact or artifact["expired"] or origin["id"] != candidate.run
            or origin["head_sha"] != candidate.sha or origin["head_branch"] != "main"
            or artifact["name"] != f"Katalogos-windows-{candidate.run}-{candidate.attempt}"):
        raise ValueError("Wrong or expired verification artifact")
    raw = gh("api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}/zip")
    with ZipFile(BytesIO(raw)) as bundle:
        if sorted(bundle.namelist()) != list(ASSETS):
            raise ValueError("Expected only Katalogos.zip and SHA256SUMS")
        for name in ASSETS:
            (folder / name).write_bytes(bundle.read(name))
    digest = validate_package(folder / "Katalogos.zip")
    if (digest != candidate.digest
            or (folder / "SHA256SUMS").read_bytes() != f"{digest}  Katalogos.zip\n".encode("ascii")):
        raise ValueError("ZIP, checksum and qualification record must agree")


def tag_state(tag):
    return [ref["object"]["sha"] for ref in api(f"git/matching-refs/tags/{tag}")
            if ref["ref"] == f"refs/tags/{tag}"]


def releases():
    pages = api("releases?per_page=100", "--paginate", "--slurp")
    return [release for page in pages for release in page]


def check_version(candidate):
    history = releases()
    if tag_state(candidate.tag) or any(row["tag_name"] == candidate.tag for row in history):
        raise ValueError("Tag or release already exists")
    if not candidate.prerelease and candidate.tag != "v2.0.0":
        if not any(row["tag_name"] == "v2.0.0" and not row["draft"] and not row["prerelease"] for row in history):
            raise ValueError("The first stable rewrite release must be v2.0.0")


def report_partial(tag):
    """Inspect only. A maintainer must reconcile any partial publication."""
    print(f"::error::Check {tag} manually before any further publication.")
    try:
        print("Tag commits:", tag_state(tag))
    except Exception:
        print("Tag state unavailable")
    try:
        found = [(row["id"], row["draft"], [asset["name"] for asset in row["assets"]])
                 for row in releases() if row["tag_name"] == tag]
        print("Matching releases (ID, draft, assets):", found)
    except Exception:
        print("Release and asset state unavailable")


def publish(candidate, folder):
    tag = candidate.tag
    notes = (
        f"Phone Catalog {tag} for Windows x64, commit {candidate.sha}. "
        f"Verification run {candidate.run}, attempt {candidate.attempt}, artifact {candidate.artifact}. "
        f"ZIP SHA-256 {candidate.digest}.\n\n"
        "Check SHA256SUMS and extract to a fresh folder. Open Help.html for offline help in Greek and English. "
        "Read UPGRADE.md before changing existing data. "
        "Keep a complete backup. Synthetic Jet conversion cannot establish compatibility with your MDB. "
        "Check your records before cutover. Hosted checks alone cannot verify offline operation, reboot or desktop Office."
    )
    flags = ["--prerelease"] if candidate.prerelease else []
    if api("git/ref/heads/main")["object"]["sha"] != candidate.sha:
        raise ValueError("main has moved since dispatch")
    try:
        api("git/refs", "-f", f"ref=refs/tags/{tag}", "-f", f"sha={candidate.sha}")
        # Create a draft first. Never overwrite assets or delete anything after a failed transfer.
        gh("release", "create", tag, "--verify-tag", "--draft", "--title", tag, "--notes", notes, *flags)
        gh("release", "upload", tag, *(str(folder / name) for name in ASSETS))
        gh("release", "edit", tag, "--verify-tag", "--draft=false")
    except Exception:
        report_partial(tag)
        raise


def promote(*, write):
    candidate = Candidate.from_dispatch()
    check_version(candidate)
    check_run(candidate)
    check_upload(candidate)
    with TemporaryDirectory() as work:
        folder = Path(work)
        download(candidate, folder)
        check_run(candidate)
        print(f"Verified {candidate.tag} at {candidate.sha} with ZIP SHA-256 {candidate.digest}")
        if write:
            publish(candidate, folder)


if __name__ == "__main__":
    if sys.argv[1:] not in (["verify"], ["publish"]):
        raise SystemExit("Expected verify or publish")
    promote(write=sys.argv[1] == "publish")

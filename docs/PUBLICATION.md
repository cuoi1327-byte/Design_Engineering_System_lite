# Publication runbook

For the owner after approving the exact tree, repository URL, visibility, public
attribution identity, and rights scope. The Apache-2.0 `LICENSE` file is already
in this candidate. Recheck privacy, provenance, and security before publication.

1. Review `ALLOWLIST.txt`, `ATTRIBUTION.md`, `RELEASE_POLICY.md`,
   `EVALUATION.md`, and the complete file tree. Confirm that every original file
   is owned or controlled by the project owner and that every third-party item
   is either excluded or separately cleared. Confirm the public copyright
   attribution identity. Do not treat a passing checksum as a rights review.
2. Create an empty repository at the approved GitHub destination with the
   approved visibility. Do not initialise it with extra files.
3. In a separate copy of the approved export, run the following. The placeholder
   is the exact approved HTTPS or SSH Git URL. Use the existing supported
   authentication mechanism, without storing credentials in files.

~~~sh
python3 -B install.py --verify
python3 -B tests/verify_release.py
git init -b main
git add -A
git diff --cached --name-status
git diff --cached --check
git status --short
~~~

Compare staged filenames with the approved allowlist plus `RELEASE.sha256`.
Stop for any unexpected file. After explicit approval of the staged tree, run:

~~~sh
git commit -m "Prepare Design Engineering System v2.0.0-rc.1"
git remote add origin APPROVED_GITHUB_GIT_URL
git push -u origin main
~~~

If separately approved, create the prerelease tag and publish a GitHub
prerelease. Attach only the reviewed archive and its checksum. The tag commands
are:

~~~sh
git tag -a v2.0.0-rc.1 -m "Design Engineering System v2.0.0-rc.1"
git push origin v2.0.0-rc.1
~~~

Use the repository's Releases page to select that tag and mark it as a
pre-release. State the scope and limitations from `EVALUATION.md`. Leave the
existing v1.0 release and all historical packages intact.

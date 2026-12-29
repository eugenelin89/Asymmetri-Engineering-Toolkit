# Asymmetri Engineering Toolkit

A reviewable distribution of [Matt Pocock’s skills](https://github.com/mattpocock/skills) for Codex. The initial baseline contains the 20 engineering and 7 productivity skills from the upstream 1.3.2 plugin. See [the lock file](skills.lock.json) for the approved revision, source paths and per-file SHA-256 digests.

## Personal plugin

[Download the current plugin](https://github.com/eugenelin89/Asymmetri-Engineering-Toolkit/releases/latest) from **Assets**. Choose the versioned Asymmetri Engineering ZIP and keep it compressed. GitHub's automatic source archives contain the repository instead of the import layout.

On the web, open Plugins and open the existing plugin and choose **Edit → ••• beside Save and publish → Upload new version** when available. Select the release ZIP, save if prompted and reconnect if disconnected. For a first import, use Add ZIP file or Upload plugin archive, then connect if prompted. Check the account and workspace before importing a second copy. Open a fresh Cloud conversation. The [experiment log](experiments/README.md) explains how to test explicit selection separately from registry discovery. The seven-skill pilot passed availability checks and one interview workflow. [005F](experiments/005F.md) confirmed that the upgrade retained the original identity and all 11 expected model-visible entries. Explicit selection of the other 16 in the expanded release remains unverified.

### Build and release

From a reviewed checkout, use Python 3.9+ and Git.

```sh
python3 -m unittest discover -s tests -v
python3 -m scripts.package_plugin
(cd dist && sha256sum -c *.zip.sha256)
```

On macOS use `shasum -a 256 -c` in place of `sha256sum -c`. The builder verifies the lock, preserves all listed skill files, includes both licenses and writes a deterministic ZIP plus a checksum in `dist/`. It never runs skill scripts. Use the checksum matching your version.

[Verification](.github/workflows/verify.yml) builds a test package on PRs and main. To publish, change [VERSION](VERSION) to a new major.minor.patch number on main after reviewing the locked sources. [Release](.github/workflows/release.yml) tests, builds, creates the tag and GitHub Release, then downloads and compares both assets. Manual runs on main support retries. Existing releases are never overwritten. Use a fresh version for corrections. For rollback, retrieve a known good release and check its digest before reimporting where supported. The daily check proposes source changes only. Installed copies do not receive updates from this workflow.

## Repository and CLI usage

1. Check out this repository, open a task rooted in it and record the checkout SHA. Inspect the skills in the composer if available. A chat opened before checkout may have an older skill list.
2. Follow the [read-only live check](experiments/005B.md). For everyday use, select the repository skill explicitly. Start with `grill-me` for an interview or `tdd` for test design.
3. Before using the engineering workflow in an app, review the [setup instructions](.agents/skills/setup-matt-pocock-skills/SKILL.md) there. Choose the tracker, domain documentation and label conventions. Setup can edit files and external resources. It is separate from installing the files.

## How updates reach you

[Check Pocock skills](https://github.com/eugenelin89/Asymmetri-Engineering-Toolkit/actions/workflows/update.yml) runs daily at 14:17 UTC and supports manual runs on main. It compares the full Git revision even if the upstream version string is unchanged. The job reads Git blobs from the official manifest without checking out or executing upstream scripts. No difference means no update branch.

A changed revision produces a report and a dedicated candidate branch. The workflow attempts one pull request per revision. It leaves main and consumer repositories alone. Review the diff, especially scripts, new dependencies, instructions that authorize side effects and third-party notices. Run the client probes before promoting a candidate. Close superseded PRs and merge only the intended revision. A closed PR suppresses repeated requests for the same revision.

If the branch exists but PR creation is denied, the job fails visibly and records a compare link in the run summary. Open the PR manually or enable **Allow GitHub Actions to create and approve pull requests** under Settings → Actions → General and rerun. The workflow never approves a PR. If a license, dependency or file safety check fails, review upstream manually. [Verify toolkit](https://github.com/eugenelin89/Asymmetri-Engineering-Toolkit/actions/workflows/verify.yml) also checks PRs and changes on main. The update job runs its own tests before proposing changes because bot-created events may not trigger additional workflows.

## Verify and distribute

Run from the toolkit root with Python 3.9+ and Git. The discovery probe also needs Codex CLI. Use an unused destination outside application checkouts.

```sh
python3 scripts/toolkit.py verify
python3 -m unittest discover -s tests -v
python3 scripts/probe.py --list-only
python3 scripts/toolkit.py export ../toolkit-export
```

The export contains complete `.agents/skills/<name>/` directories, notices and the lock file. It refuses to overwrite an existing destination. Review the export in a separate consumer branch. Compare the previous lock, remove only previously managed names that disappeared, preserve unrelated skills and stop on name conflicts or locally modified copies. Record the toolkit commit in the PR. Recheck discovery in a fresh consumer session. Roll back by reverting the consumer update as one change. This repository has no automatic write access to other repositories.

For a manual update, use a clean toolkit branch and a separate clone of the official source at the selected commit. Run `python3 scripts/toolkit.py sync /path/to/clone`, inspect the report and rerun verification. The script uses the clone's HEAD. Keep all customized skills separate from this managed set. The dependency list covers known relationships from 005A and needs review when the upstream instructions change.

## Provenance

- [005A evidence summary](experiments/005A.md) and [005B procedure and results](experiments/005B.md)
- [Upstream manifest](third_party/mattpocock/plugin.json) · [Matt Pocock MIT license](third_party/mattpocock/LICENSE)
- [PR skill credits](.agents/skills/pr/CREDITS.md) · [HumanLayer notice](third_party/mattpocock/HumanLayer-LICENSE) from [revision 4d69d20](https://github.com/humanlayer/skills/blob/4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329/LICENSE)

This public repository carries the skill distribution and sanitized experiment notes. Keep private project reports, credentials and client-specific workflows outside it.

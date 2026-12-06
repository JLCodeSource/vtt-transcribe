# PyPI Publishing Setup

This guide covers the one-time setup for publishing `vtt-transcribe` to PyPI and TestPyPI. It is for maintainers of a
copy of the project; you do not need it to use or contribute to the package.

## Overview

Releases are published by GitHub Actions using PyPI Trusted Publishers (OIDC), so no API token is stored in GitHub.
API tokens are only needed to publish by hand from a local machine (`make publish-test`, `make publish`), and live in a
local `.env` file that is never committed.

## Why TestPyPI?

TestPyPI (https://test.pypi.org) is a separate PyPI instance for testing:
- **Safe testing:** try the full release process without affecting production
- **Catch issues early:** verify package metadata, README rendering and the install process
- **No mistakes on production:** a version published to PyPI cannot be deleted or reused

## 1. TestPyPI (optional but recommended)

1. Create an account at https://test.pypi.org/account/register/, verify the email and enable 2FA.
2. Register the project at https://test.pypi.org/manage/projects/ (name: `vtt-transcribe`).
3. Add a Trusted Publisher for the project (Owner, Repository, Workflow `publish-testpypi.yml`, Environment `testpypi`). See https://docs.pypi.org/trusted-publishers/.

## 2. Production PyPI

1. Use a PyPI account with 2FA enabled (https://pypi.org).
2. Add a Trusted Publisher for the project with Workflow `publish.yml` and Environment `pypi`.

## 3. GitHub environments

Create an environment named `testpypi` (if you publish to TestPyPI) and one named `pypi` (Settings > Environments) with protection rules on `pypi`: required reviewers, and deployment
branches limited to tags. Environment names are case-sensitive and must match the Trusted Publisher configuration.

## Verification checklist

- [ ] PyPI and TestPyPI accounts have 2FA enabled
- [ ] Project `vtt-transcribe` is registered on PyPI (and on TestPyPI, if used)
- [ ] Trusted Publisher configured on each index, matching the repository, workflow file and environment exactly
- [ ] GitHub environment `pypi` exists with required reviewers and deployment branches limited to tags
- [ ] The workflow has `id-token: write` permission

## Dry run

Run the publish workflow without publishing (build only):

```bash
gh workflow run publish.yml -f dry_run=true
```

## Publishing by hand to TestPyPI

Create a token at https://test.pypi.org/manage/account/token/ (scope it to the project, or to the whole account for
the first upload). It is shown once. Put it in `.env`:

```bash
echo 'TESTPYPI_API_TOKEN=pypi-your-testpypi-token-here' >> .env
```

Then build and upload:

```bash
make build
make publish-test      # reads TESTPYPI_API_TOKEN
```

The package appears at https://test.pypi.org/project/vtt-transcribe/. Install it to check:

```bash
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ vtt-transcribe
vtt --version
python -c "import vtt_transcribe; print('ok')"
```

`make publish` does the same for production PyPI with `PYPI_API_TOKEN`; prefer the automated workflow for real releases.

## Troubleshooting

### "Trusted publisher configuration does not match"
- Check that Owner, Repository, Workflow and Environment names match exactly; the environment name is case-sensitive.

### "Environment protection rules"
- Make sure a required reviewer is configured and the tag matches the deployment branch pattern.

### "Permission denied" or "OIDC token verification failed"
- Check that 2FA is enabled on the index and the Trusted Publisher is configured correctly.
- Check that the workflow has `id-token: write` permission.

### "Project name already taken"
- On TestPyPI, if `vtt-transcribe` is taken, use another name for test uploads only.

## Security notes

### Why OIDC is better than API tokens
- **No secrets:** nothing to leak or rotate
- **Short-lived:** OIDC tokens expire after minutes
- **Scoped:** only the configured workflow can publish
- **Auditable:** PyPI shows which workflow published each version

### Do not
- Share API tokens in code, logs or commits
- Disable 2FA (required for Trusted Publishers)
- Skip environment protection rules
- Publish to production PyPI without testing on TestPyPI first

## References

- [PyPI Trusted Publishers](https://docs.pypi.org/trusted-publishers/)
- [GitHub OIDC](https://docs.github.com/en/actions/deployment/security-hardening-your-deployments/about-security-hardening-with-openid-connect)
- [TestPyPI help](https://test.pypi.org/help/)

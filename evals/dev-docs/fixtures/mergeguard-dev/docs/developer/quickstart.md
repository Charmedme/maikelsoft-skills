---
title: Check your first pull request
description: Install Mergeguard on one repository, add a policy file, and see the status check mergeguard/policy on a new pull request.
type: quickstart
owner: Team Mergeguard
last_validated: 2026-12-01
audience: developer
status: draft
applies_to: Mergeguard 2.3
samples_tested: no
---

# Check your first pull request

:::note[In short]
**Goal:** see the Mergeguard status check on a pull request.
**For:** developers who maintain a GitHub repository.
**When:** after you install the app.
**Needs:** admin access to one GitHub repository.
:::

## Authentication

Mergeguard uses the permissions of the GitHub App. Install the app on the repository from https://github.com/apps/mergeguard-example. You need no token.

## First request

Add this policy file as `.mergeguard.yml` in the root of the repository:

```yaml
require:
  approvals: 2
```

Then open a pull request.

## Response

The pull request shows this status check:

```text
mergeguard/policy — 0 of 2 approvals
```

## Next steps

- Add more rules to the policy file.
- Ask a reviewer to approve the pull request.

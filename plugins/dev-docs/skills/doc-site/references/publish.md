# Publish the site

Read this file in the mode Publish. It puts the site of a doc set on GitHub Pages from its own repository. The checks run on each pull request and before each deploy. A push and the settings of the repository are steps for a person: the skill gives the commands and asks first.

## Contents

- Before the first push: the privacy pass
- The workflows
- Branch protection
- A site under a sub-path

## Before the first push: the privacy pass

A push makes each file and each commit public. Run the privacy pass before the first push, and after each large change:

```sh
python3 ${CLAUDE_SKILL_DIR}/scripts/sitepublish.py --privacy --repo .
```

| Finding | Severity | Fix |
|---|---|---|
| An absolute local path (`/home/name/`, `/Users/name/`, `C:\Users\`) in a file of the push | Error | Make the path relative. A path in a meta file (`reference_text` of `style.md`) goes too |
| A commit email or `user.email` that is not a noreply address | Error | Set `git config user.email` to the noreply address of the owner. Ask the owner before you rewrite a commit. Never push a personal email address |
| An image that a page shows, and git does not track | Error | Commit the scaled image. The CI has no ImageMagick, so it cannot scale an image |
| A workflow or a script that calls ImageMagick (`magick`, `convert`, `mogrify`) | Error | Scale the image on your computer and commit the result |
| An HTML comment in a page | Warning | An internal note does not go public: remove it, or move it to the report |
| An email address in a file of the push | Warning | Remove it, or give `--allow-email` when the owner wants it public |

Also run `sitecheck.py` on the build: A44 finds an absolute local path in the built files.

## The workflows

`sitepublish.py` writes two workflows into `.github/workflows/` of the repository. Each action has the pin of `assets/versions.json`.

```sh
python3 ${CLAUDE_SKILL_DIR}/scripts/sitepublish.py --site docs-site --site-url https://owner.github.io/repo/ --profile manual --dry-run
python3 ${CLAUDE_SKILL_DIR}/scripts/sitepublish.py --static --site docs-site --pages docs/manual --meta docs/_meta/manual --site-url https://owner.github.io/repo/
```

| Workflow | Starts on | Steps |
|---|---|---|
| `check.yml` | Each pull request to `main` | doccheck on the pages, the unit tests of the repository, the build, the link check, and `pagecheck.py` |
| `deploy.yml` | A push to `main` | The same checks. Then `configure-pages`, `upload-pages-artifact` with `dist/`, and `deploy-pages` |

- The build stops on a missing file. `build_site.py` gives exit 1 for a missing image, and the step also fails on a "missing image" line in the build log.
- The link check is `sitecheck.py`. A7 checks each internal link and its anchor, so a link to a term of the glossary (a heading `### Term` with its id) must resolve. A43 fails on a root-absolute link outside the base path. A44 fails on an absolute local path.
- The static profile builds with `build_site.py`. So `sitepublish.py --static` also copies the checker scripts into `scripts/` of the site.
- `scaffold.py` also writes `docs.yml`. `check.yml` and `deploy.yml` replace it when the site goes to GitHub Pages. Remove `docs.yml` then, so that the checks do not run two times.
- An existing workflow needs `--force`. Show the diff to the owner first.

In the settings of the repository, the source of GitHub Pages must be "GitHub Actions".

## Branch protection

Protect `main`, so that a change goes through a pull request with the check `docs-check`. This is a setting of the repository: give the command, and run it only after the owner says yes.

```sh
gh api -X PUT repos/<owner>/<repo>/branches/main/protection --input - <<'EOF'
{"required_status_checks": {"strict": true, "contexts": ["docs-check"]}, "enforce_admins": false,
 "required_pull_request_reviews": null, "restrictions": null}
EOF
```

## A site under a sub-path

A project site of GitHub Pages is at `https://owner.github.io/repo/`, under the path `/repo/`. A root-absolute link (`/assets/site.css`) then goes to the root of the host, and the page shows no style. Give the whole site URL to the scaffold and to the build:

- Starlight: `scaffold.py --site-url https://owner.github.io/repo/` writes `base: '/repo/'` in `astro.config.mjs`. The start page and the 404 page get their links under `/repo/`, and `src/docs-html.mjs` puts each root-absolute link of a component under it.
- Static profile: `build_site.py --site-url https://owner.github.io/repo/` puts each root-absolute URL of the HTML, the CSS, the script, and the search index under `/repo/`.

`sitecheck.py` takes the base path from the canonical link of the start page, and A43 checks it. `sitebrowse.py` serves the build under the same path, so its checks open the pages as the host does.

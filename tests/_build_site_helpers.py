"""Shared fixture text of test_build_site.py and test_build_site_plan.py."""
PLAN = """# Plan

## Pages

| path | type | title | section | audience | owner | writer | process | status | old_paths | reader |
|---|---|---|---|---|---|---|---|---|---|---|
| index.md | start | Bordje handleiding | Start | end-user | Docs | doc-manual | | ready | | |
| taken/b-taak.md | how-to | B-taak | Taken | end-user | Docs | doc-howto | | ready | | |
| taken/a-taak.md | how-to | A-taak | Taken | end-user | Docs | doc-howto | | ready | | |
| kinderen/punten.md | how-to | Punten halen | Voor kinderen | end-user | Docs | doc-howto | | ready | | child |
| naslag/statussen.md | reference | Statussen | Naslag | end-user | Docs | doc-reference | | ready | | |
"""

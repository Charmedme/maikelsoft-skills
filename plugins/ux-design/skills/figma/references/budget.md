# Figma MCP call budget

Status on 2026-12-11. Figma can change the limits. Source: the Figma page "Rate limits & access" of the MCP server (https://developers.figma.com/docs/figma-mcp-server/rate-limits-access/), read on 2026-12-11.

| Seat | Starter | Professional | Organization | Enterprise |
|------|---------|--------------|--------------|------------|
| View, Collab | 20 a month | 20 a month | 20 a month | 20 a month |
| Dev, Full | none (Starter users have 20 a month) | 200 a day, 10 a minute | 200 a day, 15 a minute | 600 a day, 20 a minute |

- Education plans have the limits of a Dev or Full seat on Professional.
- The limits count the tools that read: `get_metadata`, `get_design_context`, `get_variable_defs`, `get_screenshot`, and the other read tools.
- The tools that write do not count. The Figma page names `add_code_connect_map`, `create_new_file`, `generate_figma_design`, and `whoami` as examples. `use_figma` and `upload_assets` write too.
- Actions that use Figma AI credits do not count: `generate_image`, `generate_vector_illustration`, and `send_prompt`.
- The remote server accepts only the clients in the Figma MCP Catalog. Claude Code is in the catalog.

## Limit for `figmamap.py count`

| Seat in the `## Design` section | `--limit` |
|-------------------|-----------|
| Dev or Full, Professional or Organization | 180 (keep 20 for the human) |
| Dev or Full, Enterprise | 550 |
| View, Collab, Starter, or unknown | 5, and tell the human that the month has only 20 |

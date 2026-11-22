# Wikis and derived mirrors

## Ownership boundaries

- **Owner repositories** contain canonical source code, contracts, specifications, evidence and publication policies. A wiki page never supersedes them.
- **GitHub Wiki repositories** are independent Git checkouts, often placed alongside their owner and named `<repo>.wiki`. Manually authored `Home`, `_Sidebar`, `_Footer` and historical pages remain owner-controlled.
- **initkoa-docs / docs.initkoa.org** is a separate MkDocs portal. The supplied checkout path is `C:\mycode\HomePage\docs-initkoa-org` (GitHub repository `Rejean-McCormick/initkoa-docs`), not a `.wiki` checkout.
- **Doc Server** reads local wiki checkouts and prepares a derived C0 mirror in its own data workspace. It does not publish to GitHub.

## Discovery and configuration

The supplied central-repository snapshot contains `docs/wiki/README.md` and `scripts/render_target_wiki.py`. Its documented relative convention is `../kOA-Digital-Ecosystem.wiki`. This describes an **expected path**, not a verified checkout on the user's current disk. Other wiki paths are not exhaustively enumerated in that snapshot.

Doc Server looks for sibling `<name>.wiki` checkouts in known vestibules. An operator may explicitly register another eligible local location under the permitted portfolio root. The registration is saved only to `wiki-locations.v1.json` in the Doc Server `--data` directory and never written to an owner repository.

## Reading and export

In **Wikis**, select a repository, inspect the available `.md` pages, and open one with its size and SHA-256. Reads are bounded and reject traversal, symlinks and arbitrary disk paths. A separate, unchecked-by-default export option includes permitted wiki pages under `WIKIS/` with provenance as **derived views**. Missing requested wiki content can produce a `PARTIAL` export. There is no implicit publication.

## C0 mirror preparation

The owner script `kOA_Digital_Ecosystem/scripts/render_target_wiki.py` supplies `--validate`, `--write --output-dir <dir>` and `--check --output-dir <dir>`. After explicit consent, Doc Server may prepare its expected **47 generated pages** under `--data/wikis/c0-generated` — **never** under the wiki checkout or C0 owner repository.

When canonical `docs/target`, `docs/status` or `docs/inventory` sources are missing, generation is refused rather than producing an incomplete mirror. The prepared result is `OFFLINE_INTEGRATION_PREPARED`: no GitHub push, activation, certification or proof promotion.

## Security and related integrations

No automatic `git clone`, `pull`, `push`, remote network access, removal or publishing. Backups, diagnostic directories and private evidence do not become wiki sources. RepoSurveyor profiles are independently generated observations and must be reviewed before sharing. Kristal Framework v11 identity conventions remain optional and nonblocking for historical pages.

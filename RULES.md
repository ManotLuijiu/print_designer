# Rules

## Sensitive client names in artifacts

- Client-identifying words are sensitive. `inpac`, `inpac_pharma`, `aero_care`,
  `aerocare`, `aero-care` and `leping` are such words, and so is every other
  client company name, client app name, client brand or client site name.
- Name every artifact after the generic form or the generic function it
  renders, never after the client that uses it. Use `Thai Purchase VAT` and
  `Input VAT Register`, not a name that carries a client brand.
- The rule covers the record name, the scrubbed file and folder name, the
  label, the fieldname of a field of a DocType, the asset path of a font or a
  logo, the name of a report, a print format, the design of a print format,
  a workspace, a shortcut, a patch, a test, and a wiki page. The scrubbed
  folder name of a print format is derived from the record name, so a client
  name in the record name leaks into the path of the app.
- The same rule applies to everything an agent writes: commit messages, wiki
  pages, harness plans and reports, test fixtures, and every answer in a
  chat. Refer to a client site as `[site]` and to a client company as
  `the client`.
- Data is not a name. A company name printed inside a document, a customer
  name in a report row, or a supplier name in a ledger row is data and stays
  as it is.
- The rule covers the names of the artifacts. A file that holds the words it
  checks for, and a document that describes a rename of a client-named
  record, carry those words on purpose. These files are not a violation:
  - `RULES.md` of the app, which names the words that it forbids.
  - the test that holds the words it checks for, and the check that scans the
    shipped records of the app for a name.
  - a patch that renames a client-named record, and the line of `patches.txt`
    that registers it. The name of such a patch is its description, and
    Frappe skips an executed patch by its module path, so a renamed patch
    would run again on every site.
  - the shipped seed of a master record whose identity is the name of the
    record on the sites. A renamed seed creates a second record instead of
    filling the gap of the old one.
  - the wiki page and the wiki log that describe the rename, and the issue
    tracker that keeps the history of the work.
  - the business data inside a sample document of a print format.
  - the copyright header of a source file of the app. The header names the
    company that holds the license of the app, and it is the same in every
    file of the app. It is a fixed convention of the app and not a name that
    an agent chooses for an artifact.
- Before a commit that adds or renames an artifact, check the changed paths
  and the changed names for a sensitive word. Run the check in the root of the
  app. The command covers the tracked diff and the files that are not tracked
  yet, because a new file is not tracked until it is added, and it leaves the
  deletions out, because a rename shows the old path as a deletion and the
  old path is exactly what the change removes:
  ```bash
  cd frappe-bench/apps/print_designer
  { git diff --name-only --diff-filter=d HEAD; git ls-files --others --exclude-standard; } \
    | sort -u > /tmp/pd_changed_paths
  # 1. the path of an artifact
  grep -iE 'inpac|aero[_-]?care|leping' /tmp/pd_changed_paths || true
  # 2. the name, the label and the fieldname inside a changed file
  grep -vE '^(RULES\.md|print_designer/tests/test_sensitive_names\.py)$' /tmp/pd_changed_paths \
    | xargs -r grep -ilE 'inpac|aero[_-]?care|leping' || true
  ```
  The first command catches a client name in the path of an artifact. The
  second catches a client name inside a changed file. The two files that hold
  the words on purpose are left out of the second command, because they name
  the words that they forbid.
- A client name that is not one of the words above is caught only when it is
  added to the list. When a new client name appears, add it to
  `CLIENT_WORDS` of the test of the app in the same change, so that the scan
  of the source and the check of the commit use one list.
- Every hit of the check is judged and not ignored. A hit in the name of an
  artifact blocks the commit: rename the artifact, or write the reason of the
  exception into this rule. A hit in a file of the exception list above is
  expected.
- An artifact that already carries a sensitive word is a separate job. Do
  not rename it as a side effect of unrelated work. Plan the rename, list
  every reference to the old name, and get the confirmation of the owner of
  the affected site before the rename touches a live site.

## No individual files in the app root

The root folder of `frappe-bench/apps/print_designer/` is reserved for the
canonical files of the app. Do **not** add an individual script, a one-off
fix, a probe or a topic document to the root folder.

```
frappe-bench/apps/print_designer/
├── AGENTS.md          # the project rules
├── CHANGELOG.md
├── CLAUDE.md
├── CLAUDE.local.md
├── GEMINI.md
├── README.md
├── RULES.md           # this file
├── harness/test/      # loose scripts, probes and topic documents
├── print_designer/    # the app package
└── ...
```

### Where a file belongs

| Kind of file                              | Location                    |
| ----------------------------------------- | --------------------------- |
| App code, DocTypes, tests of the app      | `print_designer/`           |
| A one-off script, a probe, a manual fix   | `harness/test/`             |
| A topic document, a plan, an investigation | `harness/test/`             |
| A harness plan, agent or report           | `harness/plans/`, `harness/reports/`, `harness/agents/` |
| The canonical project documents           | the app root                |

### The canonical root files

Only these files may live in the app root:

- `AGENTS.md` - the project rules for the agents.
- `CHANGELOG.md` - the release history.
- `CLAUDE.md` and `CLAUDE.local.md` - the agent instructions.
- `GEMINI.md` - the agent instructions.
- `README.md` - the app documentation.
- `RULES.md` - this file.

Everything else is a candidate for `harness/test/`.

### Why

A flat root folder with dozens of loose files hides the files that matter and
makes the app look like a script collection instead of a Frappe app. The
harness directory keeps the throwaway work together, out of the way of the
package and of the tests.

### Moving a file

Use `git mv` so that the history of the file is kept:

```bash
git mv some_script.py harness/test/some_script.py
```

A moved script must not import from a module that the app removed. Check the
current API before it is moved, and update the imports in the same change.

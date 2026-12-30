<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CIRCUIT-TECHNOLOGY — changelog fragments
-->

# Changelog fragments

A change that a user can notice adds one file here, `<topic>.<type>.md`. The topic is in lower case, with hyphens; the
type is `added`, `changed`, `fixed`, `removed` or `security`. The file starts with the header of this page, under its
own last line, and then holds only the text of the entry. An entry that describes a tool does not name its version: the
receipts hold it, and it moves before the release.

`make changelog VERSION=X.Y.Z` compiles the entries into `CHANGELOG.md` when a release is prepared, and removes the files.

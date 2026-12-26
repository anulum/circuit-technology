<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
CIRCUIT-TECHNOLOGY — changelog fragment
-->

Vale 3.33.2 fixes GHSA-2rjx-pr55-38x5: `vale sync` could write into the `.git` folder of a repository with hostile settings. The checks here never run that command.

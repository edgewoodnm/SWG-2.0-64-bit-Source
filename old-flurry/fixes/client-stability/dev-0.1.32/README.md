# Dev QA 0.1.32 client updates

**Experimental.** These optional modules target the same Windows x64 source revision as the earlier [client stability kit](../). Review the individual instructions and dependencies before building.

| Module | Purpose | Client dependency |
| --- | --- | --- |
| [Macro shortcuts](dump/) | Route bare `/dump` and `/dumpp` through native paused-command cancellation | clientUserInterface |
| [Toolbar session reset](toolbar/) | Restore input after soft logout and avoid carrying actions across characters | clientGame and swgClientUserInterface |
| [HoloNet panel](panel/) | Offer a searchable reference panel while retaining typed chat searches | Earlier [waypoint lookup](../holonet/) and a linked Windows panel |

The changes are separate from older profiles. They can be tested independently. Review the earlier profile guidance where files overlap. No server or launcher changes are needed for these examples.

The public source uses synthetic entries and excludes real game data, diagnostics, custom server behavior, artwork, builds, launcher files and deployment tooling. A fixture pass verifies the code paths it exercises. Actual gameplay still needs a separate test in a compatible environment.

Final (Malakai) developed the upstream client. Old Flurry contributed the updates and test fixtures here. The Old Flurry credit and noncommercial terms cover its own contributions only.

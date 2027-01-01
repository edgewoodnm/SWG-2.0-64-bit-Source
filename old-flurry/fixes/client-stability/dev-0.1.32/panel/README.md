# Searchable HoloNet window

This optional Windows module opens a native reader when the player types `/holonet` without search terms. A query such as `/holonet demo north` keeps the earlier chat search. If the window fails to open, the hook falls back to the chat help. This sample uses fictional content. No website, game data or art is included.

## Build the sample

Use an x64 Visual Studio developer prompt with the Windows SDK and Python 3.10 or later. Keep the directory structure so `attach.py` can use the [earlier waypoint module](../../holonet/). Use the pinned local client revision `0dc21e65c213a429628aaf3d51f2a6625c108737`. Drop `--git` to check source files on disk. In the first three commands supply your own JPEG and two different unused output directories.

```text
python -I -B test_panel.py PATH_TO_CLIENT --git --banner PATH_TO_JPEG
python -I -B attach.py PATH_TO_CLIENT --git --out NEW_SOURCE_OVERLAY
python -I -B examples.py PATH_TO_JPEG NEW_RESOURCES
```

From the new resources folder, compile the sample data and window. Use the actual module path in the compiler command.

```text
rc /nologo /fo panel.res panel.rc
cl /nologo /c /std:c++17 /EHsc /O2 /MT /utf-8 /W4 /permissive- /DNOMINMAX /DUNICODE /D_UNICODE /FoHoloPanel.obj PATH_TO_MODULE\HoloPanel.cpp
```

The exported overlay includes the earlier local command with the new panel hook and synthetic chat rows. Review and merge it into a clean build copy. Rebuild swgClientUserInterface and link the new object and resource into the **client executable**. Include user32, kernel32, gdi32 and ole32 along with the libraries requested by the source. Verify the resource IDs do not collide in your executable. The reader loads from the current executable. A separate library containing only the resources will not supply them.

## Supply your own records

Resource 27401 is UTF-8 text without a byte-order mark, one record per LF-separated line. Each record contains eight tab-separated fields in this order.

| Field | Purpose |
| --- | --- |
| Title | Result and detail heading |
| Category | Result subtitle |
| Tabs | Comma-separated tab names as defined in the reader |
| World | Optional map identifier |
| Waypoint | Optional single reviewed waypoint line |
| Guide path | Optional relative guide fragment |
| Keywords | Search synonyms |
| Body | Detail text, with vertical tabs for line breaks and `## ` for headings |

Resource 27402 is the supplied JPEG. Use plain text, correct UTF-8 and a small, trusted banner. Keep the library below 32 MiB. The sample uses inert link targets and an imaginary map. Configure the approved guide host and your own map names before enabling real links or waypoints. Publish only content you have permission to distribute.

Verify the empty query, tab changes, search, selection, clearing, back navigation, close and reopen, and copy feedback in game. Confirm the copy action only places text on the clipboard and a regular chat query still works. The fixture does not test UI focus or clipboard integration.

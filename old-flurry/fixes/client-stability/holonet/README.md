# Local HoloNet waypoint search

**Experimental · Dev QA 0.1.31 · Windows x64.** Players type `/holonet` in chat and get help, destination names, waypoint commands and guide links. This public example has four fictional stops on the imaginary planet `sample`. The links use `example.invalid`. The command reads an embedded list and prints text locally. Players enter a returned `/waypoint` line themselves to make a waypoint on a real map.

Try `/holonet demo south`, `/holonet tower observation` and `/holonet demo`. Each search word must match somewhere in the search terms or waypoint. The lookup ignores case for ASCII letters, removes apostrophes and treats punctuation as spaces. Results follow table order. When more than three match, the first three appear with a suggestion to refine the search. Try a missing word and a query longer than 80 bytes after conversion to narrow text. Neither message should echo the query.

## Run the checks

Use Python 3.10 or later and the local client source at revision `0dc21e65c213a429628aaf3d51f2a6625c108737`. Run these from this directory with a path to that checkout. Use an empty output location outside the source and module. Omit `--git` to read the checked-out parser from disk instead of local Git objects.

```text
python -I -B test_holonet.py PATH_TO_CLIENT --git
python -I -B holonet.py PATH_TO_CLIENT --git --out PATH_TO_NEW_DIRECTORY
```

The script checks the input and result hashes after normalizing line endings. A different parser or an existing destination stops the export. Without `--out` it checks the parser in memory. Keep the generated overlay private because it includes upstream code.

Build the standalone lookup test in a separate scratch directory with a C++14 compiler, assertions enabled and the public sample rows unchanged. For example, from an x64 developer prompt in that scratch directory, run the following.

```text
cl /nologo /std:c++14 /W4 /WX /EHsc PATH_TO_MODULE\check.cpp /Fe:lookup.exe
lookup.exe
```

## Integrate your own list

1. Review the exported `SwgCuiCommandParserDefault.cpp` changes and its sibling files `HolonetGuide.h` and `HolonetRows.inc`. Merge them into your own clean build tree under the same relative paths. The patch is independent of the other [client profiles](../).
2. In your build copy, replace the example rows, guide URL, help examples and branding. Each row contains a display name, searchable keywords, a complete waypoint line and a guide fragment. Repeat the searchable name in the keywords. Use short, trusted ASCII strings with valid map names, coordinates and a plain label. Check any optional altitude. Avoid markup, control characters and command separators. Verify each guide fragment and waypoint against your own world.
3. Rebuild swgClientUserInterface and link your x64 client with its normal native dependencies. Verify help, matching, result limits, manually entered waypoints and unrelated chat commands in a test environment. A standalone test cannot confirm in-game behavior.

No server or launcher change, live service, API key or network fetch is required for lookup. The public kit omits the production destinations, private diagnostics, upstream files, build outputs and game data. Final (Malakai) developed the upstream client. Old Flurry contributed this lookup and tests. Old Flurry credit and noncommercial terms apply only to its original contributions.

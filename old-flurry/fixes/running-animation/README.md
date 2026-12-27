# Ground running at high frame rates

Malakai (Final) supplied the animation fix. Old Flurry ported it to the Windows x64 client for release 0.1.14 and added the regression harness. Upstream terms continue to apply to the original code and Final's contribution. Old Flurry's credit and noncommercial terms apply only to Old Flurry's original work.

The old loop waited for at least 5 ms of remaining time before it could start the next cycle. Above 200 FPS a whole frame can be shorter than this, leaving a moving character frozen in one pose. The changed condition accepts any positive remainder. The existing update limit stays in place.

## Check and apply

Start with a clean checkout of the [client bundle](../../../client/) at `0dc21e65c213a429628aaf3d51f2a6625c108737` on branch `swg2-x64`. Use Git, Python 3.10 or later and an x64 Visual Studio developer prompt. From the client checkout containing `src/`, replace `PATH_TO_FIX` below with this folder's absolute path.

```text
python -B "PATH_TO_FIX/test_track.py" .
git apply --check "PATH_TO_FIX/run-freeze.patch"
git apply "PATH_TO_FIX/run-freeze.patch"
```

The harness checks three original source files, applies the patch in a temporary directory, compiles the relevant animation methods and compares playback before and after the change. It covers fixed frame rates from 60 through 360 FPS and varying frame times. It leaves the checkout unchanged. If Git reports a mismatch, check for a preexisting fix or changed line endings before proceeding.

Rebuild clientSkeletalAnimation and relink the client. Test running, stopping and restarting on foot above and below 200 FPS. For ship or camera movement, see the separate [manual flight changes](../client-stability/).

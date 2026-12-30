"""Compile and run the Windows input replay in an x64 Visual Studio developer shell."""
from pathlib import Path
import subprocess
import tempfile

if __name__ == '__main__':
    here = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix='controller-check-') as directory:
        subprocess.run(['cl', '/nologo', '/std:c++14', '/EHsc', '/O2', '/MT', '/W4', '/WX',
                        str(here / 'controller_test.cpp'), '/Fe:replay.exe', '/link',
                        'dinput8.lib', 'dxguid.lib', 'user32.lib'], cwd=directory, check=True)
        subprocess.run([str(Path(directory) / 'replay.exe')], cwd=directory, check=True, timeout=20)


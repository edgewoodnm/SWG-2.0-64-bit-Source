"""Insert reviewed client fragments into a synthetic Windows input fixture."""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def part(text, start, stop):
    if text.count(start) != 1:
        raise ValueError('Expected one ' + start.strip())
    a = text.index(start)
    return text[a:text.index(stop, a)]


def definition(text, signature):
    return part(text, signature + '\n{', '\n}\n') + '\n}\n'


def build_fixture(sources, *, device_stubs=""):
    """Exercise the patched C++ handlers from the verified overlay."""
    os, graphics, di = (sources[x].replace('\r\n', '\n') for x in ('Os.cpp', 'Graphics.cpp', 'DirectInput.cpp'))
    pieces = {
        'FOCUS_STATE': part(os, '\tbool gameInForeground()\n', '\tint const                                     ms_hotKeyId')
        + definition(os, 'bool Os::isFocused()'),
        'MOVE_COMMAND': part(os, '\t\t\t\tcase SC_MOVE:\n', '\t\t\t\tdefault:'),
        'WINDOW_EVENTS': part(os, '\t\tcase WM_EXITSIZEMOVE:\n', '\t\tcase WM_NCMOUSEMOVE:')
        + part(os, '\t\tcase WM_ACTIVATE:\n', '\t\tcase WM_DISPLAYCHANGE:'),
        'CURSOR': part(graphics, 'namespace GraphicsCursorNamespace\n{', '\n#endif\n')
        + '\n' + definition(graphics, 'void Graphics::setSystemMouseCursorPosition(int x, int y)')
        + definition(graphics, 'void Graphics::moveSystemMouseCursorBy(int const dx, int const dy)')
        + definition(graphics, 'void GraphicsNamespace::constrainMouseCursor()'),
        'DEVICES': device_stubs + part(di, '\tbool canReadGameInput()\n', '\tHWND                              ms_window;')
        + ''.join(definition(di, signature) for signature in (
            'int Device::getRemainingEventCount()', 'inline uint32 Device::getNextEventSequenceNumber()',
            'bool Device::update()', 'void Device::unacquire()', 'void KeyboardDevice::unacquire()',
            'void KeyboardDevice::submitEvent()', 'void DirectInput::unacquireAllDevices()',
            'void DirectInput::update()', 'void DirectInputNamespace::swgX64DrainRawMouse()',
            'void DirectInputNamespace::swgX64RawInputMessage(LPARAM lParam)'))
    }
    if di.count('drainRawInput(ms_suspended || !canReadGameInput());') != 2:
        raise ValueError('Check both buffered mouse paths')
    if 'virtual void unacquire();' not in part(di, 'class KeyboardDevice: public Device', 'class MouseDevice: public Device'):
        raise ValueError('Missing keyboard unacquire override')
    source = (HERE / 'focus_fixture.cpp').read_text('ascii')
    for label, code in pieces.items():
        marker = '/* ' + label + ' */'
        if source.count(marker) != 1:
            raise ValueError('Missing fixture insertion point ' + label)
        source = source.replace(marker, code)
    return source

void KeyboardDevice::unacquire()
{
	// Alt-up may go to another application. Enter alone must never toggle the display.
	m_mayHaveAltEnter = false;
	m_mayHaveMenuTap = false;
	Device::unacquire();
}

	// A queued notification can trail the foreground change by a frame.
	bool gameInForeground()
	{
		return ms_window && GetForegroundWindow() == ms_window && !IsIconic(ms_window);
	}

	void updateGameFocus(bool active)
	{
		bool const focused = active && gameInForeground();
		if (focused == ms_focused)
			return;
		ms_focused = focused;
		ms_wasFocusLost = true;
		ms_mouseMoveInClient = focused;
		if (focused)
		{

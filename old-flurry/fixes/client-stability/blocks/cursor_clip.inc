	// Only the foreground game may change the desktop-wide cursor clip.
	if (ms_engineOwnsWindow && !Os::isFocused())
		return;

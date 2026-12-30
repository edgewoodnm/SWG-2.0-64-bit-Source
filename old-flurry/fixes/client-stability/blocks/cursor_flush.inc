		// A quick switch away and back can finish in the same message pump.
		if (Os::wasFocusLost())
		{
			ms_cursorPending = ms_cursorMovePending = ms_cursorApplied = false;
			ms_cursorMoveX = ms_cursorMoveY = 0;
			return;
		}

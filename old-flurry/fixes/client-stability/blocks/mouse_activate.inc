			// Windows has not yet decided whether this click activates the game.
			if (hwnd == ms_window && LOWORD(lParam) == HTCAPTION)
				ms_clickToMove = true;

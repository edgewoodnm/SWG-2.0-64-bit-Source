				// The high word indicates minimization, including on WA_INACTIVE.
				bool const activating = LOWORD(wParam) != WA_INACTIVE && !HIWORD(wParam);
				if (activating)
					ms_clickToMove = false;
				updateGameFocus(activating);
				// DefWindowProc sets keyboard focus on activation. Ignore a stale
				// activation when another window already owns the foreground.
				if (activating && !ms_focused && GetForegroundWindow())
					return 0;

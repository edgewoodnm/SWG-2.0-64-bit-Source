		case WM_SETFOCUS:
		case WM_KILLFOCUS:
			if (hwnd == ms_window)
				updateGameFocus(uMsg == WM_SETFOCUS);
			break;

#ifndef OLD_FLURRY_SESSION_LOG_H
#define OLD_FLURRY_SESSION_LOG_H

// Windows client only. All translation units share this inline function's
// zero-initialized storage, including in builds with /Zc:threadSafeInit-.
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <wchar.h>

namespace OfSessionLog
{
    enum Kind { Netstats, Watchdog, Actions, Count };
    static DWORD const maxBytes = 8u * 1024u * 1024u;

    namespace Detail
    {
        struct Stream
        {
            wchar_t path[MAX_PATH];
            CRITICAL_SECTION lock;
            HANDLE file;
            DWORD used;
        };

        struct Session
        {
            volatile LONG state;
            Stream streams[Count];
        };

        inline bool prepare(Session & session)
        {
            FILETIME started, exited, kernel, user;
            SYSTEMTIME utc;
            if (!GetProcessTimes(GetCurrentProcess(), &started, &exited, &kernel, &user)
                || !FileTimeToSystemTime(&started, &utc))
                return false;

            wchar_t directory[MAX_PATH];
            DWORD const len = GetModuleFileNameW(NULL, directory, MAX_PATH);
            if (!len || len >= MAX_PATH)
                return false;
            wchar_t * const slash = wcsrchr(directory, L'\\');
            if (!slash)
                return false;
            slash[1] = 0;

            // PID reuse within the same second or a restored log must never
            // mix sessions. Use a single alternate stem for the entire set.
            wchar_t const * const names[Count] = {L"netstats", L"watchdog", L"actions"};
            for (unsigned retry = 0; retry < 16; ++retry)
            {
                wchar_t extra[8] = {};
                if (retry)
                    _snwprintf_s(extra, 8, _TRUNCATE, L"-%u", retry);
                bool available = true;
                for (int i = 0; i < Count; ++i)
                {
                    wchar_t * const path = session.streams[i].path;
                    if (_snwprintf_s(path, MAX_PATH, _TRUNCATE,
                        L"%lsSwgClient_x64_%04u%02u%02u-%02u%02u%02u-%lu%ls_%ls.log",
                        directory, unsigned(utc.wYear), unsigned(utc.wMonth), unsigned(utc.wDay),
                        unsigned(utc.wHour), unsigned(utc.wMinute), unsigned(utc.wSecond),
                        GetCurrentProcessId(), extra, names[i]) < 0)
                        return false;
                    if (GetFileAttributesW(path) != INVALID_FILE_ATTRIBUTES)
                    {
                        available = false;
                        break;
                    }
                    if (GetLastError() != ERROR_FILE_NOT_FOUND)
                        return false;
                }
                if (!available)
                    continue;
                for (int i = 0; i < Count; ++i)
                {
                    if (!InitializeCriticalSectionAndSpinCount(&session.streams[i].lock, 0))
                    {
                        while (i > 0)
                            DeleteCriticalSection(&session.streams[--i].lock);
                        return false;
                    }
                }
                return true;
            }
            return false;
        }

        inline Session * get()
        {
            static Session session = {};
            LONG state = InterlockedCompareExchange(&session.state, 1, 0);
            if (state == 0)
            {
                state = prepare(session) ? 2 : -1;
                InterlockedExchange(&session.state, state);
            }
            // Only first-use contention can take this branch. Never wait
            // indefinitely for another thread to finish creating paths.
            for (int n = 0; state == 1 && n < 50; ++n)
            {
                Sleep(1);
                state = InterlockedCompareExchange(&session.state, 1, 1);
            }
            return state == 2 ? &session : NULL;
        }

        inline void append(Stream & stream, char const * text)
        {
            if (stream.file == INVALID_HANDLE_VALUE)
                return;
            char line[2048];
            size_t const n = strnlen(text, sizeof(line) - 1);
            if (!n || n > sizeof(line) - 2)
                return;
            memcpy(line, text, n);
            line[n] = '\r';
            line[n + 1] = '\n';
            DWORD const length = static_cast<DWORD>(n + 2);

            // One writer handle per stream for the process lifetime. Never
            // reopen by name, truncate, rotate or delete any earlier file.
            if (!stream.file)
                stream.file = CreateFileW(stream.path, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                    CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
            if (stream.file == INVALID_HANDLE_VALUE)
                return;
            DWORD written = 0;
            if (length > maxBytes - stream.used ||
                !WriteFile(stream.file, line, length, &written, NULL) || written != length)
            {
                CloseHandle(stream.file);
                stream.file = INVALID_HANDLE_VALUE;
                return;
            }
            stream.used += written;
        }
    }

    // The caller supplies a preformatted line of at most 2046 bytes. Keep
    // watchdog and game-thread writes independent, even during shutdown.
    inline void write(Kind kind, char const * text)
    {
        if (kind < Netstats || kind >= Count || !text)
            return;
        DWORD const previous = GetLastError();
        Detail::Session * const session = Detail::get();
        if (session)
        {
            Detail::Stream & stream = session->streams[kind];
            EnterCriticalSection(&stream.lock);
            Detail::append(stream, text);
            LeaveCriticalSection(&stream.lock);
        }
        SetLastError(previous);
    }
}

#endif


#include <windows.h>
namespace
{
    // One LocalMachineOptionManager per process. Its registrations are append-only.
    OptionManager const *s_machineOwner = nullptr;
    typedef std::vector<std::string> MachineValues;
    MachineValues *s_machineValues = nullptr;

    template<class Entry> std::string machineValue(Entry const &o)
    {
        switch (o.getType())
        {
        case Entry::T_bool: return *o.m_bool ? "1" : "0";
        case Entry::T_int: return std::string(reinterpret_cast<char const *>(o.m_int), sizeof(*o.m_int));
        case Entry::T_float: return std::string(reinterpret_cast<char const *>(o.m_float), sizeof(*o.m_float));
        case Entry::T_stdString: return *o.m_stdString;
        case Entry::T_unicodeString:
            return std::string(reinterpret_cast<char const *>(o.m_unicodeString->c_str()),
                               o.m_unicodeString->size() * sizeof(*o.m_unicodeString->c_str()));
        }
        return std::string();
    }

    // Serialize only the short read/merge/replace transaction within this install.
    struct MachineWrite
    {
        HANDLE lock;
        MachineWrite() : lock(INVALID_HANDLE_VALUE)
        {
            for (unsigned i=0; i<50; ++i)
            {
                lock=CreateFileA("local_machine_options.iff.lock", GENERIC_WRITE, 0, nullptr,
                                 OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
                if (lock != INVALID_HANDLE_VALUE || GetLastError() != ERROR_SHARING_VIOLATION)
                    break;
                Sleep(2);
            }
        }
        ~MachineWrite() { if (lock != INVALID_HANDLE_VALUE) CloseHandle(lock); }
    };

    // Iff reads from the virtual search path. Only merge a file that matches
    // the physical target, including on installs with loose overrides.
    bool machineDiskMatches(char const *path, void const *data, int size)
    {
        HANDLE const file=CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, nullptr,
                                      OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
        if (file==INVALID_HANDLE_VALUE)
            return false;
        LARGE_INTEGER length={};
        bool matches=GetFileSizeEx(file,&length) && length.QuadPart==size;
        char block[4096];
        for (int i=0; matches && i<size;)
        {
            DWORD const need=static_cast<DWORD>(size-i>4096 ? 4096 : size-i);
            DWORD count=0;
            matches=ReadFile(file,block,need,&count,nullptr) && count==need &&
                    !memcmp(block,static_cast<char const *>(data)+i,need);
            i+=static_cast<int>(need);
        }
        CloseHandle(file);
        return matches;
    }

    // Never mutate running options or mark externally changed values as our edits.
    template<class Entries> bool mergeMachine(Entries const &local, Entries &disk,
                                              MachineValues const &before, MachineValues &current)
    {
        bool dirty=false;
        for (auto const &o : local)
        {
            current.push_back(machineValue(o));
            auto const found=std::find_if(disk.begin(), disk.end(), [&](auto const &d)
            {
                return o.getType()==d.getType() && o.m_version==d.m_version &&
                       !strcmp(o.m_section, d.m_section) && !strcmp(o.m_name, d.m_name);
            });
            if (found==disk.end())
            {
                disk.push_back(o);
                dirty=true;
            }
            else if (before[current.size()-1]!=current.back())
            {
                *found=o;
                dirty=true;
            }
        }
        return dirty;
    }

    template<class Load, class Save> bool updateMachine(char const *path, Load load, Save save)
    {
        MachineWrite guard;
        if (guard.lock == INVALID_HANDLE_VALUE)
            return false;
        DWORD const attr=GetFileAttributesA(path);
        if (attr==INVALID_FILE_ATTRIBUTES)
        {
            if (GetLastError()!=ERROR_FILE_NOT_FOUND)
                return false;
        }
        else if ((attr & (FILE_ATTRIBUTE_READONLY | FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT))
                 || !load())
            return false;

        char tmp[MAX_PATH];
        if (!GetTempFileNameA(".", "ofp", 0, tmp))
            return false;
        if (save(tmp) && MoveFileExA(tmp, path, MOVEFILE_REPLACE_EXISTING))
            return true;
        DeleteFileA(tmp);
        return false;
    }
}

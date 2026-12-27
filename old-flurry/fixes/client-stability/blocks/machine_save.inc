
    if (s_machineOwner == this && !strcmp(fileName, "local_machine_options.iff"))
    {
        if (s_machineValues->size()!=m_registeredOptionList->size() || m_registeredOptionList->empty())
            return;
        OptionManager latest;
        MachineValues current;
        auto readLatest=[&]() -> bool
        {
            Iff disk;
            if (!Iff::isValid(fileName) || !disk.open(fileName,true) || disk.getRawDataSize()<24)
                return false;
            auto const data=disk.getRawData();
            // Native loader ignores 0000/0001, migrates 0002 and reads 0003.
            // Leave unknown formats intact rather than treating them as blank.
            if (memcmp(data,"FORM",4) || memcmp(data+8,"OPTNFORM",8) ||
                memcmp(data+20,"000",3) || data[23]<'0' || data[23]>'3' ||
                !machineDiskMatches(fileName,data,disk.getRawDataSize()))
                return false;
            latest.load(disk);
            return true;
        };
        auto writeMerged=[&](char const *tmp) -> bool
        {
            // Disk values live in latest through serialization. Registered pointers
            // are non-owning, just as in the normal option manager.
            auto &entries=*latest.m_registeredOptionList;
            entries=*latest.m_savedOptionList;
            if (!mergeMachine(*m_registeredOptionList, entries, *s_machineValues, current))
                return false;
            Iff output(1024);
            latest.save(output);
            return output.write(tmp,true);
        };
        if (updateMachine(fileName, readLatest, writeMerged))
            s_machineValues->swap(current);
        return;
    }

	// Retain the legacy machine fallback independently of the active pilot.
	static float machineSpaceCameraElasticity;
	machineSpaceCameraElasticity = ms_spaceCameraElasticity;
	LocalMachineOptionManager::registerOption(machineSpaceCameraElasticity, KeyName, "spaceCameraElasticity");
	ms_spaceCameraElasticity = machineSpaceCameraElasticity;

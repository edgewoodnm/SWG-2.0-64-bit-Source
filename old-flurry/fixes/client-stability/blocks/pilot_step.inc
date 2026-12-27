		// Only compensate the normal, manually piloted space motion step.
        bool const localSpaceFlight = Game::isSpace() && groundScene &&
            groundScene->getCurrentView() == GroundScene::CI_cockpit && !m_lockInputState &&
            !m_autopilotEngaged && owner->isInWorldCell() && Game::getConstPlayerPilotedShip() == owner &&
            playerCreature && !playerCreature->getState(States::Frozen);
        float const motionTime = pilotMotionStep(elapsedTime, AlterScheduler::getTimeSinceLastFrame(), localSpaceFlight);

// Ramayana — The Divine Journey
// Primary module implementation (uncompiled on headless Linux devbox; UE 5.4+/5.5-5.8).

#include "Ramayana.h"
#include "Modules/ModuleManager.h"

DEFINE_LOG_CATEGORY(LogRamayana);
DEFINE_LOG_CATEGORY(LogRamayanaCombat);
DEFINE_LOG_CATEGORY(LogRamayanaAI);
DEFINE_LOG_CATEGORY(LogRamayanaQuest);
DEFINE_LOG_CATEGORY(LogRamayanaSave);
DEFINE_LOG_CATEGORY(LogRamayanaLoc);

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, Ramayana, "Ramayana");

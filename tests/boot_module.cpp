// Compile with -pthread -ffunction-sections -fdata-sections -Wl,--gc-sections.
#define NBTPM_HMI_AGENT_START_HPP
namespace npmagent {
static unsigned calls;
bool startEnabledAgent(){
#ifdef TEST_LATE_VOLUME
    return ++calls==2;
#else
    return ++calls==1;
#endif
}
}
#include "../hmi/agent_entry.cpp"
int main(){
#ifdef TEST_LATE_VOLUME
    if(!waiting)return 1;
    pthread_join(worker,0);
    waiting=false;
    return npmagent::calls==2 && launched?0:1;
#else
    return npmagent::calls==1 && launched && !waiting?0:1;
#endif
}

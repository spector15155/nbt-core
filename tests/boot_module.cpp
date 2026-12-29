#define NBTPM_HMI_AGENT_START_HPP
namespace npmagent { static unsigned calls; bool startEnabledAgent(){++calls;return true;} }
#include "../hmi/agent_entry.cpp"
int main(){return npmagent::calls==1 && launched?0:1;}

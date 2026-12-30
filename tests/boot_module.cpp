// Compile with -pthread -ffunction-sections -fdata-sections -Wl,--gc-sections.
#define NBTPM_HMI_AGENT_START_HPP
namespace npmagent {
static unsigned calls;
bool running(){return false;}
bool stopAgent(){return true;}
bool startEnabledAgent(bool manual=false){
    if(manual)return false;
#ifdef TEST_LATE_VOLUME
    return ++calls==2;
#else
    return ++calls==1;
#endif
}
}
#include "../hmi/agent_entry.cpp"
// Host stand-in for the HMI object and the callbacks used by Core.
namespace bmw {
class IDispatcher {};
class Bundle {};
static void* table[36];
static unsigned handlers;
static void dispose(void* object){delete static_cast<PluginApp*>(object);}
template<class T> BasicString<T>::BasicString(const T* p):data(const_cast<T*>(p)){}
template<class T> BasicString<T>::~BasicString(){}
PluginApp::PluginApp(IDispatcher&,BasicString<char>,unsigned,unsigned,RHMIInterfaceVersion,const Bundle&,const Bundle&){
    table[3]=reinterpret_cast<void*>(&dispose);
    *reinterpret_cast<void***>(this)=table+2;
}
bool PluginApp::onInit(){return true;}
void PluginApp::addHandler(unsigned id,const ActionDelegate& d){if((id==130 || id==131) && d.object==this)++handlers;}
void PluginApp::addHandler(unsigned id,unsigned event,const ActionDelegate& d){
    if(id==10 && event==1 && d.object==this)++handlers;
}
void Parcel::readBool(bool& v)const{v=true;}
TextID::TextID(unsigned v):id(v),type(0){}
void PluginApp::updateModel(unsigned,const TextID&){}
void PluginApp::post(Runnable*,unsigned){}
}
int main(){
    if(npmagent::calls)return 1;
    bmw::IDispatcher dispatcher;bmw::Bundle params;
    bmw::PluginApp* app=pluginAppInfo.create(dispatcher,"NpmManagerAgent",params,params);
    if(!app || !waiting || pluginAppInfo.create(dispatcher,"duplicate",params,params))return 2;
    void** vt=*reinterpret_cast<void***>(app);
    if(!reinterpret_cast<bool(*)(bmw::PluginApp*)>(vt[22])(app) || bmw::handlers!=3)return 3;
    pthread_join(worker,0);
    waiting=false;
    pluginAppInfo.release(app);
    if(active)return 4;
#ifdef TEST_LATE_VOLUME
    return npmagent::calls==2?0:5;
#else
    return npmagent::calls==1?0:6;
#endif
}

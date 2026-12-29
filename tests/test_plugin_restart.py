"""Exercise duplicate plugin registration recovery with fake DSI functions; never load vendor libraries."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
DRIVER=r'''
#define NBTPM_PLUGIN_CONTROL
#define main diagnostic_entry_not_called
#include "manual_discovery.cpp"
#undef main
#include <assert.h>
#include <string.h>
#include <sys/mman.h>
unsigned requests=0,sends=0,notes=0,requested=0;bool corrupt=false;
bool permit=true;unsigned permissionChecks=0;
bool fakePermission(){++permissionChecks;return permit;}
void fakeConstruct(void* s,void*,void*,int,unsigned,unsigned,unsigned id,const void*,const void*,int sequence){
    assert((id==0xf && sequence==registrationSequence) || (id==0x10 && sequence==registrationSequence) ||
           (id==2 && sequence==loadSequence));
    requested=id;++requests;memset(s,0,0x200);
}
void fakeWrite(void* s,const void* p,unsigned n){
    if(requested==2){
        std::vector<uint8_t> expected=npm::manual::pluginQuery(17,8227,8285,1,"NpmDemo",sends==1);
        assert(n==expected.size() && !memcmp(p,&expected[0],n));
    }
    uint32_t length=n+(corrupt?1:0);memcpy(static_cast<char*>(s)+8,&length,4);
}
int fakeSend(void*,int){++sends;fprintf(stderr,"FAKE_DSI_REQUEST=%u\n",requested);return 0;}
void fakeDestroy(void*){}
void fakeNotify(void*,unsigned id){assert(id==0x80000001U);++notes;}
void put32(unsigned char* p,uint32_t value){for(unsigned i=0;i<4;++i)p[i]=uint8_t(value>>(8*i));}
void install(){
    static uint64_t client[0x200/8];memset(client,0,sizeof(client));clientObject=client;
    int fd=17;memcpy(static_cast<char*>(clientObject)+0x140,&fd,4);
    output.construct=fakeConstruct;output.write=fakeWrite;output.send=fakeSend;output.destroy=fakeDestroy;
    api.notify=fakeNotify;
    controlName="NpmDemo";
}
void* lowMap(){
    int flags=MAP_PRIVATE|MAP_ANONYMOUS;
#ifdef MAP_32BIT
    flags|=MAP_32BIT;
#endif
    void* memory=mmap(reinterpret_cast<void*>(uintptr_t(0x10000000)),4096,PROT_READ|PROT_WRITE,flags,-1,0);
    assert(memory!=MAP_FAILED && uintptr_t(memory)<=0xffffffffU);
    return memory;
}
int main(int argc,char** argv){
    install();
    assert(argc==2);
    void* memory=lowMap();
    unsigned char* payload=static_cast<unsigned char*>(memory);
    if(!strcmp(argv[1],"not-ready")){
        attached=subscribed=gotDevice=gotComm=gotRegistry=true;comm=0;
        targets.push_back(npm::manual::Target(8227,1));
        unsigned char object[0x54]={0};
        put32(object+4,16);put32(object+8,4);put32(object+16,uint32_t(uintptr_t(payload)));
        put32(object+0x44,0x202);put32(object+0x48,0xc0000000U);
        data(clientObject,object);assert(false);
    }
    put32(payload,17);payload[4]=0x5d;payload[5]=0x20;
    attached=subscribed=gotDevice=gotComm=gotRegistry=true;comm=1;
    targets.push_back(npm::manual::Target(8227,1));
    registrationSent=true;registrationSendRc=0;
    unsigned char object[0x54]={0};
    put32(object+4,128);put32(object+8,6);put32(object+16,uint32_t(uintptr_t(memory)));
    put32(object+0x44,0x200);put32(object+0x48,0x80000000U);put32(object+0x4c,registrationSequence);
    data(clientObject,object);
    assert(notes==1 && loadSubmitted && loadSendRc==0 && sends==1);
    memset(payload,0,40);
    payload[12]=0x5d;payload[13]=0x20;payload[14]=0x23;payload[15]=0x20;
    payload[16]=0xcf;payload[17]=1;payload[18]=0x32;payload[19]=0x0c;payload[20]=0x0d;
    payload[28]=3;payload[32]=0x4e;payload[33]=0x50;

    memset(object,0,0x54);
    put32(object+4,128);put32(object+8,36);put32(object+16,uint32_t(uintptr_t(memory)));
    put32(object+0x44,0x200);put32(object+0x48,0x80000001U);
    payload[20]=9;payload[28]=4;payload[34]=1;payload[35]=0;
    if(!strcmp(argv[1],"other"))payload[35]=2;
    data(clientObject,object);assert(sends==2 && controlUnload);
    payload[18]=0x33;payload[33]=0x55;payload[20]=13;payload[28]=3;payload[34]=0;put32(object+8,35);
    if(!strcmp(argv[1],"refused"))payload[34]=1;
    data(clientObject,object);assert(sends==3 && !controlUnload);
    payload[18]=0x32;payload[33]=0x50;
    if(!strcmp(argv[1],"duplicate")){payload[20]=9;payload[28]=4;payload[34]=1;put32(object+8,36);}
    data(clientObject,object);assert(false);
}
'''

class PluginRestartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temp.cleanup)
        folder=Path(cls.temp.name);source=folder/'driver.cpp';source.write_text(DRIVER)
        cls.binary=folder/'driver'
        subprocess.run(['g++','-std=c++98','-Wall','-Wextra','-Werror','-Wno-deprecated-declarations',
                        '-I',str(ROOT/'src'),str(source),'-lcrypto','-lpthread','-ldl','-o',str(cls.binary)],check=True)


    def test_restart(self):
        for mode, count, status in [("ok",3,"complete"),("refused",2,"load_refused"),("duplicate",3,"load_error"),("other",1,"load_error")]:
            result=subprocess.run([str(self.binary),mode],capture_output=True,text=True,timeout=10)
            self.assertIn("status="+status+"\n",result.stdout,result.stderr)
            self.assertEqual(result.stderr.count("FAKE_DSI_REQUEST=2"),count)

if __name__=="__main__":unittest.main()

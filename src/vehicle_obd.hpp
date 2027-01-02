// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
#pragma once
#include "vehicle_speed.hpp"
#include "manual_protocol.hpp"
#include <sys/socket.h>
#include <netinet/in.h>
#include <signal.h>

// Isolated reader for HUs without an Ethernet route to the diagnostic gateway.
// The only input is a page number. The child emits four-byte pipe records:
// PID, width, A, B. No arbitrary ECU, service, payload or destination.
namespace vehicle_speed { namespace obd {
using npm::manual::append16;
using npm::manual::append32;
using npm::manual::le16;
using npm::manual::le32;
static const uint8_t pages[4][7]={
    {13,12,73,17,4,11,0}, {92,5,15,70,0}, {13,0}, {47,66,94,51,16,13,0}
};
inline unsigned width(unsigned pid){
    switch(pid){
    case 12:case 66:case 94:case 16:return 2;
    case 13:case 73:case 17:case 4:case 11:case 92:case 5:case 15:case 70:case 47:case 51:return 1;
    default:return 0;
    }
}
struct Route {
    uint32_t client;
    uint16_t source,target;
    Route():client(0xffffffffu),source(0),target(0){}
    bool connect(const uint8_t* p,unsigned n){
        if(!p || n<4 || le32(p)>32 || n!=4+4*le32(p))return false;
        for(unsigned i=4;i<n;i+=4){
            uint16_t device=le16(p+i);
            if(le16(p+i+2)==0x06f0 && device && device!=0xffff){
                target=device;return true;
            }
        }
        return false;
    }
    std::vector<uint8_t> request(uint8_t pid) const {
        std::vector<uint8_t> out;
        if(!width(pid) || client==0xffffffffu || !source || !target)return out;
        append32(out,client);append32(out,0);append32(out,1);append32(out,0);
        append16(out,target);append16(out,source);
        out.push_back(6);out.push_back(0xf0);append16(out,0x50);
        append32(out,0);append32(out,client&0xffff);
        const uint8_t body[]={0x63,0xf0,0x31,1,0x0f,0x0b,0x12,0,2,1,pid};
        append32(out,sizeof body);
        out.insert(out.end(),body,body+sizeof body);
        return out;
    }
    enum Result { Ignore, Valid, Refused, Pending, Down };
    Result reply(const uint8_t* p,unsigned n,uint8_t pid,uint8_t record[4]) const {
        if(!width(pid) || !p || n<37 || !target || le16(p+12)!=source || le16(p+14)!=target ||
           p[16]!=6 || p[17]!=0xf0 || le16(p+18)!=0x50 || le32(p+28)!=n-32)return Ignore;
        unsigned kind=le32(p+4),flags=le32(p+8);
        if((kind!=1 && kind!=2) || (kind==2 && ((flags>=4 && flags<=9) || (flags>=19 && flags<=21))))return Ignore;
        const uint8_t* b=p+32;
        if(b[0]!=0xf0 || b[1]!=0x63)return Ignore;
        if(n==37 && b[2]==0x7f && b[3]==0x31)return b[4]==0x78?Pending:Down;
        if(n<43 || b[2]!=0x71 || b[3]!=1 || b[4]!=0x0f || b[5]!=0x0b || b[6]!=0x12 ||
           b[7]*256u+b[8]!=n-41)return Ignore;
        if(n==44 && b[9]==0x7f && b[10]==1)return b[11]==0x78?Pending:Refused;
        if(b[9]!=0x41 || b[10]!=pid || n!=43+width(pid))return Ignore;
        record[0]=pid;record[1]=uint8_t(width(pid));record[2]=b[11];record[3]=record[1]==2?b[12]:0;
        return Valid;
    }
};
#ifdef __QNX__
struct Reader {
    Route route;
    pthread_mutex_t lock;
    bool started,down;
    uint8_t pending,record[4];
    Route::Result result;
    Reader():started(false),down(false),pending(0),result(Route::Ignore){pthread_mutex_init(&lock,NULL);}
    static void attach(Client* c){
        Reader* r=static_cast<Reader*>(c->owner);
        if(r->started)_exit(3);
        r->started=true;
        std::vector<uint8_t> name;
        Client::putString(name,"VehicleData-OBD");
        if(!c->send(15,name))_exit(3);
    }
    static void receive(Client* c,uint32_t type,uint32_t id,const uint8_t* p,uint32_t n){
        if(type!=0x200 && type!=0x400)return;
        Reader& r=*static_cast<Reader*>(c->owner);
        if(id==0x80000000u){
            uint32_t number;uint16_t address;
            if(!npm::manual::registrationReply(p,n,number,address) || number==0xffffffffu)_exit(3);
            pthread_mutex_lock(&r.lock);
            r.route.client=number;r.route.source=address;
            pthread_mutex_unlock(&r.lock);
            c->notify(0x80000001u);c->notify(0x80000003u);c->notify(0x80000004u);
            std::vector<uint8_t> key;
            append32(key,number);append32(key,1);append16(key,0x06f0);
            if(!c->send(1,key))_exit(3);
            return;
        }
        pthread_mutex_lock(&r.lock);
        if(id==0x80000003u)r.route.connect(p,n);
        if(id==0x80000004u && n>=4 && le32(p)<=32 && n==4+2*le32(p)){
            for(unsigned i=4;i<n;i+=2)if(le16(p+i)==0x06f0)r.down=true;
        }
        if(id==0x80000001u && r.pending){
            Route::Result value=r.route.reply(p,n,r.pending,r.record);
            if(value!=Route::Ignore)r.result=value;
            if(value!=Route::Ignore && value!=Route::Pending)r.pending=0;
        }
        pthread_mutex_unlock(&r.lock);
    }
};
// Share the local diagnostic lease used by iDriveDeck. Never take over a
// busy port. The reader releases it between individual requests.
inline int lease(){
    int fd=socket(AF_INET,SOCK_DGRAM,0);
    if(fd<0)return -1;
    sockaddr_in a;memset(&a,0,sizeof a);a.sin_family=AF_INET;
    a.sin_addr.s_addr=htonl(INADDR_LOOPBACK);a.sin_port=htons(42861);
    if(!bind(fd,(sockaddr*)&a,sizeof a))return fd;
    close(fd);return -1;
}
inline bool visible(int ms){
    pollfd channel={3,0,0};
    return poll(&channel,1,ms)==0;
}
inline void run(unsigned page){
    if(page>=4 || fcntl(3,F_SETFL,O_NONBLOCK)<0)_exit(2);
    signal(SIGPIPE,SIG_IGN);signal(SIGALRM,SIG_DFL);
    alarm(10);
    Reader state;Client c;
    if(!c.open(Reader::attach,Reader::receive,&state,"DSYSMOSTServer","MOSTSubSystem",4,5))_exit(3);
    unsigned index=0,empty=0,busy=0;
    bool disabled[256]={false};
    Route route;
    for(unsigned i=0;i<80 && visible(50);++i){
        pthread_mutex_lock(&state.lock);route=state.route;pthread_mutex_unlock(&state.lock);
        if(route.target && route.source)break;
    }
    while(route.target && empty<6 && visible(0)){
        alarm(10);
        if(!pages[page][index])index=0;
        uint8_t pid=pages[page][index++];
        if(disabled[pid]){++empty;continue;}
        int token=lease();
        if(token<0){
            if(++busy>=10 || !visible(300))break;
            --index;continue;
        }
        busy=0;
        pthread_mutex_lock(&state.lock);
        bool down=state.down || state.route.target!=route.target;
        state.pending=pid;state.result=Route::Ignore;
        pthread_mutex_unlock(&state.lock);
        if(down || !visible(0) || !c.send(2,route.request(pid))){close(token);break;}
        Route::Result result=Route::Ignore;
        for(unsigned i=0;i<(result==Route::Pending?100u:40u) && visible(50);++i){
            pthread_mutex_lock(&state.lock);
            result=state.down?Route::Down:state.result;
            pthread_mutex_unlock(&state.lock);
            if(result!=Route::Ignore && result!=Route::Pending)break;
        }
        close(token);
        if(result==Route::Valid){
            empty=0;
            if(write(3,state.record,4)!=4)break;
        }else if(result==Route::Refused){disabled[pid]=true;++empty;}
        else break; // No overlapping requests after a timeout.
        if(!visible(200))break;
    }
    alarm(3);
    if(route.client!=0xffffffffu){
        if(route.target){
            std::vector<uint8_t> key;
            append32(key,route.client);append32(key,1);append16(key,0x06f0);
            c.send(5,key);
        }
        c.send(16,std::vector<uint8_t>());
    }
    _exit(0);
}
#endif
} }

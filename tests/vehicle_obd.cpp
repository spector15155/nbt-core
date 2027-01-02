#include "../src/vehicle_obd.hpp"
#include <cassert>
using namespace vehicle_speed::obd;
int main(){
    Route r;
    assert(r.request(12).empty());
    const uint8_t devices[]={2,0,0,0,0x42,1,1,5,0x23,1,0xf0,6};
    assert(!r.connect(devices,sizeof devices-1));
    assert(r.connect(devices,sizeof devices) && r.target==0x123);
    r.client=0x10042;r.source=0x152;
    assert(r.request(0x22).empty());
    uint8_t record[4];
    for(unsigned page=0;page<4;page++)for(unsigned i=0;pages[page][i];i++){
        const uint8_t pid=pages[page][i];
        std::vector<uint8_t> cmd=r.request(pid);
        assert(cmd.size()==47 && le32(&cmd[0])==r.client && le16(&cmd[16])==r.target);
        assert(cmd[20]==6 && cmd[21]==0xf0 && le16(&cmd[22])==0x50 && le32(&cmd[32])==11);
        assert(cmd[42]==0x12 && cmd[45]==1 && cmd[46]==pid);
        uint8_t msg[45]={0};msg[4]=2;msg[12]=0x52;msg[13]=1;msg[14]=0x23;msg[15]=1;
        msg[16]=6;msg[17]=0xf0;msg[18]=0x50;msg[20]=12;
        uint8_t body[]={0xf0,0x63,0x71,1,15,11,0x12,0,uint8_t(2+width(pid)),0x41,pid,0x32,0xa0};
        memcpy(msg+32,body,sizeof body);
        unsigned size=43+width(pid);msg[28]=size-32;
        for(unsigned n=0;n<size;n++)assert(r.reply(msg,n,pid,record)==Route::Ignore);
        assert(r.reply(msg,size,pid,record)==Route::Valid);
        assert(record[0]==pid && record[1]==width(pid) && record[2]==0x32 && record[3]==(width(pid)==2?0xa0:0));
        msg[42]^=1;assert(r.reply(msg,size,pid,record)==Route::Ignore);
        msg[28]=12;msg[40]=3;msg[41]=0x7f;msg[42]=1;msg[43]=0x78;
        assert(r.reply(msg,44,pid,record)==Route::Pending);
        msg[43]=0x31;assert(r.reply(msg,44,pid,record)==Route::Refused);
        msg[38]=0x18;assert(r.reply(msg,44,pid,record)==Route::Ignore);
    }
}

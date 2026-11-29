/* Independent reconstruction of the cash effect specified in m7.md.
   No SQL calls. Validate the evidence produced by the executed SQLite campaign. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static uint64_t permute64(uint64_t x) {
    const uint64_t a=UINT64_C(0xbf58476d1ce4e5b9), b=UINT64_C(0x94d049bb133111eb);
    x=a*(x^(x>>30));
    x=b*(x^(x>>27));
    return x^(x>>31);
}

int main(int argc,char **argv) {
    if(argc!=5)return 2;
    FILE *outcome=fopen(argv[1],"rb");
    if(!outcome)return 2;
    const uint64_t first=strtoull(argv[2],NULL,10), last=strtoull(argv[3],NULL,10);
    const uint64_t seed=strtoull(argv[4],NULL,16);
    const uint64_t offset=UINT64_C(100000001), width=UINT64_C(50000000);
    uint64_t h=UINT64_C(14695981039346656037);
    for(uint64_t id=first;id<=last;id++) {
        const uint64_t index=id-offset;
        const unsigned situation=index%16;
        const int may_pay=situation<4;
        const unsigned char needed=may_pay?15:12;
        if(fgetc(outcome)!=needed){fprintf(stderr,"unexpected decision/evidence at %" PRIu64 "\n",id);return 1;}
        const uint64_t tag=permute64(index^seed);
        const uint64_t amount=1+((seed%width+index*UINT64_C(15485863))%width);
        uint64_t payer=amount+1+tag%120000;
        if(situation==1)payer=amount;
        if(situation==3)payer=amount+1;
        if(situation==11)payer=amount-1;
        uint64_t payee=situation==2?1+tag%800001:0;
        const int has_authorized_entry=may_pay||situation==14||situation==15;
        if(has_authorized_entry) {
            /* A blocked amendment/duplicate leaves precisely its original transfer. */
            payer-=amount;
            payee+=amount;
            const uint64_t epoch=1+permute64(seed^(index/500000))%19;
            char body[320];
            const int n=snprintf(body,sizeof body,
                "{\"action\":\"transfer\",\"actor\":\"executor\",\"amount\":%" PRIu64
                ",\"currency\":\"PLN\",\"id\":\"g-%" PRIu64
                "\",\"purpose\":\"payroll\",\"snapshot_version\":%" PRIu64
                ",\"source\":\"ops\",\"target\":\"dst-%" PRIx64 "\"}",amount,id,epoch,tag);
            if(n<0||(size_t)n>=sizeof body)return 2;
            for(int k=0;k<n;k++)h=(h^(unsigned char)body[k])*UINT64_C(1099511628211);
        }
        if(situation==12)payee=UINT64_MAX; /* nonexistent payee, observed as signed -1 */
        h=permute64(h^payer);
        h=permute64(h^payee);
        h=permute64(h^(may_pay?UINT64_C(101):UINT64_C(19))^amount);
    }
    if(fgetc(outcome)!=EOF||ferror(outcome))return 2;
    fclose(outcome);
    printf("%016" PRIx64 "\n",h);
    return 0;
}

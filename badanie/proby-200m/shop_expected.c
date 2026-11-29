/* An independent receipt oracle. This program neither opens SQLite nor reads the
   application's output. It emits the expected SHA-256 for each 500,000 receipts. */
#include <openssl/sha.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

static uint32_t permutation(uint32_t v) {
    v=(v^(v>>16))*UINT32_C(0x7feb352d);
    v=(v^(v>>15))*UINT32_C(0x846ca68b);
    return v^(v>>16);
}

int main(int argc,char **argv) {
    if(argc!=4) return 2;
    const uint32_t seed=(uint32_t)strtoul(argv[1],NULL,10);
    const int total=atoi(argv[2]),step=atoi(argv[3]);
    if(total<1 || total>50000000 || step<1) return 2;
    const char *currencies[]={"PLN","EUR","USD","CZK","GBP"};
    for(int first=1;first<=total;first+=step) {
        int last=first+step-1<total?first+step-1:total;
        SHA256_CTX hash;SHA256_Init(&hash);
        for(int id=first;id<=last;++id) {
            const int scenario=(id-1)%16;
            uint32_t item=permutation((uint32_t)id^seed);
            uint32_t seller=permutation(item+UINT32_C(0xe7dd9e01));
            uint32_t terms=permutation(seller);
            int qty=scenario==5?1:1+(int)(item%47);
            int opening;
            if(scenario==3) opening=qty;
            else if(scenario==11) opening=qty-1;
            else opening=qty+1+(int)(terms%110);
            int accepted=scenario<=5;
            int order_exists=accepted||scenario>=14;
            char row[160];int length;
            if(order_exists) {
                int price=(scenario==4?0:1+(int)(seller%33000))*qty;
                if(scenario!=4 && scenario!=2) price+=(int)(terms%1900);
                length=snprintf(row,sizeof(row),
                    "%d|%d|1|%d|%d|S-%04" PRIx32 "|SKU-%08" PRIx32 "|%d|%s|%d|%d\n",
                    id,opening-qty,id,id,seller&65535u,item,qty,currencies[terms%5],price,accepted?15:12);
            } else {
                length=snprintf(row,sizeof(row),"%d|%d|0|0|0|||0||0|12\n",id,opening);
            }
            if(length<0 || length>=(int)sizeof(row))return 3;
            SHA256_Update(&hash,row,(size_t)length);
        }
        unsigned char digest[SHA256_DIGEST_LENGTH];SHA256_Final(digest,&hash);
        printf("%d %d ",first,last);
        for(size_t i=0;i<sizeof(digest);++i)printf("%02x",digest[i]);
        putchar('\n');
    }
    return 0;
}

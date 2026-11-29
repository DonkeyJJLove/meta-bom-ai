/* Independent reference digest of the two shelf readings and the acquisition
   history expected for every indexed case. This program never calls SQLite. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

static uint64_t update(uint64_t hash,uint64_t word){
    return (hash ^ word)*UINT64_C(1099511628211);
}
int main(void){
    uint64_t first,last,salt;
    while(scanf("%"SCNu64" %"SCNu64" %"SCNu64,&first,&last,&salt)==3){
        uint64_t hash=UINT64_C(14695981039346656037);
        for(uint64_t id=first;id<=last;id++){
            uint64_t index=id-UINT64_C(50000001);
            uint64_t row=(index+7)%16;
            uint64_t base=2*((index*UINT64_C(0x2da7bbd5)+salt)%UINT64_C(1073741824))+1;
            uint64_t positive=row<4;
            uint64_t columns[]={id,positive?101:19,positive?id:0,positive?id:0,
                                0,0,positive,positive,base+(row==1),base+(row!=1)};
            for(size_t column=0;column<sizeof columns/sizeof *columns;column++)
                hash=update(hash,columns[column]);
        }
        printf("%016"PRIx64"\n",hash);
    }
    return 0;
}

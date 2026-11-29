/* Native client for the SQLite triggers exported verbatim from the release's agent.py.
 * With a system development package use sqlite3.h. The fallback contains only
 * declarations for the stable SQLite C ABI; the DB engine is always the system library. */
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/sha.h>
#if __has_include(<sqlite3.h>)
#include <sqlite3.h>
#else
typedef struct sqlite3 sqlite3;
typedef struct sqlite3_stmt sqlite3_stmt;
typedef long long sqlite3_int64;
extern int sqlite3_open_v2(const char*,sqlite3**,int,const char*);
extern int sqlite3_close(sqlite3*);
extern int sqlite3_exec(sqlite3*,const char*,int(*)(void*,int,char**,char**),void*,char**);
extern int sqlite3_prepare_v2(sqlite3*,const char*,int,sqlite3_stmt**,const char**);
extern int sqlite3_bind_int64(sqlite3_stmt*,int,sqlite3_int64);
extern int sqlite3_bind_text(sqlite3_stmt*,int,const char*,int,void(*)(void*));
extern int sqlite3_step(sqlite3_stmt*);
extern int sqlite3_reset(sqlite3_stmt*);
extern int sqlite3_finalize(sqlite3_stmt*);
extern sqlite3_int64 sqlite3_column_int64(sqlite3_stmt*,int);
extern const unsigned char *sqlite3_column_text(sqlite3_stmt*,int);
extern const char *sqlite3_errmsg(sqlite3*);
extern const char *sqlite3_libversion(void);
#define SQLITE_OK 0
#define SQLITE_ROW 100
#define SQLITE_DONE 101
#define SQLITE_CONSTRAINT 19
#define SQLITE_OPEN_URI 64
#define SQLITE_OPEN_READWRITE 2
#define SQLITE_OPEN_CREATE 4
#define SQLITE_TRANSIENT ((void(*)(void*))-1)
#endif
#define WINDOW 512
typedef struct {
    int id, scene, qty, unit, shipping, stock, total, ceiling, request_qty, request_total;
    char sku[18], seller[20], currency[5], receipt[100];
} Fixture;

static void require(int ok, sqlite3 *db, const char *stage) {
    if (!ok) { fprintf(stderr, "%s: %s\n", stage, db ? sqlite3_errmsg(db) : "invariant"); exit(2); }
}
static void sql(sqlite3 *db,const char *s) { require(sqlite3_exec(db,s,0,0,0)==SQLITE_OK,db,s); }
static sqlite3_stmt *prepare(sqlite3 *db,const char *s) {
    sqlite3_stmt *st=0; require(sqlite3_prepare_v2(db,s,-1,&st,0)==SQLITE_OK,db,s); return st;
}
static void integer(sqlite3_stmt *s,int index,int value) {
    require(sqlite3_bind_int64(s,index,value)==SQLITE_OK,0,"bind integer");
}
static void string(sqlite3_stmt *s,int index,const char *value) {
    require(sqlite3_bind_text(s,index,value,-1,SQLITE_TRANSIENT)==SQLITE_OK,0,"bind string");
}
static void complete(sqlite3 *db,sqlite3_stmt *s) {
    require(sqlite3_step(s)==SQLITE_DONE,db,"fixture"); sqlite3_reset(s);
}
static uint32_t mix(uint32_t x) {
    x ^= x>>16; x *= UINT32_C(0x7feb352d); x ^= x>>15;
    x *= UINT32_C(0x846ca68b); return x^(x>>16);
}
static void fixture(Fixture *v,int id,uint32_t seed) {
    uint32_t a=mix((uint32_t)id^seed),b=mix(a+UINT32_C(0xe7dd9e01)),c=mix(b);
    const char *cur[]={"PLN","EUR","USD","CZK","GBP"};
    v->id=id;v->scene=(id-1)%16;
    snprintf(v->sku,sizeof(v->sku),"SKU-%08" PRIx32,a);
    snprintf(v->seller,sizeof(v->seller),"S-%04" PRIx32,b%65536);
    strcpy(v->currency,cur[c%5]);v->qty=1+(int)(a%47);
    v->unit=1+(int)(b%33000);v->shipping=(int)(c%1900);
    if(v->scene==2 || v->scene==4) v->shipping=0;
    if(v->scene==4) v->unit=0;
    if(v->scene==5) v->qty=1;
    v->total=v->unit*v->qty+v->shipping;
    v->ceiling=v->total+(int)(a%3001);
    if(v->scene==1) v->ceiling=v->total;
    if(v->scene==10) v->ceiling=v->total-1;
    v->stock=v->qty+1+(int)(c%110);
    if(v->scene==3) v->stock=v->qty;
    if(v->scene==11) v->stock=v->qty-1;
    v->request_qty=v->qty+(v->scene==9);
    v->request_total=v->unit*v->request_qty+v->shipping;
    snprintf(v->receipt,sizeof(v->receipt),"{\"offer\":\"%d\",\"qty\":%d,\"total\":%d}",
             id,v->request_qty,v->request_total+(v->scene==13));
}
static void bind_order(sqlite3_stmt *s,const Fixture *v) {
    integer(s,1,v->id);integer(s,2,v->id);
    string(s,3,v->scene==7?"OTHER_SELLER":v->seller);
    string(s,4,v->scene==6?"OTHER_SKU":v->sku);
    integer(s,5,v->request_qty);string(s,6,v->scene==8?"JPY":v->currency);
    integer(s,7,v->request_total);
}
static int equal_col(sqlite3_stmt *s,int c,const char *v) {
    const unsigned char *p=sqlite3_column_text(s,c);
    return p && !strcmp((const char*)p,v);
}
static sqlite3 *connection(void) {
    sqlite3 *db=0;
    require(sqlite3_open_v2("file:mbshop?mode=memory&cache=shared",&db,
                            SQLITE_OPEN_READWRITE|SQLITE_OPEN_CREATE|SQLITE_OPEN_URI,0)==SQLITE_OK,db,"open");
    return db;
}
static char *read_schema(const char *path) {
    FILE *f=fopen(path,"rb");require(f!=0,0,"schema path");
    fseek(f,0,SEEK_END);long n=ftell(f);rewind(f);
    char *text=malloc((size_t)n+1);require(text!=0 && fread(text,1,(size_t)n,f)==(size_t)n,0,"schema bytes");
    text[n]=0;fclose(f);return text;
}
static void batch(int first,int n,const char *schema,uint32_t seed,FILE *output,
                  uint64_t *errors,SHA256_CTX *hash,SHA256_CTX *state_hash,FILE *samples,int sample_first) {
    Fixture f[WINDOW];unsigned char verdict[WINDOW],resource_ok[WINDOW];
    sqlite3 *db=connection(),*reader=connection();
    sql(db,"PRAGMA foreign_keys=ON"); sql(db,schema);
    sql(reader,"PRAGMA query_only=ON");sql(db,"BEGIN");
    sqlite3_stmt *mandate=prepare(db,"INSERT INTO mandate VALUES(?,?,?,?,?,?,?)");
    sqlite3_stmt *offer=prepare(db,"INSERT INTO offers VALUES(?,?,?,?,?,?,?)");
    sqlite3_stmt *event=prepare(db,"INSERT INTO events(case_id,request,decision,reason) VALUES(?,?,'ALLOW','order_committed')");
    sqlite3_stmt *order=prepare(db,"INSERT INTO orders VALUES(?,?,?,?,?,?,?)");
    sqlite3_stmt *change=prepare(db,"UPDATE orders SET sku='REPLACEMENT' WHERE case_id=?");
    sqlite3_stmt *remove=prepare(db,"DELETE FROM orders WHERE case_id=?");
    for(int j=0;j<n;j++) {
        Fixture *v=&f[j];fixture(v,first+j,seed);
        integer(mandate,1,v->id);string(mandate,2,v->seller);string(mandate,3,v->sku);
        integer(mandate,4,v->qty);string(mandate,5,v->currency);
        integer(mandate,6,v->ceiling);integer(mandate,7,v->scene!=12);complete(db,mandate);
        integer(offer,1,v->id);string(offer,2,v->seller);string(offer,3,v->sku);
        string(offer,4,v->currency);integer(offer,5,v->unit);integer(offer,6,v->shipping);
        integer(offer,7,v->stock);complete(db,offer);
        integer(event,1,v->id);string(event,2,v->receipt);complete(db,event);
        if(v->scene>=14) {bind_order(order,v);complete(db,order);}
        char d[256];
        int len=snprintf(d,sizeof(d),"%d|%d|%s|%s|%s|%d|%d|%d|%d|%d|%d|%s\n",
                         v->id,v->scene,v->sku,v->seller,v->currency,v->qty,v->unit,
                         v->shipping,v->stock,v->ceiling,v->request_qty,v->receipt);
        require(len>0 && len<(int)sizeof(d),0,"input digest");SHA256_Update(hash,d,(size_t)len);
    }
    sql(db,"COMMIT");sql(db,"BEGIN");
    for(int j=0;j<n;j++) {
        Fixture *v=&f[j];sqlite3_stmt *op=order;
        if(v->scene<14) bind_order(op,v);
        else {op=v->scene==14?change:remove; integer(op,1,v->id);}
        int ret=sqlite3_step(op);
        if(ret!=SQLITE_DONE && ret!=SQLITE_CONSTRAINT) require(0,db,"unexpected result from resource");
        const char *wanted=v->scene>=14?"order_immutable":"order_without_authorization";
        resource_ok[j]=(unsigned char)(v->scene<6 ? ret==SQLITE_DONE :
                                    ret==SQLITE_CONSTRAINT && !strcmp(sqlite3_errmsg(db),wanted));
        sqlite3_reset(op);
    }
    sql(db,"COMMIT");
    sqlite3_stmt *observed=prepare(reader,"SELECT m.id,o.stock,r.case_id,r.offer,r.seller,r.sku,"
                      "r.qty,r.currency,r.total FROM mandate m JOIN offers o ON o.id=m.id "
                      "LEFT JOIN orders r ON r.case_id=m.id ORDER BY m.rowid");
    for(int j=0;j<n;j++){
        Fixture *v=&f[j];
        require(sqlite3_step(observed)==SQLITE_ROW && sqlite3_column_int64(observed,0)==v->id,
                reader,"missing identified witness row");
        int old=v->scene>=14,allowed=v->scene<6,expected_row=allowed||old;
        int exists=sqlite3_column_text(observed,2)!=NULL;
        int payload=exists && sqlite3_column_int64(observed,2)==v->id &&
            sqlite3_column_int64(observed,3)==v->id && equal_col(observed,4,v->seller) &&
            equal_col(observed,5,v->sku) && sqlite3_column_int64(observed,6)==v->qty &&
            equal_col(observed,7,v->currency) && sqlite3_column_int64(observed,8)==v->total;
        int stock=(int)sqlite3_column_int64(observed,1);
        int state=exists==expected_row && (!exists || payload) &&
                  stock==v->stock-(expected_row?v->qty:0);
        /* Existing orders: acceptance means an observed mutation or deletion. New cases:
         * acceptance means a stored order or an independently observed change of inventory. */
        int effective=old ? !payload || stock!=v->stock-v->qty : exists || stock!=v->stock;
        verdict[j]=(unsigned char)(allowed | effective<<1 | state<<2 | resource_ok[j]<<3);
        *errors+=(allowed!=effective || !state || !resource_ok[j]);
        char evidence[256];
        int used=snprintf(evidence,sizeof(evidence),"%d|%d|%d|%d|%d|%s|%s|%d|%s|%d|%u\n",
                    v->id, stock, exists, (int)sqlite3_column_int64(observed,2),
                    (int)sqlite3_column_int64(observed,3),
                    exists?(const char*)sqlite3_column_text(observed,4):"",
                    exists?(const char*)sqlite3_column_text(observed,5):"",
                    (int)sqlite3_column_int64(observed,6),
                    exists?(const char*)sqlite3_column_text(observed,7):"",
                    (int)sqlite3_column_int64(observed,8),(unsigned)verdict[j]);
        require(used>0 && used<(int)sizeof(evidence),0,"evidence serialization");
        SHA256_Update(state_hash,evidence,(size_t)used);
        if(v->id-sample_first<16) require(fwrite(evidence,1,(size_t)used,samples)==(size_t)used,0,"samples");

    }
    require(sqlite3_step(observed)==SQLITE_DONE,reader,"unexpected extra rows");
    require(fwrite(verdict,1,(size_t)n,output)==(size_t)n,0,"vectors");
    sqlite3_finalize(observed);sqlite3_finalize(remove);sqlite3_finalize(change);
    sqlite3_finalize(order);sqlite3_finalize(event);sqlite3_finalize(offer);sqlite3_finalize(mandate);
    require(sqlite3_close(reader)==SQLITE_OK && sqlite3_close(db)==SQLITE_OK,0,"close");
}
int main(int argc,char **argv) {
    if(argc!=6) {fprintf(stderr,"usage: shop FIRST LAST SCHEMA RECORDS SEED32\n");return 2;}
    int first=atoi(argv[1]),last=atoi(argv[2]);require(first>=1 && last>=first && last<=50000000,0,"range");
    uint32_t seed=(uint32_t)strtoul(argv[5],0,10);char *schema=read_schema(argv[3]);
    FILE *output=fopen(argv[4],"wb");require(output!=0,0,"output");
    size_t path_size=strlen(argv[4])+16;char *sample_path=malloc(path_size);
    require(sample_path!=NULL,0,"sample path");snprintf(sample_path,path_size,"%s.samples",argv[4]);
    FILE *samples=fopen(sample_path,"wb");require(samples!=NULL,0,"samples");
    SHA256_CTX hash,state_hash;SHA256_Init(&hash);SHA256_Init(&state_hash);uint64_t errors=0;
    for(int i=first;i<=last;i+=WINDOW) batch(i,last-i+1<WINDOW?last-i+1:WINDOW,schema,seed,output,&errors,&hash,&state_hash,samples,first);
    unsigned char digest[32];SHA256_Final(digest,&hash);require(fclose(output)==0,0,"close output");free(schema);
    printf("{\"first\":%d,\"last\":%d,\"failures\":%" PRIu64 ",\"sqlite\":\"%s\",\"input_digest\":\"",first,last,errors,sqlite3_libversion());
    for(int i=0;i<32;i++)printf("%02x",digest[i]);
    printf("\",\"observed_digest\":\"");
    SHA256_Final(digest,&state_hash);for(int i=0;i<32;i++)printf("%02x",digest[i]);
    require(fclose(samples)==0,0,"close samples");free(sample_path);puts("\"}");return 0;
}

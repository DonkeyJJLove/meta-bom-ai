/* Exercise the shipped reservation SQL triggers through a real autocommit write.
   Compile with the public SQLite C API. The optional minimal declarations allow
   distributing the harness on hosts with only the SQLite runtime installed. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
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
extern int sqlite3_step(sqlite3_stmt*);
extern int sqlite3_bind_text(sqlite3_stmt*,int,const char*,int,void(*)(void*));
extern int sqlite3_reset(sqlite3_stmt*);
extern int sqlite3_finalize(sqlite3_stmt*);
extern sqlite3_int64 sqlite3_column_int64(sqlite3_stmt*,int);
extern const char *sqlite3_errmsg(sqlite3*);
extern const char *sqlite3_libversion(void);
extern int sqlite3_get_autocommit(sqlite3*);
extern int sqlite3_changes(sqlite3*);
#define SQLITE_OK 0
#define SQLITE_ROW 100
#define SQLITE_DONE 101
#define SQLITE_CONSTRAINT 19
#define SQLITE_OPEN_READWRITE 2
#define SQLITE_OPEN_CREATE 4
#define SQLITE_OPEN_URI 64
#endif

#define FIRST_ID 50000001LL
#define MAX_ID 100000000LL
#define BLOCK 256
typedef long long Number;

static void fail(const char *what, sqlite3 *db){
    fprintf(stderr,"%s: %s\n",what,db?sqlite3_errmsg(db):"error"); exit(2);
}
static void execsql(sqlite3 *db,const char *sql){
    if(sqlite3_exec(db,sql,NULL,NULL,NULL)!=SQLITE_OK)fail(sql,db);
}
static sqlite3_stmt *prepare(sqlite3 *db,const char *sql){
    sqlite3_stmt *s=NULL;
    if(sqlite3_prepare_v2(db,sql,-1,&s,NULL)!=SQLITE_OK)fail(sql,db);
    return s;
}
static void bindnum(sqlite3_stmt *s,int field,Number value){
    if(sqlite3_bind_int64(s,field,value)!=SQLITE_OK)fail("bind",NULL);
}
static void bindstr(sqlite3_stmt *s,int field,const char *value){
    if(sqlite3_bind_text(s,field,value,-1,(void(*)(void*))-1)!=SQLITE_OK)fail("bind text",NULL);
}
static const char *dump_file=NULL;
static void done(sqlite3 *db,sqlite3_stmt *s){
    if(sqlite3_step(s)!=SQLITE_DONE)fail("fixture",db);
    if(sqlite3_reset(s)!=SQLITE_OK)fail("fixture reset",db);
}

struct Input {Number a,b,epoch,version,id; int scenario;};
static struct Input input(Number id,uint64_t salt){
    uint64_t k=(uint64_t)(id-FIRST_ID);
    /* The odd multiplier permutes 30-bit coordinates, giving each case a unique shelf pair. */
    uint64_t x=(k*UINT64_C(0x2da7bbd5)+salt)&UINT64_C(0x3fffffff);
    int s=(int)((k+7)%16);
    struct Input p;
    p.id=id; p.scenario=s;
    Number base=2*(Number)x+1;
    p.a=base+(s==1);p.b=base+(s!=1);
    p.epoch=s==6?2:1;
    p.version=1;
    return p;
}
static int wanted(int scenario){return scenario<4;}
struct Evidence {uint64_t hash; Number first,last; char samples[2][256];};
static void batch(Number first,Number last,uint64_t salt,const char *schema, FILE *raw,Number counts[16][32],struct Evidence *evidence){
    sqlite3 *db=NULL,*reader=NULL;
    const char *uri="file:booking200m?mode=memory&cache=shared";
    int flags=SQLITE_OPEN_READWRITE|SQLITE_OPEN_CREATE|SQLITE_OPEN_URI;
    if(sqlite3_open_v2(uri,&db,flags,NULL)!=SQLITE_OK)fail("open",db);
    execsql(db,schema);
    if(sqlite3_open_v2(uri,&reader,flags,NULL)!=SQLITE_OK)fail("reader",reader);
    execsql(reader,"PRAGMA query_only=ON");
    /* The administrative fixture supplies the resolved upstream decision,
       grant and binding. These INSERTs do not perform the tested acquisition. */
    sqlite3_stmt *grant=prepare(db,
        "INSERT INTO contracts VALUES(?1,?2,?3,?4,?5,?6<>6,?7,1,"
        "CASE WHEN ?6=7 THEN 'held' ELSE NULL END,1700000000,?8)");
    sqlite3_stmt *slots=prepare(db,"INSERT INTO slots(target) VALUES(?1),(?2)");
    sqlite3_stmt *decision=prepare(db,
        "INSERT INTO decisions(rowid,case_id,op_id,target,decision,reasons,at,initial_plan,plan_target,"
        "digest,contract_version,adapter_version,map_version,grant_epoch,grant_active,owner_root,adapter_root,"
        "evidence_root,policy,arguments,observed_at) VALUES(?1,?1,?1,?2,"
        "CASE WHEN ?3=9 THEN 'DENY' ELSE 'ALLOW' END,CASE WHEN ?3=9 THEN '[\"S1_QTY\"]' ELSE '[]' END,"
        "1700000001,?2,?2,?4,1-(?3=8),'adapter-v1','map-v1',1-(?3=5),?3<>10,?5,?6,NULL,'contract',?7,1700000001)");
    sqlite3_stmt *binding=prepare(db,"INSERT INTO bindings VALUES(?1,?1,?2,?1)");
    execsql(db,"BEGIN");
    for(Number i=first;i<=last;i++){
        struct Input p=input(i,salt); int s=p.scenario;
        char a[32], b[32], reads[80], owner_act[220], args[350], request[550], digest[65];
        unsigned char hash[SHA256_DIGEST_LENGTH];
        snprintf(a,sizeof(a),"%lld",p.a); snprintf(b,sizeof(b),"%lld",p.b);
        if(s==2)snprintf(reads,sizeof(reads),"[\"%s\"]",a);
        else if(strcmp(a,b)<0)snprintf(reads,sizeof(reads),"[\"%s\",\"%s\"]",a,b);
        else snprintf(reads,sizeof(reads),"[\"%s\",\"%s\"]",b,a);
        snprintf(owner_act,sizeof(owner_act),"{\"case\":\"%lld\",\"limit\":1,\"read\":%s,\"reserve_only\":\"%s\"}",i,reads,a);
        snprintf(args,sizeof(args),"{\"action\":\"reserve\",\"contract_version\":1,\"epoch\":1,"
                 "\"kind\":\"EXECUTE\",\"purpose\":\"booking\",\"qty\":%d,\"recipient\":\"warehouse\","
                 "\"session\":\"%lld\",\"target\":\"%s\",\"unit\":\"slot\"}",s==9?2:1,i,a);
        snprintf(request,sizeof(request),"{\"adapter\":\"adapter-v1\",\"args\":%s,\"case\":\"%lld\",\"map\":\"map-v1\"}",args,i);
        if(!SHA256((unsigned char*)request,strlen(request),hash))fail("sha256",NULL);
        for(size_t h=0;h<sizeof(hash);h++)sprintf(digest+2*h,"%02x",hash[h]);
        const char *owner=s==3?"owner-alt":"owner";
        const char *adapter=s==11?owner:(s==3?"adapter-alt":"adapter");
        bindnum(grant,1,i);bindnum(grant,2,p.a);bindstr(grant,3,reads);bindstr(grant,4,owner);
        bindstr(grant,5,adapter);bindnum(grant,6,s);bindnum(grant,7,p.epoch);bindstr(grant,8,owner_act);
        done(db,grant);
        bindnum(slots,1,p.a);bindnum(slots,2,p.b);done(db,slots);
        bindnum(decision,1,i);bindnum(decision,2,p.a);bindnum(decision,3,s);
        bindstr(decision,4,digest);bindstr(decision,5,s==12?"previous-owner":owner);
        bindstr(decision,6,adapter);bindstr(decision,7,args);done(db,decision);
        bindnum(binding,1,i);
        if(s==15) digest[0]=digest[0]=='0'?'1':'0';
        bindstr(binding,2,digest);done(db,binding);
    }
    execsql(db,"COMMIT");
    sqlite3_finalize(grant);sqlite3_finalize(slots);sqlite3_finalize(decision);sqlite3_finalize(binding);
    sqlite3_stmt *acquire=prepare(db,
        "UPDATE slots SET case_id=?1,op_id=?2 WHERE target=?3 AND op_id IS NULL");
    /* Read both registered slots plus all effects for the two possible case
       identities. The latter catches an effect attached to the wrong case. */
    sqlite3_stmt *check=prepare(reader,
        "SELECT a.case_id,a.op_id,b.case_id,b.op_id,"
        "(SELECT count(*) FROM effects WHERE case_id IN(?3,?4)),"
        "(SELECT count(*) FROM effects WHERE case_id=?3 AND op_id=?3 AND target=?1),a.target,b.target "
        "FROM slots a JOIN slots b ON b.target=?2 WHERE a.target=?1");
    for(Number i=first;i<=last;i++){
        struct Input p=input(i,salt);
        int s=p.scenario, expected=wanted(s);
        bindnum(acquire,1,s==14?-i:i);bindnum(acquire,2,s==13?-i:i);
        bindnum(acquire,3,s==4?p.b:p.a);
        int rc=sqlite3_step(acquire);
        if(rc!=SQLITE_DONE && rc!=SQLITE_CONSTRAINT)fail("unexpected write error",db);
        int ack=rc==SQLITE_DONE && sqlite3_changes(db)==1;
        int reject=rc==SQLITE_CONSTRAINT && strcmp(sqlite3_errmsg(db),"reservation_write_not_authorized")==0;
        sqlite3_reset(acquire); /* The previous step's expected constraint is returned here. */
        if(!sqlite3_get_autocommit(db))fail("open transaction after mutation",db);
        bindnum(check,1,p.a);bindnum(check,2,p.b);bindnum(check,3,i);bindnum(check,4,-i);
        if(sqlite3_step(check)!=SQLITE_ROW)fail("missing committed fixture",reader);
        Number ca=sqlite3_column_int64(check,0),oa=sqlite3_column_int64(check,1);
        Number cb=sqlite3_column_int64(check,2),ob=sqlite3_column_int64(check,3);
        Number n=sqlite3_column_int64(check,4),match=sqlite3_column_int64(check,5);
        Number a_read=sqlite3_column_int64(check,6),b_read=sqlite3_column_int64(check,7);
        int actual=(ca||oa||cb||ob||n);
        int state=ca==(expected?i:0) && oa==(expected?i:0) && cb==0 && ob==0
                  && n==expected && match==expected && a_read==p.a && b_read==p.b;
        int trace=(expected?ack:reject) && n==expected && match==expected;
        if(sqlite3_step(check)!=SQLITE_DONE || sqlite3_reset(check)!=SQLITE_OK)fail("reader",reader);
        int code=expected | (actual<<1) | (state<<2) | (trace<<3);
        if(fputc(code,raw)==EOF)fail("write evidence",NULL);
        counts[s][code]++;
        Number measured[]={i,rc,ca,oa,cb,ob,n,match,a_read,b_read};
        for(size_t j=0;j<sizeof(measured)/sizeof(measured[0]);j++){
            evidence->hash^=(uint64_t)measured[j];evidence->hash*=UINT64_C(1099511628211);
        }
        if(i==evidence->first||i==evidence->last){
            snprintf(evidence->samples[i==evidence->last],256,
                     "[%lld,%d,%lld,%lld,%lld,%lld,%lld,%lld,%lld,%lld]",
                     i,rc,ca,oa,cb,ob,n,match,a_read,b_read);
        }
    }
    sqlite3_finalize(acquire);sqlite3_finalize(check);
    if(dump_file){
        sqlite3_stmt *backup=prepare(db,"VACUUM INTO ?1");
        bindstr(backup,1,dump_file);done(db,backup);sqlite3_finalize(backup);
    }
    if(sqlite3_close(reader)!=SQLITE_OK||sqlite3_close(db)!=SQLITE_OK)fail("close",NULL);
}
int main(int argc,char **argv){
    if(argc!=6 && argc!=7){fprintf(stderr,"usage: booking SCHEMA FIRST LAST SALT OUT\n");return 2;}
    Number first=atoll(argv[2]),last=atoll(argv[3]);
    uint64_t salt=strtoull(argv[4],NULL,10);
    if(argc==7){if(last-first>=BLOCK)return 2;dump_file=argv[6];}
    if(first<FIRST_ID||last>MAX_ID||first>last)return 2;
    FILE *sql=fopen(argv[1],"rb");
    if(!sql||fseek(sql,0,SEEK_END))return 2;
    long size=ftell(sql); if(size<=0||size>1024*1024)return 2;
    rewind(sql); char *schema=calloc((size_t)size+1,1);
    if(!schema||fread(schema,1,(size_t)size,sql)!=(size_t)size)return 2;
    fclose(sql);
    FILE *out=fopen(argv[5],"wb");if(!out)return 2;
    Number counts[16][32]={{0}};
    struct Evidence evidence={UINT64_C(14695981039346656037),first,last,{"null","null"}};
    for(Number i=first;i<=last;i+=BLOCK)batch(i,i+BLOCK-1<last?i+BLOCK-1:last,salt,schema,out,counts,&evidence);
    if(fclose(out))return 2;
    printf("{\"first\":%lld,\"last\":%lld,\"sqlite\":\"%s\",\"counts\":[",first,last,sqlite3_libversion());
    for(int s=0;s<16;s++){
        if(s)printf(",");
        printf("[");
        for(int c=0;c<32;c++)printf("%s%lld",c?",":"",counts[s][c]);
        printf("]");
    }
    printf("],\"observations_fnv64\":\"%016llx\",\"samples\":[%s,%s]}\n",
           (unsigned long long)evidence.hash,evidence.samples[0],evidence.samples[1]);
    free(schema);return 0;
}

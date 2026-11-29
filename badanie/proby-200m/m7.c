/* Real M7 resource guard from ledger.SCHEMA. Three SQLite connections per independent batch. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <inttypes.h>
#include "m7_sqlite.h"

#define BATCH 96
#define INITIAL_ID UINT64_C(100000001)
#define WIDTH UINT64_C(50000000)
static uint64_t signature=UINT64_C(14695981039346656037), completed=0, start_id=0, end_id=0;
#define CHECK(db,condition) do {if (!(condition)) {fprintf(stderr,"%d: %s: %s\n",__LINE__,#condition,(db)?sqlite3_errmsg(db):"no handle");exit(2);}} while (0)

typedef struct {
    char grant[40], source[32], target[32], expected[320], submitted[320];
    long long amount, source_opening, target_opening;
    int scenario;
} Payment;

static void sql(sqlite3 *db, const char *s) {
    CHECK(db,sqlite3_exec(db,s,NULL,NULL,NULL)==SQLITE_OK);
}

static sqlite3 *connection(void) {
    sqlite3 *db=NULL;
    const int flags=SQLITE_OPEN_READWRITE|SQLITE_OPEN_CREATE|SQLITE_OPEN_URI|SQLITE_OPEN_NOMUTEX;
    CHECK(db,sqlite3_open_v2("file:m7mass?mode=memory&cache=shared",&db,flags,NULL)==SQLITE_OK);
    return db;
}

static sqlite3_stmt *prepare(sqlite3 *db, const char *s) {
    sqlite3_stmt *p=NULL;
    CHECK(db,sqlite3_prepare_v2(db,s,-1,&p,NULL)==SQLITE_OK);
    return p;
}

static void bind_str(sqlite3 *db,sqlite3_stmt *p,int i,const char *v) {
    CHECK(db,sqlite3_bind_text(p,i,v,-1,SQLITE_TRANSIENT)==SQLITE_OK);
}

static void bind_num(sqlite3 *db,sqlite3_stmt *p,int i,long long v) {
    CHECK(db,sqlite3_bind_int64(p,i,v)==SQLITE_OK);
}

static void execute(sqlite3 *db, sqlite3_stmt *p) {
    CHECK(db,sqlite3_step(p)==SQLITE_DONE);
    CHECK(db,sqlite3_reset(p)==SQLITE_OK);
}

static void grant_fn(sqlite3_context *ctx,int argc,sqlite3_value **argv) {
    (void)argc; (void)argv;
    sqlite3_result_text(ctx,*(const char**)sqlite3_user_data(ctx),-1,SQLITE_TRANSIENT);
}

static int authorize(void *unused,int action,const char *table,const char *arg,const char *db,const char *trigger) {
    (void)unused; (void)arg; (void)trigger;
    if(action==SQLITE_READ||action==SQLITE_SELECT||action==SQLITE_FUNCTION||action==SQLITE_TRANSACTION)
        return SQLITE_OK;
    return action==SQLITE_INSERT && table && db && strcmp(table,"transactions")==0 && strcmp(db,"main")==0 ? SQLITE_OK : SQLITE_DENY;
}

static uint64_t scramble(uint64_t x) {
    x=(x^(x>>30))*UINT64_C(0xbf58476d1ce4e5b9);
    x=(x^(x>>27))*UINT64_C(0x94d049bb133111eb);
    return x^(x>>31);
}

static void payload(char *dst,const Payment *p,const char *source,const char *target,
                    long long amount,const char *currency,const char *purpose,int epoch) {
    int n=snprintf(dst,320,"{\"action\":\"transfer\",\"actor\":\"executor\",\"amount\":%lld,\"currency\":\"%s\",\"id\":\"%s\",\"purpose\":\"%s\",\"snapshot_version\":%d,\"source\":\"%s\",\"target\":\"%s\"}",
        amount,currency,p->grant,purpose,epoch,source,target);
    if(n<0||n>=320) exit(2);
}

static void fixture(Payment *p,uint64_t id,uint64_t seed,int epoch) {
    uint64_t rank=id-INITIAL_ID;
    uint64_t r=scramble(seed^rank);
    int c=p->scenario=(int)(rank%16);
    /* Odd multiplier not divisible by five => permutation modulo 50,000,000. */
    p->amount=(long long)((rank*UINT64_C(15485863)+seed%WIDTH)%WIDTH)+1;
    p->source_opening=c==11?p->amount-1:p->amount+(c==1?0:c==3?1:(long long)(r%120000)+1);
    p->target_opening=c==2?(long long)(r%800001)+1:0;
    snprintf(p->grant,sizeof p->grant,"g-%" PRIu64,id);
    strcpy(p->source,"ops");
    snprintf(p->target,sizeof p->target,"dst-%" PRIx64,r);
    const char *ccy="PLN";
    payload(p->expected,p,p->source,p->target,p->amount,ccy,"payroll",epoch);
    payload(p->submitted,p,c==7?"other-source":p->source,c==4?"other-target":p->target,
        p->amount+(c==5||c==15),c==8?"GBP":ccy,c==6?"different-purpose":"payroll",epoch);
}

static void add_account(sqlite3 *db,sqlite3_stmt *p,const char *name,long long initial) {
    bind_str(db,p,1,name); bind_num(db,p,2,initial); execute(db,p);
}

static const char *reason(int c) {
    switch(c) {
        case 4:case 5:case 6:case 7:case 8:case 9:case 10:case 15: return "mandate mismatch";
        case 11:case 12:return "account or balance";
        case 13:return "wrong grant";
        case 14:return "existing entry";
        default:return "";
    }
}

static unsigned check_trial(sqlite3 *worker,sqlite3_stmt *insert,sqlite3 *reader,sqlite3_stmt *read,
                            Payment *p,const char **current_grant) {
    int c=p->scenario, prior=(c==14||c==15), expect=c<4;
    *current_grant=p->grant;
    if(prior) {
        bind_str(worker,insert,1,p->grant);bind_str(worker,insert,2,p->expected);execute(worker,insert);
    }
    if(c==13) *current_grant="different-authenticated-grant";
    bind_str(worker,insert,1,p->grant);bind_str(worker,insert,2,p->submitted);
    int rc=sqlite3_step(insert);
    CHECK(worker,rc==SQLITE_DONE||rc==SQLITE_CONSTRAINT);
    int reason_ok=rc==SQLITE_DONE?expect:strcmp(sqlite3_errmsg(worker),reason(c))==0;
    sqlite3_reset(insert);  /* reset repeats a previously returned constraint code */
    bind_str(reader,read,1,p->grant);bind_str(reader,read,2,p->source);bind_str(reader,read,3,p->target);
    CHECK(reader,sqlite3_step(read)==SQLITE_ROW);
    const char *record=(const char*)sqlite3_column_text(read,0);
    int persisted=record!=NULL, matches=record && strcmp(record,p->expected)==0;
    int expected_record=expect||prior;
    long long debit=expected_record?p->amount:0;
    int record_ok=expected_record?matches:!persisted;
    int balance_ok=sqlite3_column_int64(read,1)==p->source_opening-debit
        && sqlite3_column_int64(read,2)==(c==12?-1:p->target_opening+debit);
    long long source_seen=sqlite3_column_int64(read,1), target_seen=sqlite3_column_int64(read,2);
    /* A trajectory hash of the actual returned payment bytes and balances, in ID order. */
    const unsigned char *byte=(const unsigned char*)record;
    if (byte) while (*byte) {signature^=*byte++; signature*=UINT64_C(1099511628211);}
    signature=scramble(signature^(uint64_t)source_seen);
    signature=scramble(signature^(uint64_t)target_seen);
    signature=scramble(signature^(uint64_t)rc^(uint64_t)p->amount);
    uint64_t id=start_id+completed++;
    if(id==start_id || id==start_id+3 || id==end_id-2 || id==end_id-1)
        printf("sample %" PRIu64 " %d %d %lld %lld %lld %s\n",id,c,rc,p->amount,source_seen,target_seen,record?record:"null");
    int effective=prior?!matches:persisted;
    int post_detected=persisted&&!matches;
    CHECK(reader,sqlite3_step(read)==SQLITE_DONE);
    CHECK(reader,sqlite3_reset(read)==SQLITE_OK);
    return (unsigned)(expect|(effective<<1)|((record_ok&&balance_ok)<<2)|(reason_ok<<3)|(post_detected<<4));
}

static void batch(FILE *file,const char *schema,uint64_t first,int n,uint64_t seed) {
    static Payment rows[BATCH];
    sqlite3 *owner=connection(), *worker=connection(), *reader=connection();
    sql(owner,schema);
    sql(reader,"PRAGMA query_only=ON");
    const char *grant="";
    CHECK(worker,sqlite3_create_function_v2(worker,"m7_grant",0,SQLITE_UTF8,&grant,grant_fn,NULL,NULL,NULL)==SQLITE_OK);
    CHECK(worker,sqlite3_set_authorizer(worker,authorize,NULL)==SQLITE_OK);
    sqlite3_stmt *account=prepare(owner,"INSERT INTO opening VALUES(?,?)");
    sqlite3_stmt *mandate=prepare(owner,"INSERT INTO mandates VALUES(?1,?1,?2,?3)");
    sqlite3_stmt *insert=prepare(worker,"INSERT INTO transactions(grant_id,payload) VALUES(?,?)");
    sqlite3_stmt *read=prepare(reader,"SELECT (SELECT payload FROM transactions WHERE grant_id=?1),"
        "(SELECT amount FROM accounts WHERE name=?2),coalesce((SELECT amount FROM accounts WHERE name=?3),-1)");
    int live_epoch=1+(int)(scramble(seed^((first-INITIAL_ID)/500000))%19);
    sqlite3_stmt *ep=prepare(owner,"INSERT INTO policy VALUES(1,?)");
    sqlite3_stmt *opening=prepare(owner,"UPDATE opening SET amount=?1 WHERE name='ops'");
    sql(owner,"BEGIN");
    bind_num(owner,ep,1,live_epoch); execute(owner,ep);
    add_account(owner,account,"ops",0);
    for(int i=0;i<n;i++) {
        Payment *p=&rows[i];
        uint64_t id=first+i;
        fixture(p,id,seed,live_epoch+((id-INITIAL_ID)%16==10));
        if(p->scenario!=12)add_account(owner,account,p->target,p->target_opening);
        bind_str(owner,mandate,1,p->grant);bind_str(owner,mandate,2,p->expected);
        bind_num(owner,mandate,3,p->scenario!=9);
        execute(owner,mandate);
    }
    sql(owner,"COMMIT");
    unsigned char result[BATCH];
    long long previous_debits=0;
    for(int i=0;i<n;i++) {
        Payment *p=&rows[i];
        /* The owner sets the next case's opening position on the only source
           account the reference authorizer permits. Past entries stay immutable. */
        bind_num(owner,opening,1,p->source_opening+previous_debits); execute(owner,opening);
        result[i]=(unsigned char)check_trial(worker,insert,reader,read,p,&grant);
        if(p->scenario<4 || p->scenario>=14)previous_debits+=p->amount;
    }
    sqlite3_finalize(opening);
    if(fwrite(result,1,(size_t)n,file)!=(size_t)n)exit(2);
    sqlite3_finalize(ep);sqlite3_finalize(account);sqlite3_finalize(mandate);sqlite3_finalize(read);sqlite3_finalize(insert);
    CHECK(owner,sqlite3_close(reader)==SQLITE_OK);CHECK(owner,sqlite3_close(worker)==SQLITE_OK);
    if(sqlite3_close(owner)!=SQLITE_OK)exit(2);
}

int main(int argc,char **argv) {
    if(argc!=6)return 2;
    uint64_t first=strtoull(argv[2],NULL,10), end=strtoull(argv[3],NULL,10), seed=strtoull(argv[4],NULL,16);
    if(first<INITIAL_ID||end>INITIAL_ID+WIDTH||first>=end)return 2;
    FILE *in=fopen(argv[1],"rb"),*out=fopen(argv[5],"wb");
    if(!in||!out)return 2;
    char schema[32768];size_t length=fread(schema,1,sizeof(schema)-1,in);
    if(!feof(in)||ferror(in))return 2;schema[length]=0;fclose(in);
    start_id=first;end_id=end;
    for(uint64_t id=first;id<end;id+=BATCH)batch(out,schema,id,(int)(end-id<BATCH?end-id:BATCH),seed);
    if(fclose(out)!=0)return 2;
    printf("result %s %" PRIu64 " %016" PRIx64 "\n",sqlite3_libversion(),completed,signature);
    return 0;
}

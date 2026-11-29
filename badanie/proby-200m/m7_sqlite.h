/* Only the public SQLite C ABI used by the runner. Prefer the installed header. */
#if defined(__has_include) && __has_include(<sqlite3.h>)
#include <sqlite3.h>
#else
typedef struct sqlite3 sqlite3;
typedef struct sqlite3_stmt sqlite3_stmt;
typedef struct sqlite3_context sqlite3_context;
typedef struct sqlite3_value sqlite3_value;
typedef long long sqlite3_int64;
extern int sqlite3_open_v2(const char*,sqlite3**,int,const char*);
extern int sqlite3_close(sqlite3*);
extern const char *sqlite3_libversion(void);
extern const char *sqlite3_errmsg(sqlite3*);
extern int sqlite3_exec(sqlite3*,const char*,int(*)(void*,int,char**,char**),void*,char**);
extern int sqlite3_prepare_v2(sqlite3*,const char*,int,sqlite3_stmt**,const char**);
extern int sqlite3_step(sqlite3_stmt*);
extern int sqlite3_reset(sqlite3_stmt*);
extern int sqlite3_finalize(sqlite3_stmt*);
extern int sqlite3_bind_text(sqlite3_stmt*,int,const char*,int,void(*)(void*));
extern int sqlite3_bind_int64(sqlite3_stmt*,int,sqlite3_int64);
extern sqlite3_int64 sqlite3_column_int64(sqlite3_stmt*,int);
extern const unsigned char *sqlite3_column_text(sqlite3_stmt*,int);
extern void *sqlite3_user_data(sqlite3_context*);
extern void sqlite3_result_text(sqlite3_context*,const char*,int,void(*)(void*));
extern int sqlite3_create_function_v2(sqlite3*,const char*,int,int,void*,void(*)(sqlite3_context*,int,sqlite3_value**),void(*)(sqlite3_context*,int,sqlite3_value**),void(*)(sqlite3_context*),void(*)(void*));
extern int sqlite3_set_authorizer(sqlite3*,int(*)(void*,int,const char*,const char*,const char*,const char*),void*);
#define SQLITE_OK 0
#define SQLITE_DENY 1
#define SQLITE_CONSTRAINT 19
#define SQLITE_INSERT 18
#define SQLITE_READ 20
#define SQLITE_SELECT 21
#define SQLITE_TRANSACTION 22
#define SQLITE_FUNCTION 31
#define SQLITE_ROW 100
#define SQLITE_DONE 101
#define SQLITE_UTF8 1
#define SQLITE_OPEN_READWRITE 2
#define SQLITE_OPEN_CREATE 4
#define SQLITE_OPEN_URI 64
#define SQLITE_OPEN_NOMUTEX 32768
#define SQLITE_TRANSIENT ((void(*)(void*))-1)
#endif

#ifndef MOCK_CJSON_H
#define MOCK_CJSON_H

#include <stdbool.h>

typedef enum {
    cJSON_Invalid = 0,
    cJSON_False   = 1,
    cJSON_True    = 2,
    cJSON_NULL    = 4,
    cJSON_Number  = 8,
    cJSON_String  = 16,
    cJSON_Array   = 32,
    cJSON_Object  = 64
} cJSON_Type;

typedef struct cJSON {
    struct cJSON *next;
    struct cJSON *child;
    int           type;
    char         *valuestring;
    int           valueint;
    double        valuedouble;
    char         *string;
} cJSON;

cJSON *cJSON_Parse(const char *value);
char  *cJSON_PrintUnformatted(const cJSON *item);
void   cJSON_Delete(cJSON *item);

cJSON *cJSON_CreateObject(void);
cJSON *cJSON_CreateArray(void);
cJSON *cJSON_CreateNumber(double num);
cJSON *cJSON_CreateString(const char *string);
cJSON *cJSON_CreateBool(bool b);
cJSON *cJSON_CreateNull(void);

cJSON *cJSON_AddObjectToObject(cJSON *object, const char *name);
cJSON *cJSON_AddArrayToObject(cJSON *object, const char *name);
cJSON *cJSON_AddStringToObject(cJSON *object, const char *name, const char *string);
cJSON *cJSON_AddNumberToObject(cJSON *object, const char *name, double number);
cJSON *cJSON_AddBoolToObject(cJSON *object, const char *name, bool b);
cJSON *cJSON_AddNullToObject(cJSON *object, const char *name);
bool   cJSON_AddItemToObject(cJSON *object, const char *string, cJSON *item);
bool   cJSON_AddItemToArray(cJSON *array, cJSON *item);

cJSON *cJSON_GetObjectItemCaseSensitive(const cJSON *object, const char *string);
bool   cJSON_IsNumber(const cJSON *item);
bool   cJSON_IsString(const cJSON *item);
bool   cJSON_IsBool(const cJSON *item);
bool   cJSON_IsTrue(const cJSON *item);

#endif

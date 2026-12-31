#include "board.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "cJSON.h"

static const char *const STATUS[] = {"todo", "doing", "done"};
static const char *const PRIORITY[] = {"low", "normal", "high"};
static const char *const ICONS[] = {"clear", "partly", "cloudy", "rain", "thunder", "snow", "fog"};

// ---------- JSON 取值：字段缺失或类型不对都返回 false ----------

static bool get_int(const cJSON *o, const char *key, int64_t min, int64_t max, int64_t *out)
{
    const cJSON *v = cJSON_GetObjectItemCaseSensitive(o, key);
    if (!cJSON_IsNumber(v) || !(v->valuedouble >= min && v->valuedouble <= max)) return false;
    *out = (int64_t)llround(v->valuedouble);
    return true;
}

#define GET_INT(o, key, min, max, field)            \
    ({                                              \
        int64_t v_;                                 \
        bool ok_ = get_int(o, key, min, max, &v_);  \
        if (ok_) (field) = v_;                      \
        ok_;                                        \
    })

static bool get_text(const cJSON *o, const char *key, char *out, size_t size)
{
    const char *s = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(o, key));
    if (!s) return false;
    board_copy_text(out, size, s);
    return true;
}

static bool get_enum(const cJSON *o, const char *key, const char *const *names, int count, int *out)
{
    const char *s = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(o, key));
    for (int i = 0; s && i < count; i++) {
        if (strcmp(s, names[i]) == 0) {
            *out = i;
            return true;
        }
    }
    return false;
}

static bool is_null(const cJSON *o, const char *key)
{
    return cJSON_IsNull(cJSON_GetObjectItemCaseSensitive(o, key));
}

// ---------- 解析 ----------

static bool parse_task(const cJSON *o, task_t *t)
{
    memset(t, 0, sizeof *t);
    int status, priority;
    if (!GET_INT(o, "id", 1, INT32_MAX, t->id) || !get_text(o, "title", t->title, sizeof t->title) ||
        !get_enum(o, "status", STATUS, 3, &status) || !get_enum(o, "priority", PRIORITY, 3, &priority)) {
        return false;
    }
    if (!is_null(o, "assigneeId") && !GET_INT(o, "assigneeId", 1, INT32_MAX, t->assignee)) return false;
    if (!is_null(o, "dueDate") && !get_text(o, "dueDate", t->due, sizeof t->due)) return false;
    if (!t->title[0]) strcpy(t->title, "（只有表情的任务）");
    t->status = status;
    t->priority = priority;
    return true;
}

static bool parse_member(const cJSON *o, member_t *m)
{
    memset(m, 0, sizeof *m);
    const char *color = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(o, "color"));
    if (!GET_INT(o, "id", 1, INT32_MAX, m->id) || !get_text(o, "nickname", m->nickname, sizeof m->nickname) ||
        !color || color[0] != '#') {
        return false;
    }
    m->color = strtoul(color + 1, NULL, 16) & 0xFFFFFF;
    return true;
}

static bool parse_weather(const cJSON *o, weather_t *w)
{
    memset(w, 0, sizeof *w);
    const char *state = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(o, "state"));
    if (!state) return false;
    if (strcmp(state, "unconfigured") == 0) {
        w->state = WEATHER_UNCONFIGURED;
        return true;
    }
    if (strcmp(state, "error") == 0) {
        w->state = WEATHER_ERROR;
        return get_text(o, "message", w->message, sizeof w->message);
    }
    const cJSON *wind = cJSON_GetObjectItemCaseSensitive(o, "wind");
    int icon;
    if (!get_text(o, "city", w->city, sizeof w->city) ||
        !get_text(o, "description", w->description, sizeof w->description) ||
        !GET_INT(o, "temp", -100, 100, w->temp) || !GET_INT(o, "feelsLike", -100, 100, w->feels_like) ||
        !GET_INT(o, "humidity", 0, 100, w->humidity) || !cJSON_IsNumber(wind) ||
        !get_enum(o, "icon", ICONS, WX_COUNT, &icon)) {
        return false;
    }
    w->state = WEATHER_OK;
    w->stale = cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(o, "stale"));
    w->wind = wind->valuedouble;
    w->icon = icon;
    const cJSON *d;
    cJSON_ArrayForEach(d, cJSON_GetObjectItemCaseSensitive(o, "days"))
    {
        if (w->day_count == 5) break;
        weather_day_t *day = &w->days[w->day_count++];
        if (!GET_INT(d, "weekday", 0, 6, day->weekday) || !GET_INT(d, "min", -100, 100, day->min) ||
            !GET_INT(d, "max", -100, 100, day->max) || !GET_INT(d, "pop", 0, 100, day->pop) ||
            !get_enum(d, "icon", ICONS, WX_COUNT, &icon)) {
            return false;
        }
        day->icon = icon;
    }
    return true;
}

static bool parse_calendar(const cJSON *o, calendar_t *c)
{
    memset(c, 0, sizeof *c);
    const cJSON *today = cJSON_GetObjectItemCaseSensitive(o, "today");
    const cJSON *month = cJSON_GetObjectItemCaseSensitive(o, "month");
    if (!get_text(today, "date", c->today, sizeof c->today) || !GET_INT(today, "weekday", 0, 6, c->weekday) ||
        !get_text(today, "lunarYear", c->lunar_year, sizeof c->lunar_year) ||
        !get_text(today, "lunarDate", c->lunar_date, sizeof c->lunar_date) ||
        !GET_INT(month, "year", 1900, 2099, c->year) || !GET_INT(month, "month", 1, 12, c->month) ||
        !GET_INT(month, "firstWeekday", 0, 6, c->first_weekday)) {
        return false;
    }
    const cJSON *it;
    cJSON_ArrayForEach(it, cJSON_GetObjectItemCaseSensitive(today, "labels"))
    {
        size_t used = strlen(c->labels);
        if (cJSON_IsString(it) && used + strlen(it->valuestring) + 2 <= sizeof c->labels) {
            snprintf(c->labels + used, sizeof c->labels - used, "%s%s", used ? " " : "", it->valuestring);
        }
    }
    cJSON_ArrayForEach(it, cJSON_GetObjectItemCaseSensitive(month, "days"))
    {
        if (c->day_count == 31) return false;
        cal_day_t *day = &c->days[c->day_count++];
        if (!get_text(it, "l", day->label, sizeof day->label)) return false;
        day->festival = cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(it, "f"));
        const char *h = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(it, "h"));
        day->holiday = h ? h[0] : 0;
    }
    return c->day_count >= 28;
}

static bool parse_clock(const cJSON *o, board_t *b, uint32_t now_ms)
{
    if (!GET_INT(o, "now", 0, INT64_C(1) << 40, b->server_now) || !GET_INT(o, "tz", -900, 900, b->tz_minutes)) {
        return false;
    }
    b->server_now_at_ms = now_ms;
    return true;
}

// ---------- 模型 ----------

void board_init(board_t *b)
{
    memset(b, 0, sizeof *b);
    b->next_ref = 1;
}

static task_t *find_task(board_t *b, int32_t id)
{
    for (int i = 0; i < b->task_count; i++) {
        if (b->tasks[i].id == id) return &b->tasks[i];
    }
    return NULL;
}

const member_t *board_member(const board_t *b, int32_t id)
{
    for (int i = 0; i < b->member_count; i++) {
        if (b->members[i].id == id) return &b->members[i];
    }
    return NULL;
}

static int compare_tasks(const void *pa, const void *pb)
{
    const task_t *a = pa, *b = pb;
    int diff = (a->status == ST_DONE) - (b->status == ST_DONE);
    if (!diff) diff = !a->due[0] - !b->due[0];
    if (!diff) diff = strcmp(a->due, b->due);
    if (!diff) diff = (int)b->priority - (int)a->priority;
    return diff ? diff : (a->id > b->id) - (a->id < b->id);
}

void board_sort(board_t *b)
{
    qsort(b->tasks, b->task_count, sizeof b->tasks[0], compare_tasks);
}

static board_result_t apply_snapshot(board_t *b, const cJSON *o, uint32_t now_ms)
{
    int64_t version;
    if (!get_int(o, "v", 1, 1, &version)) return BOARD_BAD_MESSAGE;

    // board_t 有二十多 KB，不能放栈上；全部解析成功才替换
    board_t *n = malloc(sizeof *n);
    if (!n) return BOARD_NEED_SYNC;
    board_init(n);
    n->next_ref = b->next_ref;
    n->synced = true;
    bool ok = GET_INT(o, "rev", 0, INT32_MAX, n->rev) && parse_clock(o, n, now_ms) &&
              parse_calendar(cJSON_GetObjectItemCaseSensitive(o, "calendar"), &n->calendar) &&
              parse_weather(cJSON_GetObjectItemCaseSensitive(o, "weather"), &n->weather);
    const cJSON *it;
    cJSON_ArrayForEach(it, cJSON_GetObjectItemCaseSensitive(o, "members"))
    {
        if (n->member_count < BOARD_MAX_MEMBERS) ok = ok && parse_member(it, &n->members[n->member_count++]);
    }
    cJSON_ArrayForEach(it, cJSON_GetObjectItemCaseSensitive(o, "tasks"))
    {
        if (n->task_count < BOARD_MAX_TASKS) ok = ok && parse_task(it, &n->tasks[n->task_count++]);
    }
    if (ok) {
        *b = *n;
        board_sort(b);
    }
    free(n);
    return ok ? BOARD_CHANGED : BOARD_BAD_MESSAGE;
}

static board_result_t apply_ack(board_t *b, const cJSON *o)
{
    int64_t ref;
    if (!get_int(o, "ref", 0, INT32_MAX, &ref)) return BOARD_BAD_MESSAGE;
    for (int i = 0; i < b->task_count; i++) {
        task_t *t = &b->tasks[i];
        if (!t->pending || t->ref != ref) continue;
        t->pending = false;
        if (cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(o, "ok"))) return BOARD_CHANGED;
        t->status = t->confirmed;
        if (!get_text(o, "error", b->notice, sizeof b->notice)) strcpy(b->notice, "没改成功");
        return BOARD_CHANGED;
    }
    return BOARD_UNCHANGED;
}

static board_result_t apply_change(board_t *b, const char *type, const cJSON *o)
{
    const cJSON *task = cJSON_GetObjectItemCaseSensitive(o, "task");
    const cJSON *member = cJSON_GetObjectItemCaseSensitive(o, "member");
    int32_t id = 0;
    if (strcmp(type, "task.upsert") == 0) {
        task_t parsed;
        if (!parse_task(task, &parsed)) return BOARD_BAD_MESSAGE;
        task_t *slot = find_task(b, parsed.id);
        if (!slot) {
            if (b->task_count == BOARD_MAX_TASKS) return BOARD_NEED_SYNC;
            slot = &b->tasks[b->task_count++];
        } else if (slot->pending && slot->status != parsed.status) {
            // 别人的修改先到，自己的还在路上：保留本地显示，等 ack
            parsed.confirmed = parsed.status;
            parsed.status = slot->status;
            parsed.pending = true;
            parsed.ref = slot->ref;
            parsed.deadline_ms = slot->deadline_ms;
        }
        *slot = parsed;
    } else if (strcmp(type, "member.upsert") == 0) {
        member_t parsed;
        if (!parse_member(member, &parsed)) return BOARD_BAD_MESSAGE;
        member_t *slot = (member_t *)board_member(b, parsed.id);
        if (!slot && b->member_count < BOARD_MAX_MEMBERS) slot = &b->members[b->member_count++];
        if (slot) *slot = parsed;
    } else if (!GET_INT(o, "id", 1, INT32_MAX, id)) {
        return BOARD_BAD_MESSAGE;
    } else if (strcmp(type, "task.delete") == 0) {
        task_t *t = find_task(b, id);
        if (t) {
            memmove(t, t + 1, (size_t)(&b->tasks[b->task_count] - (t + 1)) * sizeof *t);
            b->task_count--;
        }
    } else {
        member_t *m = (member_t *)board_member(b, id);
        if (m) {
            memmove(m, m + 1, (size_t)(&b->members[b->member_count] - (m + 1)) * sizeof *m);
            b->member_count--;
        }
        for (int i = 0; i < b->task_count; i++) {
            if (b->tasks[i].assignee == id) b->tasks[i].assignee = 0;
        }
    }
    return BOARD_CHANGED;
}

static board_result_t handle(board_t *b, const cJSON *o, uint32_t now_ms)
{
    const char *t = cJSON_GetStringValue(cJSON_GetObjectItemCaseSensitive(o, "t"));
    if (!t) return BOARD_BAD_MESSAGE;
    if (strcmp(t, "snapshot") == 0) return apply_snapshot(b, o, now_ms);
    if (!b->synced) return BOARD_UNCHANGED;  // 快照会带上这些变化
    if (strcmp(t, "ack") == 0) return apply_ack(b, o);
    if (strcmp(t, "weather") == 0) {
        weather_t w;
        if (!parse_weather(cJSON_GetObjectItemCaseSensitive(o, "weather"), &w)) return BOARD_BAD_MESSAGE;
        b->weather = w;
        return BOARD_CHANGED;
    }
    // 只在跨天时推送；昨天完成的任务也该消失了，直接要一份新快照
    if (strcmp(t, "calendar") == 0) return BOARD_NEED_SYNC;

    static const char *const CHANGES[] = {"task.upsert", "task.delete", "member.upsert", "member.delete"};
    for (int i = 0; i < 4; i++) {
        if (strcmp(t, CHANGES[i]) != 0) continue;
        int64_t rev;
        if (!get_int(o, "rev", 0, INT32_MAX, &rev)) return BOARD_BAD_MESSAGE;
        if (rev <= b->rev) return BOARD_UNCHANGED;
        if (rev != b->rev + 1) return BOARD_NEED_SYNC;
        board_result_t r = apply_change(b, t, o);
        if (r == BOARD_CHANGED) b->rev = rev;
        return r;
    }
    return BOARD_UNCHANGED;  // 以后新增的消息类型
}

board_result_t board_handle(board_t *b, const char *json, size_t len, uint32_t now_ms)
{
    cJSON *o = cJSON_ParseWithLength(json, len);
    if (!o) return BOARD_BAD_MESSAGE;
    board_result_t r = handle(b, o, now_ms);
    cJSON_Delete(o);
    return r;
}

bool board_toggle(board_t *b, int32_t id, uint32_t now_ms, char *out, size_t out_size)
{
    task_t *t = find_task(b, id);
    if (!t || t->pending) return false;
    t->confirmed = t->status;
    t->status = t->status == ST_DONE ? ST_TODO : ST_DONE;
    t->pending = true;
    t->ref = b->next_ref++;
    t->deadline_ms = now_ms + BOARD_ACK_TIMEOUT_MS;
    snprintf(out, out_size, "{\"t\":\"task.setStatus\",\"ref\":%ld,\"id\":%ld,\"status\":\"%s\"}", (long)t->ref, (long)id,
             STATUS[t->status]);
    return true;
}

bool board_expire(board_t *b, uint32_t now_ms)
{
    bool reverted = false;
    for (int i = 0; i < b->task_count; i++) {
        task_t *t = &b->tasks[i];
        if (!t->pending || (int32_t)(now_ms - t->deadline_ms) < 0) continue;
        t->pending = false;
        t->status = t->confirmed;
        reverted = true;
    }
    if (reverted) strcpy(b->notice, "服务器没有回应，已还原");
    return reverted;
}

bool board_clock(const board_t *b, uint32_t now_ms, int *hour, int *minute)
{
    if (!b->synced) return false;
    int64_t local = b->server_now + (now_ms - b->server_now_at_ms) / 1000 + (int64_t)b->tz_minutes * 60;
    int32_t seconds = (int32_t)(local % 86400);
    *hour = seconds / 3600;
    *minute = seconds / 60 % 60;
    return true;
}

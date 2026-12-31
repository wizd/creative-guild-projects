#include "setup_page.h"

#include <string.h>

#include "board.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "events.h"
#include "settings.h"

#define MAX_BODY 1600  // 四个字段全部百分号编码后的上限

static const char *TAG = "setup";

#define PAGE(body)                                                                                         \
    "<!doctype html><html lang=zh-CN><meta charset=utf-8>"                                                 \
    "<meta name=viewport content='width=device-width,initial-scale=1'><title>设置看板屏</title><style>"    \
    "body{font:17px/1.5 system-ui,sans-serif;max-width:26em;margin:0 auto;padding:24px;background:#eef2ef;" \
    "color:#17211f}label{display:block;margin:16px 0;font-size:14px;color:#54635e}input,button{box-sizing:" \
    "border-box;width:100%;font:inherit;font-size:17px;min-height:46px;padding:0 12px;border:1px solid "    \
    "#cdd7d1;border-radius:8px;background:#fff;color:#17211f}button{background:#186a5a;color:#fff;border:0;" \
    "font-weight:600}</style>" body "</html>"

static const char FORM[] = PAGE(
    "<h1>设置看板屏</h1><form method=post action=/save>"
    "<label>WiFi 名称（只支持 2.4 GHz）<input name=ssid maxlength=32 required autocapitalize=none></label>"
    "<label>WiFi 密码<input name=password type=password maxlength=63 autocomplete=off></label>"
    "<label>看板服务器地址<input name=server type=url maxlength=128 required "
    "placeholder='http://192.168.1.10:3000'></label>"
    "<label>设备令牌（服务器 .env 里的 DEVICE_TOKEN）<input name=token maxlength=128 required "
    "autocomplete=off autocapitalize=none></label><button>保存并重启</button></form>");
static const char SAVED[] = PAGE("<h1>已保存</h1><p>屏幕正在重启，连上后会显示任务。可以关掉这个页面了。</p>");
static const char INVALID[] = PAGE("<h1>没有保存</h1><p>有一项填得不对。服务器地址要以 http:// 或 https:// 开头，"
                                   "后面只写主机名和端口；WiFi 密码至少 8 位，没有密码就留空。</p>"
                                   "<p><a href=/>返回修改</a></p>");

static esp_err_t send_page(httpd_req_t *req, const char *html)
{
    events_post(EV_SETUP_ACTIVITY);
    httpd_resp_set_type(req, "text/html; charset=utf-8");
    return httpd_resp_send(req, html, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t get_form(httpd_req_t *req) { return send_page(req, FORM); }

static bool parse(const char *body, settings_t *s)
{
    char url[192];
    memset(s, 0, sizeof *s);
    size_t password = 0;
    bool ok = board_form_field(body, "ssid", s->ssid, sizeof s->ssid) && s->ssid[0] &&
              board_form_field(body, "password", s->password, sizeof s->password) &&
              board_form_field(body, "server", s->server, sizeof s->server) &&
              board_ws_url(s->server, url, sizeof url) &&
              board_form_field(body, "token", s->token, sizeof s->token) && s->token[0];
    password = strlen(s->password);
    return ok && (password == 0 || password >= 8);
}

static esp_err_t post_save(httpd_req_t *req)
{
    char body[MAX_BODY + 1];
    if (req->content_len > MAX_BODY) return httpd_resp_send_err(req, HTTPD_413_CONTENT_TOO_LARGE, NULL);
    size_t got = 0;
    while (got < req->content_len) {
        int n = httpd_req_recv(req, body + got, req->content_len - got);
        if (n <= 0) return ESP_FAIL;
        got += n;
    }
    body[got] = 0;

    settings_t s;
    if (!parse(body, &s)) {
        httpd_resp_set_status(req, "400 Bad Request");
        return send_page(req, INVALID);
    }
    settings_save(&s);
    ESP_LOGI(TAG, "已保存，服务器 %s", s.server);
    esp_err_t err = send_page(req, SAVED);
    events_post(EV_SETUP_SAVED);
    return err;
}

void setup_page_start(void)
{
    httpd_handle_t server;
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.stack_size = 8192;
    config.lru_purge_enable = true;
    ESP_ERROR_CHECK(httpd_start(&server, &config));
    const httpd_uri_t form = {.uri = "/", .method = HTTP_GET, .handler = get_form};
    const httpd_uri_t save = {.uri = "/save", .method = HTTP_POST, .handler = post_save};
    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &form));
    ESP_ERROR_CHECK(httpd_register_uri_handler(server, &save));
}

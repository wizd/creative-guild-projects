#include "mqtt.h"
#include <string.h>
#include "esp_app_desc.h"
#include "esp_crt_bundle.h"
#include "esp_log.h"
#include "mqtt_client.h"
#include "net.h"
#include "settings.h"
#include "state.h"

static const char *TAG = "mqtt";
static esp_mqtt_client_handle_t client;
static volatile bool up;
static char status_topic[80];

bool mqtt_up(void) { return up; }

static void send(const char *suffix, const sbuf_t *b, bool retain)
{
    char topic[80];
    snprintf(topic, sizeof topic, "%s/%s", settings.mqtt_topic, suffix);
    if (b->ok && b->len) esp_mqtt_client_enqueue(client, topic, b->p, (int)b->len, 0, retain, true);
}

static void announce(void)
{
    esp_mqtt_client_enqueue(client, status_topic, "online", 0, 1, 1, true);
    if (!settings.ha_discovery) return;
    char topic[96], url[64], *msg = malloc(1024);
    if (!msg) return;
    snprintf(url, sizeof url, "http://%s.local/", settings.hostname);
    const device_info_t d = {device_id, device_id, settings.mqtt_topic, esp_app_get_description()->version, url};
    int expire = settings.mqtt_interval * 3 + 10;
    for (int i = 0; i < HA_ENTITY_COUNT; i++) {
        sbuf_t t, m;
        sb_init(&t, topic, sizeof topic);
        payload_ha_topic(&t, &d, i);
        sb_init(&m, msg, 1024);
        payload_ha_config(&m, &d, i, expire);
        if (t.ok && m.ok) esp_mqtt_client_enqueue(client, topic, msg, (int)m.len, 1, 1, true);
        else ESP_LOGE(TAG, "discovery payload %d too long", i);
    }
    free(msg);
}

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (id == MQTT_EVENT_CONNECTED) {
        ESP_LOGI(TAG, "connected");
        announce();
        up = true;
    } else if (id == MQTT_EVENT_DISCONNECTED) {
        if (up) ESP_LOGW(TAG, "disconnected");
        up = false;
    }
}

void mqtt_start(void)
{
    if (!settings.mqtt_uri[0]) return;
    snprintf(status_topic, sizeof status_topic, "%s/status", settings.mqtt_topic);
    const bool tls = strncmp(settings.mqtt_uri, "mqtts", 5) == 0 || strncmp(settings.mqtt_uri, "wss", 3) == 0;
    const esp_mqtt_client_config_t c = {
        .broker.address.uri = settings.mqtt_uri,
        .broker.verification.crt_bundle_attach = tls ? esp_crt_bundle_attach : NULL,
        .credentials = {
            .client_id = device_id,
            .username = settings.mqtt_user[0] ? settings.mqtt_user : NULL,
            .authentication.password = settings.mqtt_pass[0] ? settings.mqtt_pass : NULL,
        },
        .session = {
            .keepalive = 60,
            .last_will = {.topic = status_topic, .msg = "offline", .qos = 1, .retain = 1},
        },
        .buffer.out_size = 1536,
        .outbox.limit = 16 * 1024,
    };
    client = esp_mqtt_client_init(&c);
    if (!client) {
        ESP_LOGE(TAG, "bad configuration");
        return;
    }
    esp_mqtt_client_register_event(client, ESP_EVENT_ANY_ID, on_event, NULL);
    esp_mqtt_client_start(client);
}

bool mqtt_publish(const sample_t *s)
{
    if (!up) return false;
    char m[480];
    sbuf_t b;
    sb_init(&b, m, sizeof m);
    sb_printf(&b, "{");
    payload_sample_fields(&b, s, settings.aqi_us ? AQI_US : AQI_CN);
    sb_printf(&b, ",\"rssi\":%d,\"uptime\":%lu}", net_rssi(), (unsigned long)uptime_s());
    send("state", &b, false);
    if (settings.influx) {
        sb_init(&b, m, sizeof m);
        payload_influx(&b, device_id, s);
        send("influx", &b, false);
    }
    return true;
}

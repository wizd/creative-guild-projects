/* QEMU has no Wi-Fi model; its OpenCores Ethernet MAC gives lwIP a real network instead. */
#include "esp_eth.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_system.h"
#include "net.h"
#include "settings.h"

static volatile bool up;
static char ip[16] = "0.0.0.0";
static esp_eth_handle_t eth;

bool net_up(void) { return up; }
bool net_ap_active(void) { return false; }
const char *net_ip(void) { return ip; }
const char *net_ssid(void) { return "QEMU-Ethernet"; }
int net_rssi(void) { return 0; }

/* QEMU does not reset open_eth on RTC_SW_CPU_RST; stop DMA before esp_restart() so incoming frames
 * during the next boot cannot overwrite DRAM before net_start() re-initializes the descriptors. */
static void stop_eth(void)
{
    if (eth) esp_eth_stop(eth);
}

static void on_ip(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    const ip_event_got_ip_t *e = data;
    snprintf(ip, sizeof ip, IPSTR, IP2STR(&e->ip_info.ip));
    up = true;
    ESP_LOGI("net", "QEMU got ip %s", ip);
}

void net_start(void)
{
    const esp_netif_config_t nc = ESP_NETIF_DEFAULT_ETH();
    esp_netif_t *netif = esp_netif_new(&nc);
    const eth_mac_config_t mc = ETH_MAC_DEFAULT_CONFIG();
    eth_phy_config_t pc = ETH_PHY_DEFAULT_CONFIG();
    pc.autonego_timeout_ms = 100;
    esp_eth_mac_t *mac = esp_eth_mac_new_openeth(&mc);
    esp_eth_phy_t *phy = esp_eth_phy_new_dp83848(&pc);
    const esp_eth_config_t ec = ETH_DEFAULT_CONFIG(mac, phy);
    ESP_ERROR_CHECK(esp_eth_driver_install(&ec, &eth));
    ESP_ERROR_CHECK(esp_netif_attach(netif, esp_eth_new_netif_glue(eth)));
    ESP_ERROR_CHECK(esp_netif_set_hostname(netif, settings.hostname));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_ETH_GOT_IP, on_ip, NULL));
    ESP_ERROR_CHECK(esp_register_shutdown_handler(stop_eth));
    ESP_ERROR_CHECK(esp_eth_start(eth));
}

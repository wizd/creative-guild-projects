idf_component_register(
  SRCS "main.cpp"
  INCLUDE_DIRS "."
  REQUIRES meter_core driver esp_http_server mqtt nvs_flash esp_wifi esp_netif esp_event
)

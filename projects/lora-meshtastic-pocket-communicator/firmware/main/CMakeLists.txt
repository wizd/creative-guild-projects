idf_component_register(
  SRCS "main.cpp"
  INCLUDE_DIRS "."
  REQUIRES mesh_crypto mesh_protocol mesh_router epd_ui kbd_matrix lora_sx1262 power_mgr nvs_flash driver esp_timer
)

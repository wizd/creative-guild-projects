#ifndef CAMERA_MGR_H
#define CAMERA_MGR_H

#include "esp_camera.h"
#include "esp_err.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Initialize OV2640 camera + flash LED PWM (LEDC). */
esp_err_t camera_mgr_init(void);

/** Returns true if camera sensor initialized successfully. */
bool camera_mgr_is_ready(void);

/** Set flash LED fill-light duty (0..100%). */
esp_err_t camera_mgr_set_flash_pct(uint8_t pct);

/** Acquire a JPEG frame buffer (mutex-guarded). Caller must release with camera_mgr_fb_return(). */
camera_fb_t *camera_mgr_fb_get(bool auto_flash);

/** Release a frame buffer acquired via camera_mgr_fb_get(). */
void camera_mgr_fb_return(camera_fb_t *fb);

/** Adjust JPEG quality (10..63, lower = higher quality) and frame size. */
esp_err_t camera_mgr_set_quality(int jpeg_quality);

#ifdef __cplusplus
}
#endif

#endif /* CAMERA_MGR_H */

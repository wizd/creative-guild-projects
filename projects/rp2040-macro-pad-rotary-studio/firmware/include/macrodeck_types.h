#ifndef MACRODECK_TYPES_H
#define MACRODECK_TYPES_H

#include <stdbool.h>
#include <stdint.h>
#include "board_pins.h"

#define MD_FW_VER_MAJOR    1
#define MD_FW_VER_MINOR    0
#define MD_FW_VER_PATCH    0
#define MD_HW_REV          1

/* Action Types */
typedef enum {
    MD_ACT_NONE        = 0,
    MD_ACT_KEYCODE     = 1, /* mods = HID modifier mask, code = USB HID keycode */
    MD_ACT_CONSUMER    = 2, /* code/extra = 16-bit Consumer Control usage (LE) */
    MD_ACT_MACRO       = 3, /* code = macro slot index 0..15 */
    MD_ACT_LAYER_SET   = 4, /* code = target layer 0..3 */
    MD_ACT_LAYER_CYCLE = 5  /* cycles layer +1 mod 4 */
} md_action_type_t;

/* HID Modifier Bitmask */
#define MD_MOD_LCTRL   0x01
#define MD_MOD_LSHIFT  0x02
#define MD_MOD_LALT    0x04
#define MD_MOD_LGUI    0x08
#define MD_MOD_RCTRL   0x10
#define MD_MOD_RSHIFT  0x20
#define MD_MOD_RALT    0x40
#define MD_MOD_RGUI    0x80

/* Common USB HID Consumer Usages */
#define MD_CONS_PLAY_PAUSE 0x00CD
#define MD_CONS_NEXT_TRACK 0x00B5
#define MD_CONS_PREV_TRACK 0x00B6
#define MD_CONS_MUTE       0x00E2
#define MD_CONS_VOL_UP     0x00E9
#define MD_CONS_VOL_DOWN   0x00EA
#define MD_CONS_BRIGHT_UP  0x006F
#define MD_CONS_BRIGHT_DN  0x0070

typedef struct {
    uint8_t type;   /* md_action_type_t */
    uint8_t mods;   /* HID modifier bitmask */
    uint8_t code;   /* HID keycode / macro slot / consumer low byte / layer */
    uint8_t extra;  /* consumer high byte / flags */
} md_action_t;

typedef struct {
    md_action_t cw;
    md_action_t ccw;
    md_action_t press;
} md_encoder_map_t;

typedef enum {
    MD_RGB_OFF          = 0,
    MD_RGB_STATIC       = 1,
    MD_RGB_LAYER_ACCENT = 2,
    MD_RGB_BREATHING    = 3,
    MD_RGB_REACTIVE     = 4,
    MD_RGB_RAINBOW      = 5
} md_rgb_mode_t;

typedef struct {
    uint8_t r;
    uint8_t g;
    uint8_t b;
} md_rgb_color_t;

typedef struct {
    uint8_t        mode;
    uint8_t        brightness; /* 0..255 */
    uint8_t        speed;      /* 1..255 */
    uint8_t        hue;        /* 0..255 */
    uint8_t        sat;        /* 0..255 */
    md_rgb_color_t per_key[MD_NUM_LEDS];
} md_rgb_config_t;

typedef struct {
    uint8_t len;
    char    text[MD_MACRO_MAX_LEN];
} md_macro_slot_t;

typedef struct {
    uint8_t          active_layer;
    md_action_t      keys[MD_NUM_LAYERS][MD_NUM_KEYS];
    md_encoder_map_t encoders[MD_NUM_LAYERS][MD_NUM_ENCODERS];
    md_rgb_config_t  rgb;
    md_macro_slot_t  macros[MD_NUM_MACROS];
} md_config_t;

/* WebHID 64-Byte Binary Protocol Constants */
#define MD_PROTO_MAGIC_REQ    0x4D /* 'M' */
#define MD_PROTO_MAGIC_RESP   0x44 /* 'D' */
#define MD_PROTO_VERSION      0x01
#define MD_PROTO_HEADER_LEN   6
#define MD_PROTO_MAX_PAYLOAD  56

typedef enum {
    MD_CMD_GET_INFO      = 0x01,
    MD_CMD_GET_KEYMAP    = 0x02,
    MD_CMD_SET_KEYMAP    = 0x03,
    MD_CMD_GET_ENCODER   = 0x04,
    MD_CMD_SET_ENCODER   = 0x05,
    MD_CMD_GET_RGB       = 0x06,
    MD_CMD_SET_RGB       = 0x07,
    MD_CMD_GET_MACRO     = 0x08,
    MD_CMD_SET_MACRO     = 0x09,
    MD_CMD_SET_LAYER     = 0x0A,
    MD_CMD_SAVE_FLASH    = 0x0B,
    MD_CMD_FACTORY_RESET = 0x0C
} md_webhid_cmd_t;

typedef enum {
    MD_STATUS_OK         = 0x00,
    MD_STATUS_ERR_CRC    = 0x01,
    MD_STATUS_ERR_CMD    = 0x02,
    MD_STATUS_ERR_BOUNDS = 0x03,
    MD_STATUS_ERR_LEN    = 0x04
} md_webhid_status_t;

typedef struct {
    uint8_t magic;
    uint8_t version;
    uint8_t cmd;
    uint8_t seq;
    uint8_t status;
    uint8_t payload_len;
    uint8_t payload[MD_PROTO_MAX_PAYLOAD];
} md_webhid_frame_t;

/* Storage Binary Envelope */
#define MD_STORAGE_MAGIC   0x4D444B31u /* "MDK1" */
#define MD_STORAGE_VERSION 1u
#define MD_STORAGE_MAX_BUF 2048u

#endif /* MACRODECK_TYPES_H */

#include "tusb.h"
#include "board_pins.h"

/* Report IDs for Interface 0 (Keyboard + Consumer) */
enum {
    REPORT_ID_KEYBOARD = 1,
    REPORT_ID_CONSUMER = 2
};

/* Interface 0: Standard HID Keyboard + Consumer Control */
static uint8_t const desc_hid_kbd_report[] = {
    TUD_HID_REPORT_DESC_KEYBOARD(HID_REPORT_ID(REPORT_ID_KEYBOARD)),
    TUD_HID_REPORT_DESC_CONSUMER(HID_REPORT_ID(REPORT_ID_CONSUMER))
};

/* Interface 1: 64-Byte Raw Vendor WebHID (Usage Page 0xFF60, Usage 0x61) */
static uint8_t const desc_hid_webhid_report[] = {
    HID_USAGE_PAGE_N(MD_WEBHID_USAGE_PG, 2),
    HID_USAGE       (MD_WEBHID_USAGE),
    HID_COLLECTION  (HID_COLLECTION_APPLICATION),
        HID_USAGE       (0x62),
        HID_LOGICAL_MIN (0x00),
        HID_LOGICAL_MAX_N(0x00FF, 2),
        HID_REPORT_SIZE (8),
        HID_REPORT_COUNT(MD_WEBHID_PKT_SIZE),
        HID_INPUT       (HID_DATA | HID_VARIABLE | HID_ABSOLUTE),
        HID_USAGE       (0x63),
        HID_LOGICAL_MIN (0x00),
        HID_LOGICAL_MAX_N(0x00FF, 2),
        HID_REPORT_SIZE (8),
        HID_REPORT_COUNT(MD_WEBHID_PKT_SIZE),
        HID_OUTPUT      (HID_DATA | HID_VARIABLE | HID_ABSOLUTE),
    HID_COLLECTION_END
};

static tusb_desc_device_t const desc_device = {
    .bLength            = sizeof(tusb_desc_device_t),
    .bDescriptorType    = TUSB_DESC_DEVICE,
    .bcdUSB             = 0x0200,
    .bDeviceClass       = 0x00,
    .bDeviceSubClass    = 0x00,
    .bDeviceProtocol    = 0x00,
    .bMaxPacketSize0    = CFG_TUD_ENDPOINT0_SIZE,
    .idVendor           = MD_USB_VID,
    .idProduct          = MD_USB_PID,
    .bcdDevice          = 0x0100,
    .iManufacturer      = 0x01,
    .iProduct           = 0x02,
    .iSerialNumber      = 0x03,
    .bNumConfigurations = 0x01
};

enum {
    ITF_NUM_HID_KBD = 0,
    ITF_NUM_HID_WEBHID,
    ITF_NUM_TOTAL
};

#define CONFIG_TOTAL_LEN  (TUD_CONFIG_DESC_LEN + TUD_HID_DESC_LEN + TUD_HID_INOUT_DESC_LEN)
#define EPNUM_HID_KBD     0x81
#define EPNUM_WEBHID_OUT  0x02
#define EPNUM_WEBHID_IN   0x82

static uint8_t const desc_configuration[] = {
    TUD_CONFIG_DESCRIPTOR(1, ITF_NUM_TOTAL, 0, CONFIG_TOTAL_LEN, TUSB_DESC_CONFIG_ATT_REMOTE_WAKEUP, 450),
    TUD_HID_DESCRIPTOR(ITF_NUM_HID_KBD, 0, HID_ITF_PROTOCOL_KEYBOARD, sizeof(desc_hid_kbd_report), EPNUM_HID_KBD, 16, 1),
    TUD_HID_INOUT_DESCRIPTOR(ITF_NUM_HID_WEBHID, 0, HID_ITF_PROTOCOL_NONE, sizeof(desc_hid_webhid_report),
                             EPNUM_WEBHID_OUT, EPNUM_WEBHID_IN, MD_WEBHID_PKT_SIZE, 2)
};

static char const *string_desc_arr[] = {
    (const char[]){0x09, 0x04},
    "Creative Guild Open Hardware",
    "MacroDeck RP2040 Dual-Encoder Pad",
    "MDK1-000051"
};

uint8_t const *tud_descriptor_device_cb(void) { return (uint8_t const *)&desc_device; }
uint8_t const *tud_descriptor_configuration_cb(uint8_t index) { (void)index; return desc_configuration; }
uint8_t const *tud_hid_descriptor_report_cb(uint8_t itf) {
    return (itf == 0) ? desc_hid_kbd_report : desc_hid_webhid_report;
}

static uint16_t _desc_str[36];
uint16_t const *tud_descriptor_string_cb(uint8_t index, uint16_t langid) {
    (void)langid;
    if (index == 0) {
        memcpy(&_desc_str[1], string_desc_arr[0], 2);
        _desc_str[0] = (uint16_t)((TUSB_DESC_STRING << 8) | 4);
        return _desc_str;
    }
    if (index >= sizeof(string_desc_arr) / sizeof(string_desc_arr[0])) return NULL;
    const char *str = string_desc_arr[index];
    size_t len = strlen(str);
    if (len > 35) len = 35;
    for (size_t i = 0; i < len; ++i) _desc_str[1 + i] = (uint8_t)str[i];
    _desc_str[0] = (uint16_t)((TUSB_DESC_STRING << 8) | (2 * len + 2));
    return _desc_str;
}

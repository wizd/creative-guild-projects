#ifndef TUSB_CONFIG_H
#define TUSB_CONFIG_H

#define CFG_TUSB_MCU              OPT_MCU_RP2040
#define CFG_TUSB_OS               OPT_OS_PICO
#define CFG_TUSB_RHPORT0_MODE     OPT_MODE_DEVICE

#define CFG_TUD_ENDPOINT0_SIZE    64

/* Composite USB HID: Interface 0 = Keyboard + Consumer Control, Interface 1 = 64B Vendor WebHID */
#define CFG_TUD_HID               2
#define CFG_TUD_HID_EP_BUFSIZE    64

#endif /* TUSB_CONFIG_H */

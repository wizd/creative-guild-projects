#include "findtag_adv.h"
#include "findtag_config.h"
#include "findtag_crypto.h"
#include "findtag_gatt.h"
#include "findtag_rssi.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int g_tests_run = 0;
static int g_tests_failed = 0;

#define ASSERT_TRUE(cond, msg) do { \
    g_tests_run++; \
    if (!(cond)) { \
        fprintf(stderr, "[FAIL] %s:%d: %s\n", __FILE__, __LINE__, (msg)); \
        g_tests_failed++; \
    } \
} while (0)

static void hex_to_bytes(const char *hex, uint8_t *out, size_t len) {
    for (size_t i = 0; i < len; ++i) {
        unsigned int v = 0;
        sscanf(hex + i * 2, "%2x", &v);
        out[i] = (uint8_t)v;
    }
}

static void test_sha256_and_rfc4231_hmac(void) {
    /* FIPS 180-4 SHA-256("abc") */
    uint8_t digest[32], expected[32];
    findtag_sha256((const uint8_t *)"abc", 3U, digest);
    hex_to_bytes("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", expected, 32U);
    ASSERT_TRUE(memcmp(digest, expected, 32U) == 0, "SHA-256('abc') matches FIPS 180-4 vector");

    /* RFC 4231 Test Case 2: Key="Jefe", Data="what do ya want for nothing?" */
    uint8_t mac[32], exp_mac[32];
    const char *key = "Jefe";
    const char *msg = "what do ya want for nothing?";
    findtag_hmac_sha256((const uint8_t *)key, strlen(key), (const uint8_t *)msg, strlen(msg), mac);
    hex_to_bytes("5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843", exp_mac, 32U);
    ASSERT_TRUE(memcmp(mac, exp_mac, 32U) == 0, "HMAC-SHA256 matches RFC 4231 Test Case 2");

    /* RFC 5869 Test Case 1 HKDF-SHA256 */
    uint8_t ikm[22], salt[13], info[10], okm[42], exp_okm[42];
    memset(ikm, 0x0b, sizeof(ikm));
    hex_to_bytes("000102030405060708090a0b0c", salt, sizeof(salt));
    hex_to_bytes("f0f1f2f3f4f5f6f7f8f9", info, sizeof(info));
    hex_to_bytes(
        "3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865",
        exp_okm, sizeof(exp_okm)
    );
    findtag_hkdf_sha256(salt, sizeof(salt), ikm, sizeof(ikm), info, sizeof(info), okm, sizeof(okm));
    ASSERT_TRUE(memcmp(okm, exp_okm, sizeof(okm)) == 0, "HKDF-SHA256 matches RFC 5869 Test Case 1");
}

static void test_privacy_mac_rotation_and_owner_resolution(void) {
    uint8_t key_a[FINDTAG_KEY_LEN], key_b[FINDTAG_KEY_LEN];
    for (size_t i = 0; i < FINDTAG_KEY_LEN; ++i) {
        key_a[i] = (uint8_t)(i * 7U + 3U);
        key_b[i] = (uint8_t)(i * 11U + 5U);
    }

    findtag_epoch_identity_t id0, id1, id2;
    findtag_derive_epoch_identity(key_a, 100000U, &id0);
    findtag_derive_epoch_identity(key_a, 100001U, &id1);
    findtag_derive_epoch_identity(key_b, 100000U, &id2);

    /* Bluetooth Resolvable Private Address top 2 bits == 01 (0x40..0x7F) */
    ASSERT_TRUE((id0.mac[0] & 0xC0U) == 0x40U, "Epoch 0 MAC obeys BLE RPA bitmask (0b01)");
    ASSERT_TRUE((id1.mac[0] & 0xC0U) == 0x40U, "Epoch 1 MAC obeys BLE RPA bitmask (0b01)");

    /* Adjacent 15-min epochs must produce unlinkable MACs and tokens */
    ASSERT_TRUE(memcmp(id0.mac, id1.mac, FINDTAG_MAC_LEN) != 0, "MAC rotates across 15-minute epochs");
    ASSERT_TRUE(memcmp(id0.tag_token, id1.tag_token, FINDTAG_TAG_TOKEN_LEN) != 0, "Adv token rotates across epochs");
    ASSERT_TRUE(memcmp(id0.tag_token, id2.tag_token, FINDTAG_TAG_TOKEN_LEN) != 0, "Different master keys produce distinct tokens");

    /* Owner resolves rotated token within +/- 2 epochs clock drift, rejects wrong key */
    uint64_t matched = 0U;
    ASSERT_TRUE(findtag_verify_owner_token(key_a, 100002U, 2U, id0.tag_token, &matched), "Owner resolves token within clock drift window");
    ASSERT_TRUE(matched == 100000U, "Resolved epoch matches true tag epoch");
    ASSERT_TRUE(!findtag_verify_owner_token(key_b, 100000U, 2U, id0.tag_token, &matched), "Wrong key cannot resolve owner token");
}

static void test_adv_frame_pack_unpack_and_tamper(void) {
    uint8_t master[FINDTAG_KEY_LEN];
    memset(master, 0x42, sizeof(master));

    findtag_epoch_identity_t id;
    findtag_derive_epoch_identity(master, 200015U, &id);

    uint8_t pdu[FINDTAG_MAX_ADV_LEN];
    uint8_t flags = FINDTAG_FLAG_LOST_MODE | FINDTAG_FLAG_LOW_BATTERY;
    size_t n = findtag_adv_pack(&id, flags, 14U, -59, pdu, sizeof(pdu));
    ASSERT_TRUE(n == FINDTAG_ADV_PAYLOAD_LEN && n <= FINDTAG_MAX_ADV_LEN, "BLE Adv PDU fits strictly inside 31-byte legacy limit");

    findtag_adv_frame_t frame;
    ASSERT_TRUE(findtag_adv_unpack(pdu, n, &frame, id.epoch_key), "Valid BLE Adv PDU unpacks and authenticates");
    ASSERT_TRUE(frame.version == FINDTAG_PROTO_VERSION, "Protocol version preserved");
    ASSERT_TRUE(frame.flags == flags, "Flags bitmask preserved");
    ASSERT_TRUE(frame.battery_pct == 14U, "Battery percentage preserved");
    ASSERT_TRUE(frame.tx_power_dbm == -59, "Calibrated TX power preserved");
    ASSERT_TRUE(frame.epoch_lo16 == (uint16_t)(200015U & 0xFFFFU), "Epoch low-16 preserved");
    ASSERT_TRUE(memcmp(frame.tag_token, id.tag_token, FINDTAG_TAG_TOKEN_LEN) == 0, "Rotating tag token preserved");

    /* Flip 1 bit in battery byte -> HMAC auth must reject */
    pdu[13] ^= 0x01U;
    ASSERT_TRUE(!findtag_adv_unpack(pdu, n, &frame, id.epoch_key), "Tampered BLE Adv PDU rejected by 2-byte HMAC");

    /* Buffer overflow guard */
    ASSERT_TRUE(findtag_adv_pack(&id, 0U, 90U, -59, pdu, 10U) == 0U, "Small output buffer safely rejected");

    /* Battery longevity estimates */
    double days_normal = findtag_estimate_battery_days(findtag_adv_interval_ms(FINDTAG_ADV_NORMAL), 225.0);
    double days_fast = findtag_estimate_battery_days(findtag_adv_interval_ms(FINDTAG_ADV_FAST), 225.0);
    ASSERT_TRUE(days_normal > 600.0 && days_normal < 1500.0, "Normal 2000ms adv yields >1.5 years theoretical CR2032 life");
    ASSERT_TRUE(days_fast < days_normal * 0.25, "Fast 250ms adv draws significantly more current than 2000ms");
}

static void test_gatt_auth_buzzer_led_battery_and_lost_mode(void) {
    uint8_t master[FINDTAG_KEY_LEN];
    for (size_t i = 0; i < FINDTAG_KEY_LEN; ++i) master[i] = (uint8_t)(0x10U + i);

    findtag_epoch_identity_t id;
    findtag_derive_epoch_identity(master, 555U, &id);

    findtag_gatt_ctx_t ctx;
    findtag_gatt_init(&ctx, &id, 2950U);
    ASSERT_TRUE(ctx.battery_pct == 95U, "2950mV CR2032 maps to 95%");
    ASSERT_TRUE((ctx.flags & FINDTAG_FLAG_LOW_BATTERY) == 0U, "Fresh CR2032 does not assert low battery");

    /* Trigger loud >=85dB buzzer for 5 seconds with valid HMAC */
    uint8_t cmd[FINDTAG_CTRL_CMD_LEN];
    findtag_gatt_sign_ctrl_cmd(ctx.epoch_key, ctx.challenge, FINDTAG_OP_RING, 2U, 5U, cmd);
    ASSERT_TRUE(findtag_gatt_handle_ctrl_write(&ctx, cmd, sizeof(cmd)) == FINDTAG_GATT_OK, "Authenticated RING command succeeds");
    ASSERT_TRUE((ctx.flags & FINDTAG_FLAG_RINGING) != 0U && ctx.ring_level == 2U, "Buzzer loud ring state active");

    /* Replay of same signed command must fail because challenge rotated */
    ASSERT_TRUE(findtag_gatt_handle_ctrl_write(&ctx, cmd, sizeof(cmd)) == FINDTAG_GATT_ERR_AUTH, "Replayed CTRL command rejected by rotating challenge");

    /* Auto-stop buzzer after 5s to protect CR2032 */
    for (int s = 0; s < 5; ++s) findtag_gatt_tick_1s(&ctx);
    ASSERT_TRUE((ctx.flags & FINDTAG_FLAG_RINGING) == 0U && ctx.ring_level == 0U, "Buzzer auto-stops after countdown");

    /* Enable LED blink + Lost Mode */
    findtag_gatt_sign_ctrl_cmd(ctx.epoch_key, ctx.challenge, FINDTAG_OP_LED, 1U, 10U, cmd);
    ASSERT_TRUE(findtag_gatt_handle_ctrl_write(&ctx, cmd, sizeof(cmd)) == FINDTAG_GATT_OK, "Authenticated LED blink command succeeds");
    ASSERT_TRUE((ctx.flags & FINDTAG_FLAG_LED_BLINK) != 0U, "LED blink flag active");

    findtag_gatt_sign_ctrl_cmd(ctx.epoch_key, ctx.challenge, FINDTAG_OP_LOST_MODE, 1U, 0U, cmd);
    ASSERT_TRUE(findtag_gatt_handle_ctrl_write(&ctx, cmd, sizeof(cmd)) == FINDTAG_GATT_OK, "Authenticated Lost Mode enable succeeds");
    ASSERT_TRUE((ctx.flags & FINDTAG_FLAG_LOST_MODE) != 0U && ctx.adv_mode == FINDTAG_ADV_LOST, "Lost mode switches adv profile to 1000ms");

    /* Low battery drop triggers LOW_BATTERY alert */
    findtag_gatt_update_battery(&ctx, 2320U);
    ASSERT_TRUE((ctx.flags & FINDTAG_FLAG_LOW_BATTERY) != 0U && ctx.battery_pct <= 15U, "2320mV CR2032 triggers low-battery alert");

    /* Status serialization check */
    uint8_t st[FINDTAG_STATUS_LEN];
    ASSERT_TRUE(findtag_gatt_encode_status(&ctx, st) == FINDTAG_STATUS_LEN, "GATT status encodes 9 bytes");
    ASSERT_TRUE(st[0] == FINDTAG_PROTO_VERSION && st[1] == ctx.flags && st[2] == ctx.battery_pct, "GATT status payload matches context");
}

static void test_rssi_kalman_filter_and_distance(void) {
    findtag_rssi_filter_t f;
    findtag_rssi_init(&f, -59.0, 2.2);

    /* Steady 1.0m signal (-59 dBm) with severe multipath outlier spikes (-95 dBm) */
    const double samples[] = { -59.0, -58.5, -95.0, -59.5, -59.0, -58.8, -98.0, -59.2, -59.0, -59.1 };
    double out = 0.0;
    for (size_t i = 0; i < sizeof(samples) / sizeof(samples[0]); ++i) {
        out = findtag_rssi_update(&f, samples[i]);
    }
    double dist_1m = findtag_rssi_estimate_distance_m(&f);
    ASSERT_TRUE(fabs(out - (-59.0)) < 1.5, "Median+Kalman rejects -95/-98 dBm multipath spikes");
    ASSERT_TRUE(dist_1m > 0.75 && dist_1m < 1.25, "Calibrated -59 dBm yields ~1.0m distance estimate");

    /* Move tag far away (~5.0m -> RSSI = -59 - 22*log10(5) ~= -74.4 dBm) */
    for (int i = 0; i < 40; ++i) {
        findtag_rssi_update(&f, -74.4 + ((i % 2 == 0) ? 0.6 : -0.6));
    }
    double dist_5m = findtag_rssi_estimate_distance_m(&f);
    ASSERT_TRUE(dist_5m > 4.0 && dist_5m < 6.2, "Far signal converges accurately around ~5.0m");
    ASSERT_TRUE(findtag_rssi_zone(dist_5m) == FINDTAG_ZONE_FAR, "5m distance classified as FAR proximity zone");
    ASSERT_TRUE(findtag_rssi_zone(0.45) == FINDTAG_ZONE_IMMEDIATE, "0.45m classified as IMMEDIATE zone");
    ASSERT_TRUE(findtag_rssi_zone(2.1) == FINDTAG_ZONE_NEAR, "2.1m classified as NEAR zone");
    ASSERT_TRUE(findtag_rssi_zone(14.0) == FINDTAG_ZONE_WEAK, "14.0m classified as WEAK zone");
}

int main(void) {
    test_sha256_and_rfc4231_hmac();
    test_privacy_mac_rotation_and_owner_resolution();
    test_adv_frame_pack_unpack_and_tamper();
    test_gatt_auth_buzzer_led_battery_and_lost_mode();
    test_rssi_kalman_filter_and_distance();

    printf("FindTag BLE Firmware Unit Tests: %d assertions run, %d failed.\n",
           g_tests_run, g_tests_failed);
    return g_tests_failed == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}

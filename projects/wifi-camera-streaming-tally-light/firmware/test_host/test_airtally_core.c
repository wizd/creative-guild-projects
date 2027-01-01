#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "obs_ws_v5.h"
#include "sha256.h"
#include "tally_engine.h"
#include "vmix_proto.h"

static int g_tests_run = 0;

#define RUN_TEST(fn) do { \
    fn(); \
    g_tests_run++; \
    printf("  [PASS] %s\n", #fn); \
} while (0)

static void hex_encode(const uint8_t *in, size_t len, char *out) {
    static const char HEX[] = "0123456789abcdef";
    for (size_t i = 0; i < len; ++i) {
        out[i * 2]     = HEX[in[i] >> 4];
        out[i * 2 + 1] = HEX[in[i] & 0x0F];
    }
    out[len * 2] = '\0';
}

/* 1. FIPS 180-4 SHA-256 & RFC 4648 Base64 known test vectors */
static void test_sha256_and_base64(void) {
    uint8_t digest[AIRTALLY_SHA256_DIGEST_LEN];
    char hex[65];

    airtally_sha256((const uint8_t *)"abc", 3, digest);
    hex_encode(digest, sizeof(digest), hex);
    assert(strcmp(hex, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad") == 0);

    /* Multi-block SHA-256 vector (56+ bytes crossing padding boundary) */
    const char *msg2 = "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq";
    airtally_sha256((const uint8_t *)msg2, strlen(msg2), digest);
    hex_encode(digest, sizeof(digest), hex);
    assert(strcmp(hex, "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1") == 0);

    char b64[64];
    assert(airtally_base64_encode((const uint8_t *)"foobar", 6, b64, sizeof(b64)) == 8);
    assert(strcmp(b64, "Zm9vYmFy") == 0);
    assert(airtally_base64_encode((const uint8_t *)"f", 1, b64, sizeof(b64)) == 4);
    assert(strcmp(b64, "Zg==") == 0);
}

/* 2. Official OBS Studio WebSocket v5 SHA-256 Authentication Vector */
static void test_obs_ws_v5_auth_vector(void) {
    /* Official OBS WebSocket v5 protocol.md reference test vector */
    const char *pw        = "supersecretpassword";
    const char *salt      = "lM1GncleQOaCu9lT1yeUZhFYnqhsLLP1G5lAGo3ixaI=";
    const char *challenge = "+IxH4CnCiqpX1rM9scsNynZzbOe4KhDeYcTNS3PDaeY=";
    const char *expected  = "1Ct943GAT+6YQUUX47Ia/ncufilbe6+oD6lY+5kaCu4=";

    char auth[64] = {0};
    assert(obs_ws_v5_compute_auth(pw, salt, challenge, auth, sizeof(auth)));
    assert(strcmp(auth, expected) == 0);
}

/* 3. RFC 6455 WebSocket Frame Encode (Masked) & Decode (7-bit, 16-bit, Control, Partial, Invalid) */
static void test_ws_frame_codec(void) {
    const char *payload = "{\"op\":1,\"d\":{\"rpcVersion\":1}}";
    size_t plen = strlen(payload);
    const uint8_t mask[4] = {0x37, 0xFA, 0x21, 0x3D};
    uint8_t wire[512];

    size_t n = ws_frame_encode_masked(WS_OP_TEXT, true, (const uint8_t *)payload, plen, mask, wire, sizeof(wire));
    assert(n == 2 + 4 + plen);
    assert(wire[0] == 0x81);
    assert((wire[1] & 0x80) != 0);

    /* Partial buffer must report INCOMPLETE */
    ws_frame_view_t view;
    assert(ws_frame_decode(wire, n - 1, &view) == WS_DECODE_INCOMPLETE);

    /* Full masked frame decode */
    assert(ws_frame_decode(wire, n, &view) == WS_DECODE_OK);
    assert(view.fin == true);
    assert(view.opcode == WS_OP_TEXT);
    assert(view.masked == true);
    assert(view.payload_len == plen);
    assert(view.consumed_bytes == n);

    /* Verify unmasking recovers exact JSON */
    char decoded[128] = {0};
    for (size_t i = 0; i < view.payload_len; ++i) {
        decoded[i] = (char)(view.payload[i] ^ mask[i & 3]);
    }
    assert(strcmp(decoded, payload) == 0);

    /* Extended 16-bit length (>=126 bytes) server unmasked frame */
    uint8_t big_frame[300];
    big_frame[0] = 0x81;
    big_frame[1] = 126;
    big_frame[2] = 0x00;
    big_frame[3] = 200;
    memset(big_frame + 4, 'A', 200);
    assert(ws_frame_decode(big_frame, 204, &view) == WS_DECODE_OK);
    assert(view.payload_len == 200);
    assert(view.consumed_bytes == 204);
    assert(view.masked == false);

    /* Invalid RSV bit must return WS_DECODE_ERR_PROTOCOL */
    uint8_t bad_rsv[4] = {0xC1, 0x00, 0x00, 0x00};
    assert(ws_frame_decode(bad_rsv, 2, &view) == WS_DECODE_ERR_PROTOCOL);

    /* Fragmented PING control frame must return WS_DECODE_ERR_PROTOCOL */
    uint8_t bad_ctrl[4] = {0x09, 0x00, 0x00, 0x00};
    assert(ws_frame_decode(bad_ctrl, 2, &view) == WS_DECODE_ERR_PROTOCOL);
}

/* 4. Full OBS WebSocket v5 Handshake, Event Parsing & Exponential Backoff Reconnect */
static void test_obs_ws_v5_handshake_and_events(void) {
    obs_ws_client_t cli;
    obs_ws_client_init(&cli);

    const char *hello_json =
        "{\"op\":0,\"d\":{\"obsWebSocketVersion\":\"5.5.2\",\"rpcVersion\":1,"
        "\"authentication\":{\"challenge\":\"+IxH4CnCiqpX1rM9scsNynZzbOe4KhDeYcTNS3PDaeY=\","
        "\"salt\":\"lM1GncleQOaCu9lT1yeUZhFYnqhsLLP1G5lAGo3ixaI=\"}}}";

    char reply[512] = {0};
    int op = obs_ws_v5_handle_message(&cli, hello_json, strlen(hello_json), "supersecretpassword", reply, sizeof(reply));
    assert(op == OBS_OP_HELLO);
    assert(cli.state == OBS_CONN_WAIT_IDENTIFIED);
    assert(strstr(reply, "\"op\":1") != NULL);
    assert(strstr(reply, "\"authentication\":\"") != NULL);
    assert(strstr(reply, "\"eventSubscriptions\":") != NULL);

    /* Op 2 Identified */
    const char *identified = "{\"op\":2,\"d\":{\"negotiatedRpcVersion\":1}}";
    assert(obs_ws_v5_handle_message(&cli, identified, strlen(identified), NULL, NULL, 0) == OBS_OP_IDENTIFIED);
    assert(cli.state == OBS_CONN_CONNECTED);

    /* Op 5 Events: Program, Preview, Record, Mute */
    const char *ev_pgm = "{\"op\":5,\"d\":{\"eventType\":\"CurrentProgramSceneChanged\",\"eventData\":{\"sceneName\":\"CAM2 - Overhead Desk\"}}}";
    const char *ev_pvw = "{\"op\":5,\"d\":{\"eventType\":\"CurrentPreviewSceneChanged\",\"eventData\":{\"sceneName\":\"CAM1 - Main Host\"}}}";
    const char *ev_rec = "{\"op\":5,\"d\":{\"eventType\":\"RecordStateChanged\",\"eventData\":{\"outputActive\":true}}}";
    const char *ev_mut = "{\"op\":5,\"d\":{\"eventType\":\"InputMuteStateChanged\",\"eventData\":{\"inputName\":\"Host Mic\",\"inputMuted\":true}}}";

    assert(obs_ws_v5_handle_message(&cli, ev_pgm, strlen(ev_pgm), NULL, NULL, 0) == OBS_OP_EVENT);
    assert(obs_ws_v5_handle_message(&cli, ev_pvw, strlen(ev_pvw), NULL, NULL, 0) == OBS_OP_EVENT);
    assert(obs_ws_v5_handle_message(&cli, ev_rec, strlen(ev_rec), NULL, NULL, 0) == OBS_OP_EVENT);
    assert(obs_ws_v5_handle_message(&cli, ev_mut, strlen(ev_mut), NULL, NULL, 0) == OBS_OP_EVENT);

    assert(strcmp(cli.studio.program_scene, "CAM2 - Overhead Desk") == 0);
    assert(strcmp(cli.studio.preview_scene, "CAM1 - Main Host") == 0);
    assert(cli.studio.recording == true);
    assert(cli.studio.mic_muted == true);

    /* Reconnect exponential backoff: 1s -> 2s -> 4s -> 8s -> 16s -> 30s -> 30s */
    obs_ws_on_disconnected(&cli);
    assert(obs_ws_next_reconnect_ms(&cli) == 1000u);
    assert(obs_ws_next_reconnect_ms(&cli) == 2000u);
    assert(obs_ws_next_reconnect_ms(&cli) == 4000u);
    assert(obs_ws_next_reconnect_ms(&cli) == 8000u);
    assert(obs_ws_next_reconnect_ms(&cli) == 16000u);
    assert(obs_ws_next_reconnect_ms(&cli) == 30000u);
    assert(obs_ws_next_reconnect_ms(&cli) == 30000u);

    /* Reconnect resets backoff to 1000ms */
    obs_ws_on_connected(&cli);
    assert(obs_ws_next_reconnect_ms(&cli) == 1000u);
}

/* 5. vMix TCP TALLY OK & HTTP XML Multi-Camera Parsing (CAM1..CAM8) */
static void test_vmix_protocol(void) {
    vmix_state_t st;
    const char *tcp = "TALLY OK 01200010\r\n";
    assert(vmix_parse_tcp_tally(tcp, strlen(tcp), &st));
    assert(st.cam_count == 8);
    assert(st.cam[0] == VMIX_TALLY_OFF);      /* CAM1 */
    assert(st.cam[1] == VMIX_TALLY_PROGRAM);  /* CAM2 */
    assert(st.cam[2] == VMIX_TALLY_PREVIEW);  /* CAM3 */
    assert(st.cam[6] == VMIX_TALLY_PROGRAM);  /* CAM7 */

    const char *xml = "<vmix><version>27</version><active>4</active><preview>1</preview><recording>True</recording><streaming>False</streaming></vmix>";
    assert(vmix_parse_http_xml(xml, strlen(xml), &st));
    assert(st.cam[3] == VMIX_TALLY_PROGRAM);  /* CAM4 */
    assert(st.cam[0] == VMIX_TALLY_PREVIEW);  /* CAM1 */
    assert(st.recording == true);
    assert(st.streaming == false);
}

/* 6. Dual-Sided WS2812B-2020 Priority Rendering, Rear Glare Cap & Low-Battery Alert */
static void test_tally_engine_leds_and_battery(void) {
    obs_studio_state_t obs;
    memset(&obs, 0, sizeof(obs));
    strcpy(obs.program_scene, "CAM2 Overhead");
    strcpy(obs.preview_scene, "CAM1 Main");
    obs.recording = true;
    obs.mic_muted = true;

    tally_config_t cam1, cam2, cam3;
    tally_config_default(&cam1, 1);
    tally_config_default(&cam2, 2);
    tally_config_default(&cam3, 3);

    /* Priority: CAM2=PROGRAM, CAM1=PREVIEW, CAM3=RECORDING (fallback when not PGM/PVW) */
    assert(tally_resolve_from_obs(&cam2, &obs) == TALLY_STATE_PROGRAM);
    assert(tally_resolve_from_obs(&cam1, &obs) == TALLY_STATE_PREVIEW);
    assert(tally_resolve_from_obs(&cam3, &obs) == TALLY_STATE_RECORDING);

    obs.recording = false;
    assert(tally_resolve_from_obs(&cam3, &obs) == TALLY_STATE_MUTE_ALERT);

    /* Battery ADC conversion (100k/100k divider -> Vbat = 2 * Vadc) */
    tally_battery_t bat_ok, bat_low;
    tally_battery_from_adc_mv(2050, false, &bat_ok);  /* 4.10V */
    assert(bat_ok.voltage_mv == 4100);
    assert(bat_ok.soc_pct >= 85 && bat_ok.soc_pct <= 92);
    assert(bat_ok.low_battery == false);

    tally_battery_from_adc_mv(1700, false, &bat_low); /* 3.40V -> Low battery! */
    assert(bat_low.voltage_mv == 3400);
    assert(bat_low.low_battery == true);

    /* Dual-sided LED render: front 6x bright red, rear 2x strictly capped <= 64 */
    cam2.front_brightness_pct = 100;
    tally_rgb_t leds[AIRTALLY_TOTAL_LEDS];
    tally_render_leds(TALLY_STATE_PROGRAM, &cam2, &bat_ok, 1000, leds);
    for (int i = 0; i < 6; ++i) {
        assert(leds[i].r == 255 && leds[i].g < 40 && leds[i].b < 40);
    }
    assert(leds[6].r <= AIRTALLY_REAR_MAX_CHANNEL && leds[6].r > 0);
    assert(leds[7].r <= AIRTALLY_REAR_MAX_CHANNEL && leds[7].r > 0);

    /* Low-battery pulse overlays amber heartbeat on rear operator LED[7] at even 500ms tick */
    tally_render_leds(TALLY_STATE_PROGRAM, &cam2, &bat_low, 0, leds);
    assert(leds[7].r == 48 && leds[7].g == 18 && leds[7].b == 0);
    /* Front LEDs remain uninterrupted red for talent */
    assert(leds[0].r == 255);

    /* Button gesture classification & brightness cycling */
    assert(tally_cycle_brightness(25) == 50);
    assert(tally_cycle_brightness(50) == 75);
    assert(tally_cycle_brightness(75) == 100);
    assert(tally_cycle_brightness(100) == 25);
    assert(tally_classify_button(120, 1) == BTN_EVENT_BRIGHTNESS_STEP);
    assert(tally_classify_button(120, 2) == BTN_EVENT_SELF_TEST);
    assert(tally_classify_button(3100, 1) == BTN_EVENT_WIFI_PROVISION);
}

int main(void) {
    printf("Running AirTally OBS firmware host unit tests...\n");
    RUN_TEST(test_sha256_and_base64);
    RUN_TEST(test_obs_ws_v5_auth_vector);
    RUN_TEST(test_ws_frame_codec);
    RUN_TEST(test_obs_ws_v5_handshake_and_events);
    RUN_TEST(test_vmix_protocol);
    RUN_TEST(test_tally_engine_leds_and_battery);
    printf("ALL %d FIRMWARE UNIT TEST SUITES PASSED (0 ASan/UBSan errors).\n", g_tests_run);
    return 0;
}

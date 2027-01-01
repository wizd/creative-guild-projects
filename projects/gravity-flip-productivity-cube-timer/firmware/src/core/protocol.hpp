#pragma once

#include "core/session_store.hpp"
#include "core/timer_fsm.hpp"

#include <string>

namespace studyfocus {

/**
 * Processes a line-based USB-CDC / WebSerial command and returns a single-line JSON reply.
 * Supported commands:
 *   PING
 *   GET_CONFIG
 *   SET_FACES <m0>,<m1>,<m2>,<m3>,<m4>,<m5>
 *   SET_MODE <0|1|2>
 *   SET_FACEDOWN_PAUSE <0|1>
 *   GET_STATUS
 *   GET_SESSIONS
 *   CLEAR_SESSIONS
 */
std::string handleProtocolCommand(const std::string& raw_line, FocusTimerFsm& fsm, SessionStore& store);

}  // namespace studyfocus

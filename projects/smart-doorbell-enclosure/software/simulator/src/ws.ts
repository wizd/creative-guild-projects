import crypto from "node:crypto";
import type { IncomingMessage } from "node:http";
import type { Duplex } from "node:stream";

const WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11";

export type WsFrameHandler = (opcode: number, payload: Buffer) => void;

export interface WsClient {
  socket: Duplex;
  sendText(text: string): void;
  sendBinary(data: Buffer): void;
  close(): void;
  onFrame: WsFrameHandler;
  onClose: () => void;
}

function encodeFrame(opcode: number, payload: Buffer): Buffer {
  const len = payload.length;
  let header: Buffer;
  if (len < 126) {
    header = Buffer.alloc(2);
    header[0] = 0x80 | (opcode & 0x0f);
    header[1] = len;
  } else if (len < 65536) {
    header = Buffer.alloc(4);
    header[0] = 0x80 | (opcode & 0x0f);
    header[1] = 126;
    header.writeUInt16BE(len, 2);
  } else {
    header = Buffer.alloc(10);
    header[0] = 0x80 | (opcode & 0x0f);
    header[1] = 127;
    header.writeBigUInt64BE(BigInt(len), 2);
  }
  return Buffer.concat([header, payload]);
}

export function upgradeWebSocket(req: IncomingMessage, socket: Duplex): WsClient | null {
  const key = req.headers["sec-websocket-key"];
  if (!key || Array.isArray(key)) {
    socket.destroy();
    return null;
  }
  const accept = crypto
    .createHash("sha1")
    .update(key + WS_GUID)
    .digest("base64");

  socket.write(
    [
      "HTTP/1.1 101 Switching Protocols",
      "Upgrade: websocket",
      "Connection: Upgrade",
      `Sec-WebSocket-Accept: ${accept}`,
      "",
      "",
    ].join("\r\n"),
  );

  let closed = false;
  let rxBuf: Buffer = Buffer.alloc(0);

  const client: WsClient = {
    socket,
    onFrame: () => {},
    onClose: () => {},
    sendText(text: string) {
      if (!closed && !socket.destroyed) {
        socket.write(encodeFrame(0x1, Buffer.from(text, "utf8")));
      }
    },
    sendBinary(data: Buffer) {
      if (!closed && !socket.destroyed) {
        socket.write(encodeFrame(0x2, data));
      }
    },
    close() {
      if (!closed) {
        closed = true;
        if (!socket.destroyed) {
          socket.write(encodeFrame(0x8, Buffer.alloc(0)));
          socket.end();
        }
        client.onClose();
      }
    },
  };

  socket.on("data", (chunk: Buffer) => {
    rxBuf = Buffer.concat([rxBuf, chunk]);
    while (rxBuf.length >= 2) {
      const b0 = rxBuf[0];
      const b1 = rxBuf[1];
      const opcode = b0 & 0x0f;
      const masked = (b1 & 0x80) !== 0;
      let len = b1 & 0x7f;
      let offset = 2;

      if (len === 126) {
        if (rxBuf.length < 4) return;
        len = rxBuf.readUInt16BE(2);
        offset = 4;
      } else if (len === 127) {
        if (rxBuf.length < 10) return;
        len = Number(rxBuf.readBigUInt64BE(2));
        offset = 10;
      }

      const maskLen = masked ? 4 : 0;
      if (rxBuf.length < offset + maskLen + len) return;

      const payload = Buffer.alloc(len);
      if (masked) {
        const mask = rxBuf.subarray(offset, offset + 4);
        const start = offset + 4;
        for (let i = 0; i < len; i++) {
          payload[i] = rxBuf[start + i] ^ mask[i & 3];
        }
      } else {
        rxBuf.copy(payload, 0, offset, offset + len);
      }
      rxBuf = rxBuf.subarray(offset + maskLen + len);

      if (opcode === 0x8) {
        client.close();
        return;
      }
      if (opcode === 0x9) {
        if (!closed && !socket.destroyed) {
          socket.write(encodeFrame(0xa, payload));
        }
        continue;
      }
      client.onFrame(opcode, payload);
    }
  });

  const handleEnd = () => {
    if (!closed) {
      closed = true;
      client.onClose();
    }
  };
  socket.on("close", handleEnd);
  socket.on("error", handleEnd);

  return client;
}

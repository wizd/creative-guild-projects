import * as crypto from "crypto";
import * as http from "http";
import { Duplex } from "stream";

const WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11";

export class WsClient {
  private buffer = Buffer.alloc(0);
  public closed = false;

  constructor(
    private readonly socket: Duplex,
    private readonly onMessage: (data: Buffer, isBinary: boolean) => void,
    private readonly onClose: () => void
  ) {
    socket.on("data", (chunk: Buffer) => this.handleData(chunk));
    socket.on("close", () => this.markClosed());
    socket.on("error", () => this.markClosed());
  }

  private markClosed(): void {
    if (!this.closed) {
      this.closed = true;
      this.onClose();
    }
  }

  private handleData(chunk: Buffer): void {
    this.buffer = Buffer.concat([this.buffer, chunk]);
    while (this.buffer.length >= 2) {
      const b0 = this.buffer[0];
      const b1 = this.buffer[1];
      const opcode = b0 & 0x0f;
      const masked = (b1 & 0x80) !== 0;
      let payloadLen = b1 & 0x7f;
      let offset = 2;

      if (payloadLen === 126) {
        if (this.buffer.length < 4) return;
        payloadLen = this.buffer.readUInt16BE(2);
        offset = 4;
      } else if (payloadLen === 127) {
        if (this.buffer.length < 10) return;
        payloadLen = Number(this.buffer.readBigUInt64BE(2));
        offset = 10;
      }

      const maskLen = masked ? 4 : 0;
      if (this.buffer.length < offset + maskLen + payloadLen) return;

      const payload = Buffer.allocUnsafe(payloadLen);
      if (masked) {
        const maskKey = this.buffer.subarray(offset, offset + 4);
        const raw = this.buffer.subarray(offset + 4, offset + 4 + payloadLen);
        for (let i = 0; i < payloadLen; i++) {
          payload[i] = raw[i] ^ maskKey[i & 3];
        }
      } else {
        this.buffer.copy(payload, 0, offset, offset + payloadLen);
      }

      this.buffer = this.buffer.subarray(offset + maskLen + payloadLen);

      if (opcode === 0x08) {
        this.close();
        return;
      }
      if (opcode === 0x09) {
        this.sendFrame(0x0a, payload); // Pong
        continue;
      }
      if (opcode === 0x01 || opcode === 0x02) {
        this.onMessage(payload, opcode === 0x02);
      }
    }
  }

  private sendFrame(opcode: number, payload: Buffer): void {
    if (this.closed || this.socket.destroyed) return;
    const len = payload.length;
    let header: Buffer;
    if (len < 126) {
      header = Buffer.alloc(2);
      header[0] = 0x80 | opcode;
      header[1] = len;
    } else if (len < 65536) {
      header = Buffer.alloc(4);
      header[0] = 0x80 | opcode;
      header[1] = 126;
      header.writeUInt16BE(len, 2);
    } else {
      header = Buffer.alloc(10);
      header[0] = 0x80 | opcode;
      header[1] = 127;
      header.writeBigUInt64BE(BigInt(len), 2);
    }
    this.socket.write(Buffer.concat([header, payload]));
  }

  public sendText(text: string): void {
    this.sendFrame(0x01, Buffer.from(text, "utf8"));
  }

  public sendJson(obj: unknown): void {
    this.sendText(JSON.stringify(obj));
  }

  public sendBinary(buf: Buffer): void {
    this.sendFrame(0x02, buf);
  }

  public close(): void {
    if (!this.closed) {
      this.sendFrame(0x08, Buffer.alloc(0));
      this.socket.end();
      this.markClosed();
    }
  }
}

export function attachWebSocketServer(
  server: http.Server,
  wsPath: string,
  onConnection: (client: WsClient) => void
): void {
  server.on("upgrade", (req, socket) => {
    const url = new URL(req.url || "/", "http://127.0.0.1");
    if (url.pathname !== wsPath) {
      socket.write("HTTP/1.1 404 Not Found\r\n\r\n");
      socket.destroy();
      return;
    }
    const key = req.headers["sec-websocket-key"];
    if (!key || Array.isArray(key)) {
      socket.write("HTTP/1.1 400 Bad Request\r\n\r\n");
      socket.destroy();
      return;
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
        "\r\n",
      ].join("\r\n")
    );

    let clientRef: WsClient;
    const handlers = {
      msg: (_d: Buffer, _b: boolean) => {},
      close: () => {},
    };
    clientRef = new WsClient(
      socket,
      (d, b) => handlers.msg(d, b),
      () => handlers.close()
    );
    (clientRef as unknown as { _handlers: typeof handlers })._handlers = handlers;
    onConnection(clientRef);
  });
}

export function setWsHandlers(
  client: WsClient,
  onMessage: (data: Buffer, isBinary: boolean) => void,
  onClose?: () => void
): void {
  const h = (client as unknown as { _handlers: { msg: typeof onMessage; close: () => void } })._handlers;
  h.msg = onMessage;
  if (onClose) h.close = onClose;
}

// Minimal Node.js 22 built-in type declarations for zero-dependency offline TypeScript builds.

declare const process: {
  env: Record<string, string | undefined>;
  cwd(): string;
  exit(code?: number): never;
  on(event: string, listener: (...args: unknown[]) => void): void;
};

declare const console: {
  log(...args: unknown[]): void;
  warn(...args: unknown[]): void;
  error(...args: unknown[]): void;
};

declare function setInterval(cb: () => void, ms: number): ReturnType<typeof globalThis.setInterval>;
declare function clearInterval(id: unknown): void;
declare function setTimeout(cb: () => void, ms: number): unknown;
declare function clearTimeout(id: unknown): void;

declare class Buffer extends Uint8Array {
  static from(input: string, encoding?: string): Buffer;
  static from(input: number[] | Uint8Array): Buffer;
  static alloc(size: number, fill?: number): Buffer;
  static concat(list: Uint8Array[]): Buffer;
  toString(encoding?: string): string;
}

declare class URL {
  constructor(input: string, base?: string);
  pathname: string;
  searchParams: {
    get(name: string): string | null;
  };
}

declare module "node:http" {
  export interface IncomingMessage {
    method?: string;
    url?: string;
    headers: Record<string, string | string[] | undefined>;
    socket: {
      remoteAddress?: string;
    };
    on(event: string, listener: (...args: unknown[]) => void): void;
  }
  export interface ServerResponse {
    statusCode: number;
    writableEnded: boolean;
    setHeader(name: string, value: string | number | readonly string[]): void;
    writeHead(statusCode: number, headers?: Record<string, string | number>): void;
    write(chunk: string | Uint8Array): boolean;
    end(chunk?: string | Uint8Array): void;
    on(event: string, listener: (...args: unknown[]) => void): void;
  }
  export interface Server {
    listen(port: number, host?: string, cb?: () => void): void;
    close(cb?: () => void): void;
    address(): { port: number; address: string } | string | null;
  }
  export function createServer(
    listener: (req: IncomingMessage, res: ServerResponse) => void
  ): Server;
}

declare module "node:crypto" {
  export function randomBytes(size: number): Buffer;
  export function createHmac(
    algorithm: string,
    key: string | Uint8Array
  ): {
    update(data: string | Uint8Array): { digest(encoding: "hex"): string };
  };
  export function timingSafeEqual(a: Uint8Array, b: Uint8Array): boolean;
}

declare module "node:fs" {
  export function existsSync(p: string): boolean;
  export function mkdirSync(p: string, opts?: { recursive?: boolean }): void;
  export function readFileSync(p: string): Buffer;
  export function readFileSync(p: string, encoding: "utf8"): string;
}

declare module "node:path" {
  export function dirname(p: string): string;
  export function join(...paths: string[]): string;
  export function resolve(...paths: string[]): string;
  export function extname(p: string): string;
}

declare module "node:url" {
  export function fileURLToPath(url: string): string;
}

declare module "node:sqlite" {
  export interface StatementSync {
    run(...params: unknown[]): { changes: number; lastInsertRowid: number | bigint };
    get(...params: unknown[]): Record<string, unknown> | undefined;
    all(...params: unknown[]): Array<Record<string, unknown>>;
  }
  export class DatabaseSync {
    constructor(location: string);
    exec(sql: string): void;
    prepare(sql: string): StatementSync;
    close(): void;
  }
}

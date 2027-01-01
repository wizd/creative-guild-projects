// Minimal offline-safe ambient declarations for Node 22 built-in modules
// Allows strict TypeScript compilation without external @types/node downloads.

interface Console {
  log(...args: unknown[]): void;
  error(...args: unknown[]): void;
  warn(...args: unknown[]): void;
}
declare const console: Console;

interface ProcessEnv {
  [key: string]: string | undefined;
}
interface NodeProcess {
  argv: string[];
  env: ProcessEnv;
  exitCode?: number;
  exit(code?: number): never;
  cwd(): string;
  on(event: string, listener: (...args: unknown[]) => void): this;
}
declare const process: NodeProcess;

interface Buffer extends Uint8Array {
  toString(encoding?: string): string;
}
interface BufferConstructor {
  from(input: string | Uint8Array | ArrayBuffer, encoding?: string): Buffer;
  concat(list: Uint8Array[]): Buffer;
  byteLength(input: string, encoding?: string): number;
}
declare const Buffer: BufferConstructor;

declare function setTimeout(cb: (...args: unknown[]) => void, ms?: number): unknown;
declare function clearTimeout(id: unknown): void;
declare function setInterval(cb: (...args: unknown[]) => void, ms?: number): unknown;
declare function clearInterval(id: unknown): void;
declare function fetch(
  input: string,
  init?: { method?: string; headers?: Record<string, string>; body?: string }
): Promise<{
  ok: boolean;
  status: number;
  text(): Promise<string>;
  json(): Promise<unknown>;
}>;

declare module "node:http" {
  export interface IncomingMessage {
    method?: string;
    url?: string;
    headers: Record<string, string | string[] | undefined>;
    on(event: "data", listener: (chunk: Uint8Array) => void): this;
    on(event: "end", listener: () => void): this;
    on(event: "close", listener: () => void): this;
    on(event: "error", listener: (err: Error) => void): this;
  }
  export interface ServerResponse {
    statusCode: number;
    writeHead(status: number, headers?: Record<string, string | number>): this;
    setHeader(name: string, value: string | number): this;
    write(chunk: string | Uint8Array): boolean;
    end(chunk?: string | Uint8Array): this;
    on(event: string, listener: (...args: unknown[]) => void): this;
  }
  export interface AddressInfo {
    address: string;
    port: number;
    family: string;
  }
  export interface Server {
    listen(port: number, host?: string, cb?: () => void): this;
    close(cb?: (err?: Error) => void): this;
    address(): AddressInfo | string | null;
    on(event: string, listener: (...args: unknown[]) => void): this;
  }
  export function createServer(handler: (req: IncomingMessage, res: ServerResponse) => void): Server;
}

declare module "node:fs" {
  export function existsSync(p: string): boolean;
  export function readFileSync(p: string): Buffer;
  export function readFileSync(p: string, encoding: "utf-8"): string;
  export function writeFileSync(p: string, data: string | Uint8Array): void;
  export function mkdirSync(p: string, opts?: { recursive?: boolean }): void;
  export function copyFileSync(src: string, dst: string): void;
}

declare module "node:path" {
  export function join(...paths: string[]): string;
  export function resolve(...paths: string[]): string;
  export function dirname(p: string): string;
  export function extname(p: string): string;
}

declare module "node:url" {
  export function fileURLToPath(url: string): string;
  export class URL {
    pathname: string;
    searchParams: { get(name: string): string | null };
    constructor(input: string, base?: string);
  }
}

declare module "node:test" {
  export function describe(name: string, fn: () => void | Promise<void>): void;
  export function it(name: string, fn: () => void | Promise<void>): void;
  export function test(name: string, fn: () => void | Promise<void>): void;
  export default test;
}

declare module "node:assert/strict" {
  export function equal<T>(actual: unknown, expected: T, message?: string): asserts actual is T;
  export function deepEqual(actual: unknown, expected: unknown, message?: string): void;
  export function ok(value: unknown, message?: string): asserts value;
  export function match(str: string, regex: RegExp, message?: string): void;
  const assertStrict: {
    equal: typeof equal;
    deepEqual: typeof deepEqual;
    ok: typeof ok;
    match: typeof match;
  };
  export default assertStrict;
}

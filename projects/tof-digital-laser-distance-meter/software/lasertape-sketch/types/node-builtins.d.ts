declare const process: {
  env: Record<string, string | undefined>;
};

declare module 'node:http' {
  export interface IncomingMessage {
    url?: string;
  }
  export interface ServerResponse {
    writeHead(statusCode: number, headers?: Record<string, string>): void;
    end(data?: string): void;
  }
  export interface Server {
    listen(port: number, host: string, cb?: () => void): void;
  }
  export function createServer(
    handler: (req: IncomingMessage, res: ServerResponse) => void,
  ): Server;
  const http: { createServer: typeof createServer };
  export default http;
}

declare module 'node:fs' {
  export interface ReadStream {
    pipe(dest: unknown): void;
  }
  export function existsSync(p: string): boolean;
  export function statSync(p: string): { isDirectory(): boolean };
  export function createReadStream(p: string): ReadStream;
  const fs: {
    existsSync: typeof existsSync;
    statSync: typeof statSync;
    createReadStream: typeof createReadStream;
  };
  export default fs;
}

declare module 'node:path' {
  export function dirname(p: string): string;
  export function resolve(...paths: string[]): string;
  export function join(...paths: string[]): string;
  export function normalize(p: string): string;
  export function extname(p: string): string;
  const path: {
    dirname: typeof dirname;
    resolve: typeof resolve;
    join: typeof join;
    normalize: typeof normalize;
    extname: typeof extname;
  };
  export default path;
}

declare module 'node:url' {
  export function fileURLToPath(url: string): string;
}

declare module 'node:test' {
  export default function test(name: string, fn: () => void | Promise<void>): void;
}

declare module 'node:assert/strict' {
  const assert: {
    ok(value: unknown, message?: string): asserts value;
    equal<T>(actual: T, expected: T, message?: string): void;
  };
  export default assert;
}

declare module "node:http" {
  export interface IncomingMessage {
    url?: string;
    method?: string;
  }
  export interface ServerResponse {
    writeHead(status: number, headers?: Record<string, string>): void;
    end(body?: string): void;
  }
  export interface Server {
    listen(port: number, host: string, cb?: () => void): void;
    close(cb?: () => void): void;
  }
  export function createServer(
    handler: (req: IncomingMessage, res: ServerResponse) => void
  ): Server;
  const _default: { createServer: typeof createServer };
  export default _default;
}

declare module "node:fs" {
  export function existsSync(p: string): boolean;
  export function statSync(p: string): { isDirectory(): boolean };
  export function createReadStream(p: string): { pipe(dest: unknown): void };
  const _default: {
    existsSync: typeof existsSync;
    statSync: typeof statSync;
    createReadStream: typeof createReadStream;
  };
  export default _default;
}

declare module "node:path" {
  export function resolve(...parts: string[]): string;
  export function join(...parts: string[]): string;
  export function dirname(p: string): string;
  export function extname(p: string): string;
  export function normalize(p: string): string;
  const _default: {
    resolve: typeof resolve;
    join: typeof join;
    dirname: typeof dirname;
    extname: typeof extname;
    normalize: typeof normalize;
  };
  export default _default;
}

declare module "node:url" {
  export function fileURLToPath(url: string): string;
}

declare const process: {
  env: Record<string, string | undefined>;
  on(event: string, cb: () => void): void;
  exit(code?: number): never;
};

interface SerialPortLike {
  open(opts: { baudRate: number }): Promise<void>;
  writable: WritableStream<Uint8Array> | null;
  readable: ReadableStream<Uint8Array> | null;
  close(): Promise<void>;
}

interface Navigator {
  serial?: {
    requestPort(): Promise<SerialPortLike>;
  };
}

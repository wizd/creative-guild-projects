declare module "node:assert/strict" {
  export function ok(value: unknown, message?: string): asserts value;
  export function equal<T>(actual: unknown, expected: T, message?: string): asserts actual is T;
  const assert: {
    ok: typeof ok;
    equal: typeof equal;
  };
  export default assert;
}

declare module "node:test" {
  export default function test(name: string, fn: () => void | Promise<void>): void;
}

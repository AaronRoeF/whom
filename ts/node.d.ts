// The few parts of Node that whom.ts uses, declared here so that type-checking needs no package but typescript.

declare module "node:crypto" {
  export function createHash(algorithm: "sha256"): { update(data: string, encoding: "utf8"): { digest(encoding: "hex"): string } };
}

declare module "node:fs" {
  export function readFileSync(path: string): Uint8Array;
  export function realpathSync(path: string): string;
}

declare module "node:url" {
  export function pathToFileURL(path: string): { href: string };
}

declare const process: {
  argv: string[];
  exitCode?: number;
  stdout: { write(text: string): boolean };
  stderr: { write(text: string): boolean };
};

declare class TextDecoder {
  constructor(label: "utf-8", options: { fatal: boolean; ignoreBOM: boolean });
  decode(input: Uint8Array): string;
}

interface ImportMeta {
  url: string;
  main?: boolean;
}

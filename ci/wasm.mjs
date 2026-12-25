// Only the WASI guest writes to stdout. Its host checks the receipt in ports.blood.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { WASI } from "node:wasi";

const bytes = name => readFileSync(join(process.argv[2], name));
const module = new WebAssembly.Module(bytes("do-nothing.wasm"));
assert.deepEqual(WebAssembly.Module.imports(module), []);
const api = new WebAssembly.Instance(module).exports;
api.__wasm_call_ctors?.();
for (const depth of [0, 65, 0xffffffff]) assert.equal(api.dn_certify(depth), 0);
for (let depth = 1; depth <= 64; depth++) assert.equal(api.dn_certify(depth), 256);

const wasi = new WASI({ version: "preview1", returnOnExit: true });
const program = new WebAssembly.Module(bytes("do-nothing.wasi.wasm"));
const guest = new WebAssembly.Instance(program, wasi.getImportObject());
assert.equal(wasi.start(guest), 0);

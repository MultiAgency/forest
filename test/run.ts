// Run a child to its end. Only an exit with code 0 is success: a child ended
// by a signal has no exit code at all, and must not pass for one that finished.
import { spawn, type SpawnOptions } from "node:child_process";

export function run(command: string, args: readonly string[], options: SpawnOptions = {}): Promise<void> {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, {stdio:"inherit", ...options});
    child.on("error", reject);
    child.on("exit", (code, signal) => code === 0 && signal === null ? resolve()
      : reject(Error(`${[command, ...args].join(" ")} ended with exit code ${code} and signal ${signal}`)));
  });
}

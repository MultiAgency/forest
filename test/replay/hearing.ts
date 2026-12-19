// Every reply the forest gives during a replay is read through the browser's
// contract as it is heard, so the keeper as it is now answers to the contract
// as it is now. Each reply is read, however many like it came before. Only the
// examples kept for the corpus are told apart by shape, and only readable ones
// are kept.
import * as Schema from "effect/Schema";
import { mismatch } from "../../web/src/contract.ts";
import { contract, filed, type Heard, type Json } from "../contracts/shapes.ts";

export class Hearing {
  // One example of each differently shaped reply the contract could read.
  readonly kept = new Map<string, Heard>();
  // What it could not read: field names only, since a reply may hold what a visitor wrote.
  readonly unread = new Set<string>();

  /** Read one reply. Answers with what was wrong with it, or null. */
  hear(endpoint: string, status: number, text: string): string | null {
    const fault = this.#read(endpoint, status, text);
    if (fault) this.unread.add(fault);
    return fault;
  }

  /** A complaint the page itself made about a reply it was given. */
  overheard(fault: string): string {
    this.unread.add(fault);
    return fault;
  }

  #read(endpoint: string, status: number, text: string): string | null {
    let body: Json;
    try { body = JSON.parse(text); }
    catch { return `${endpoint} ${status}: not JSON`; }
    const reply = { endpoint, status, body };
    try { Schema.decodeUnknownSync(contract(reply))(body); }
    catch (error) {
      return `${endpoint} ${status}: ${error instanceof Schema.SchemaError ? mismatch(error.issue) : "unreadable"}`;
    }
    const key = filed(reply);
    if (!this.kept.has(key)) this.kept.set(key, reply);
    return null;
  }
}

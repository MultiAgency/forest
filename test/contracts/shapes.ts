// How a reply is filed and which contract reads it. Shared by the replayer,
// which hears live replies, and the contract test, which reads the kept ones.
import type * as Schema from "effect/Schema";
import { Book, Entry, Forest, Refusal, Reply, Wish } from "../../web/src/contract.ts";

export type Json = null | boolean | number | string | Json[] | { [key: string]: Json };
export type Heard = { endpoint: string; status: number; body: Json };
type Contract = Schema.Top & { readonly DecodingServices: never };

const contracts: Record<string, Contract> = {forest:Forest, enter:Entry, book:Book, feedback:Wish};

// A refusal has a contract of its own, whatever was asked.
export const contract = ({endpoint, status}: Pick<Heard, "endpoint" | "status">): Contract =>
  status >= 200 && status < 300 ? contracts[endpoint] ?? Reply : Refusal;

// Two replies have the same shape when every field holds the same kind of thing.
export function shape(value: Json): string {
  if (Array.isArray(value)) return `[${[...new Set(value.map(shape))].sort().join("|")}]`;
  if (value && typeof value === "object")
    return `{${Object.keys(value).sort().map(key => `${key}:${shape(value[key]!)}`).join(",")}}`;
  return value === null ? "null" : typeof value;
}
export const filed = (heard: Heard) => `${heard.endpoint} ${heard.status} ${shape(heard.body)}`;

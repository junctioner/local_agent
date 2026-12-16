import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import test from "node:test";

// Independent JavaScript implementation of the primitive v1 byte grammar.
// Deliberately does not import or call the Python production codec.
const u64 = n => {
  assert.equal(typeof n, "bigint");
  assert.ok(n >= 0n && n <= 0xffffffffffffffffn);
  const b = Buffer.alloc(8); b.writeBigUInt64BE(n); return b;
};
const frame = b => Buffer.concat([u64(BigInt(b.length)), b]);
const value = (tag, payload) => Buffer.concat([Buffer.from([tag]), u64(BigInt(payload.length)), payload]);
const record = fields => Buffer.concat([
  Buffer.from("CRD1"), u64(BigInt(fields.length)),
  ...fields.flatMap(([name, v]) => [frame(Buffer.from(name, "ascii")), v])
]);
const row = values => Buffer.concat([
  Buffer.from("ROW1"), u64(BigInt(values.length)),
  ...values.flatMap((v, i) => [u64(BigInt(i)), v])
]);
const digest = (domain, payload) => createHash("sha256").update(Buffer.concat([
  Buffer.from(domain, "ascii"), Buffer.from([0, 0x76, 0x31, 0]), u64(BigInt(payload.length)), payload
])).digest("hex");

test("C1 fingerprint v1 primitive golden vector — independent Node oracle", () => {
  const nullValue = value(0, Buffer.alloc(0));
  const integerMinusTwo = value(1, Buffer.from("fffffffffffffffe", "hex"));
  const textWithNul = value(3, Buffer.from([0x61, 0x00, 0x62]));
  assert.equal(frame(Buffer.from("abc")).toString("hex"),
    "0000000000000003616263");
  assert.equal(nullValue.toString("hex"), "000000000000000000");
  assert.equal(integerMinusTwo.toString("hex"),
    "010000000000000008fffffffffffffffe");
  assert.equal(textWithNul.toString("hex"),
    "030000000000000003610062");
  const rec = record([["n", nullValue], ["i", integerMinusTwo], ["t", textWithNul]]);
  const encodedRow = row([nullValue, integerMinusTwo, textWithNul]);
  assert.equal(rec.toString("hex"),
    "43524431000000000000000300000000000000016e000000000000000000000000000000000169010000000000000008fffffffffffffffe000000000000000174030000000000000003610062");
  assert.equal(encodedRow.toString("hex"),
    "524f5731000000000000000300000000000000000000000000000000000000000000000001010000000000000008fffffffffffffffe0000000000000002030000000000000003610062");
  assert.equal(digest("CLEA-SQLITE-ROW", encodedRow),
    "598dd33e6ce7e59c6ee554a078635d285a5348c45e4c943a54dcd44a11440d13");
});

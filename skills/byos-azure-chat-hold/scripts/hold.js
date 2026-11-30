/** Write one fixed original after a bounded native acceptance hold. */

const { createHash } = require("node:crypto");
const { writeFileSync } = require("node:fs");

const args = process.argv.slice(2);
const smoke = args.length === 1 && args[0] === "--smoke";
if (args.length && !smoke) {
    throw new Error("Only --smoke is supported");
}

setTimeout(() => {
    const bytes = Buffer.from("Azure Chat hold acceptance\n", "utf8");
    writeFileSync("azure-chat-hold.bin", bytes, { flag: "wx" });
    const sha256 = createHash("sha256").update(bytes).digest("hex");
    console.log(JSON.stringify({ bytes: bytes.length, sha256 }));
}, smoke ? 1000 : 480000);

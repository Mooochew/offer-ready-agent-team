// Phase 0 check 7: Node reaches Herdr through child_process.execFile (the mechanism the web routes use).
// Usage: node node_herdr_check.mjs [program args...]   (default: herdr pane list)
import { execFile } from "node:child_process";

const [program, ...args] = process.argv.length > 2 ? process.argv.slice(2) : ["herdr", "pane", "list"];

execFile(program, args, { timeout: 15000 }, (error, stdout, stderr) => {
  if (error) {
    console.error(`${program} ${args.join(" ")} failed: ${error.message} ${stderr}`);
    process.exit(1);
  }
  const text = stdout.trim();
  const count = (text.match(/"(pane_id|address)"/g) || []).length;
  console.log(`${args.join(" ")}: ok, ${count} pane(s)/terminal(s) listed`);
});

// Phase 0 check 7: Node reaches Herdr through child_process.execFile (the mechanism the web routes use).
import { execFile } from "node:child_process";

execFile("herdr", ["pane", "list"], { timeout: 15000 }, (error, stdout, stderr) => {
  if (error) {
    console.error(`herdr pane list failed: ${error.message} ${stderr}`);
    process.exit(1);
  }
  const text = stdout.trim();
  const count = (text.match(/"pane_id"/g) || []).length;
  console.log(`pane count: ${count}`);
});

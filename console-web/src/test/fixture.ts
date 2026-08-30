import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseRunLog } from "../console/dataAccess";
import type { RunLog } from "../console/types";

const fixturePath = resolve(dirname(fileURLToPath(import.meta.url)), "../../public/fixtures/run.json");

export function loadFixture(): RunLog {
  return parseRunLog(JSON.parse(readFileSync(fixturePath, "utf8")));
}

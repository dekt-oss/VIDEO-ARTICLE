// 논문 2.5D 모션 격리 시험 DB 다리: PGlite(메모리 안 진짜 Postgres)에 격리 DB 에 대역과 논문 모션 마이그레이션을 올리고
// PostgREST 의 rpc 모양(POST /rest/v1/rpc/<함수> {p}, POST /rpc/<함수> {p})으로 연다.
// ★ 127.0.0.1 에만 열린다. 운영 DB·원격과 무관하고 프로세스가 끝나면 데이터도 사라진다.
// ★ POST /sql 은 시험 전용(상태 조작·확인). 운영 경로에는 이런 문이 없다.
//   node supabase/tests/paper_motion_bridge.mjs   → 첫 줄에 "READY <port>"  (PM_BRIDGE_PORT 로 포트 고정)
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const req = createRequire(join(ROOT, "web", "package.json"));
const { PGlite } = await import(pathToFileURL(req.resolve("@electric-sql/pglite")).href);

const FILES = ["local/paper_motion_standins.sql", "migrations/20261130172320_paper_motion_private_pilot.sql"];
const db = new PGlite();
await db.exec(`create role anon nologin; create role authenticated nologin; create role service_role nologin bypassrls;
  grant usage on schema public to anon, authenticated, service_role;`);
for (const f of FILES) await db.exec(readFileSync(join(ROOT, "supabase", f), "utf8"));
await db.exec("grant all on all tables in schema public to service_role");

let chain = Promise.resolve();
const serial = (fn) => (chain = chain.then(fn, fn));
const send = (res, code, body) => {
  res.writeHead(code, { "content-type": "application/json" });
  res.end(JSON.stringify(body));
};
const RPC = /^(?:\/rest\/v1)?\/rpc\/([a-z_]+)$/;

const server = createServer((rq, res) => {
  let raw = "";
  rq.on("data", (c) => (raw += c));
  rq.on("end", () => serial(async () => {
    try {
      const body = raw ? JSON.parse(raw) : {};
      const m = RPC.exec(rq.url ?? "");
      if (rq.method === "POST" && m) {
        const supa = (rq.url ?? "").startsWith("/rest/v1/");
        try {
          await db.exec("set role service_role");
          const r = await db.query(`select ${m[1]}($1::jsonb) as r`, [JSON.stringify(body.p ?? {})]);
          send(res, 200, supa ? r.rows[0].r : { data: r.rows[0].r });
        } catch (e) {
          send(res, 400, supa ? { message: e.message, code: e.code ?? "P0001", details: e.detail ?? null, hint: null }
                              : { error: { message: e.message, code: e.code ?? null } });
        } finally {
          await db.exec("reset role");
        }
        return;
      }
      if (rq.method === "POST" && rq.url === "/sql") {
        try {
          const r = await db.query(body.sql, body.params ?? []);
          send(res, 200, { rows: r.rows });
        } catch (e) {
          send(res, 400, { error: { message: e.message } });
        }
        return;
      }
      send(res, 404, { error: { message: "not found" } });
    } catch (e) {
      send(res, 500, { error: { message: String(e) } });
    }
  }));
});
server.listen(Number(process.env.PM_BRIDGE_PORT ?? 0), "127.0.0.1", () => console.log(`READY ${server.address().port}`));

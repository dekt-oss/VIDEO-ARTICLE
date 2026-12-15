// Supabase Edge Function: 인스타 댓글 → 즉시 DM(비공개 답장). 술째리고(@sooljjerigo) 전용.
//
// 배경(2026-12-14 운영자 "3번으로 해봐"): 릴스에 "댓글에 '주도' 남기면 주도표 DM으로" 라고 약속했다.
// 댓글이 달리면 메타가 이 함수로 알림(웹훅)을 보내고, 규칙(rules.ts)에 맞으면 그 댓글에 비공개 답장으로 DM 을 보낸다.
// 근거 문서: docs/deviation-drinks-ig-comment-dm.md
//
// 배포:  supabase functions deploy ig-comment-dm --no-verify-jwt   (메타는 JWT 를 못 붙인다 — 대신 아래 서명 검사)
// 시크릿(대시보드 Edge Functions → Secrets):
//   META_APP_SECRET          — 메타 앱(suljjaerigo-publisher) 비밀키. 알림 서명(X-Hub-Signature-256) 검사. 없으면 전부 거절.
//   IG_WEBHOOK_VERIFY_TOKEN  — 메타 웹훅 등록 때 넣는 확인 문자열(아무 긴 무작위 문자열).
//   IG_SWEEP_KEY             — 5분 예약(pg_cron)이 보내는 열쇠. DB 금고(vault) ig_sweep_key 와 같은 값. 없으면 훑기 거절.
//   IG_PAGE_TOKEN            — 술째리고 페이지 토큰(instagram_manage_messages). DM 발송용.
//   SUPABASE_URL·SUPABASE_SERVICE_ROLE_KEY 는 자동 주입(중복 발송 막는 기록표 ig_comment_dms).
//
// 지키는 것: 같은 댓글에 두 번 보내지 않는다(기록표 기본키로 먼저 '찜'하고 보낸다 — 메타가 알림을 재전송해도 1번).
//            DM 이 실제로 나간 경우에만 그 댓글 밑에 공개 답글(rule.reply)을 남긴다(답글 실패해도 DM 은 이미 나갔으니 기록만).
//            우리 계정이 단 댓글(우리 답글 포함)·규칙에 없는 릴스·키워드 없는 댓글은 건너뛴다. 실패하면 다시 보내지 않고 기록만 한다.
//
// deno-lint-ignore-file no-explicit-any
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";
import { RULES } from "./rules.ts";
import { candidates, type IgComment, wants } from "./sweep.ts";

const GRAPH = "https://graph.facebook.com/v23.0";
const IG_USER_ID = Deno.env.get("IG_USER_ID") ?? "17841473765861006"; // @sooljjerigo
const APP_SECRET = Deno.env.get("META_APP_SECRET") ?? "";
const VERIFY_TOKEN = Deno.env.get("IG_WEBHOOK_VERIFY_TOKEN") ?? "";
const PAGE_TOKEN = Deno.env.get("IG_PAGE_TOKEN") ?? "";
const SWEEP_KEY = Deno.env.get("IG_SWEEP_KEY") ?? "";
const SEND_TIMEOUT_MS = 20_000;
const SWEEP_MAX_SENDS = 10; // 한 번에 DM 10건까지(함수 실행 시간 한도). 남으면 5분 뒤 이어서 보낸다.
const SWEEP_BUDGET_MS = 60_000; // 이 시간이 지나면 새 댓글을 안 잡는다 — 찜만 하고 함수가 끊기면 그 댓글은 영영 빠진다.
const SWEEP_MAX_PAGES = 10; // shortcut: 릴스당 최근 댓글 500개까지만 훑는다. 5분에 500개 넘게 달리면 늘린다.
// 토큰은 URL 이 아니라 헤더로(오류 메시지·로그에 URL 이 찍혀도 토큰이 안 샌다).
const authHeaders = { "Content-Type": "application/json", Authorization: `Bearer ${PAGE_TOKEN}` };

const db = createClient(Deno.env.get("SUPABASE_URL") ?? "", Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "");

function hex(buf: ArrayBuffer): string {
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function signatureOk(raw: Uint8Array<ArrayBuffer>, header: string | null): Promise<boolean> {
  if (!APP_SECRET || !header?.startsWith("sha256=")) return false;
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(APP_SECRET), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return sameText(hex(await crypto.subtle.sign("HMAC", key, raw)), header.slice(7).toLowerCase());
}

function sameText(want: string, got: string): boolean {
  if (got.length !== want.length) return false;
  let diff = 0;
  for (let i = 0; i < want.length; i++) diff |= want.charCodeAt(i) ^ got.charCodeAt(i);
  return diff === 0;
}

async function handleComment(v: any): Promise<string> {
  const commentId = String(v?.id ?? "");
  const mediaId = String(v?.media?.id ?? "");
  const fromId = String(v?.from?.id ?? "");
  const rule = RULES[mediaId];
  if (!commentId || !rule) return "skip:no_rule";
  if (fromId === IG_USER_ID) return "skip:self";
  if (!wants(String(v?.text ?? ""), rule.keyword)) return "skip:no_keyword";

  // 먼저 찜(기본키 충돌 = 이미 처리한 댓글)
  const { error: claimErr } = await db.from("ig_comment_dms").insert({
    comment_id: commentId, media_id: mediaId, from_id: fromId, username: v?.from?.username ?? null,
    rule: rule.label, status: "claimed",
  });
  if (claimErr) return claimErr.code === "23505" ? "skip:already" : `error:claim:${claimErr.message}`;

  let status = "failed", messageId: string | null = null, err: string | null = null;
  try {
    const r = await fetch(`${GRAPH}/${IG_USER_ID}/messages`, {
      method: "POST",
      headers: authHeaders,
      body: JSON.stringify({ recipient: { comment_id: commentId }, message: { text: rule.message } }),
      signal: AbortSignal.timeout(SEND_TIMEOUT_MS),
    });
    const j: any = await r.json().catch(() => ({}));
    if (r.ok && j.message_id) { status = "sent"; messageId = j.message_id; }
    else err = `${r.status} ${j?.error?.code ?? ""} ${j?.error?.message ?? ""}`.trim().slice(0, 500);
  } catch (e) {
    err = String(e).slice(0, 500);
  }
  let replyId: string | null = null, replyErr: string | null = null;
  if (status === "sent" && rule.reply) {
    try {
      const r = await fetch(`${GRAPH}/${commentId}/replies`, {
        method: "POST",
        headers: authHeaders,
        body: JSON.stringify({ message: rule.reply }),
        signal: AbortSignal.timeout(SEND_TIMEOUT_MS),
      });
      const j: any = await r.json().catch(() => ({}));
      if (r.ok && j.id) replyId = j.id;
      else replyErr = `${r.status} ${j?.error?.code ?? ""} ${j?.error?.message ?? ""}`.trim().slice(0, 500);
    } catch (e) {
      replyErr = String(e).slice(0, 500);
    }
  }
  const upd = await db.from("ig_comment_dms").update({
    status, message_id: messageId, error: err, reply_id: replyId, reply_error: replyErr, updated_at: new Date().toISOString(),
  }).eq("comment_id", commentId);
  const upErr = upd.error;
  if (upErr) console.error(JSON.stringify({ comment_id: commentId, status, update_error: upErr.message }));
  return status === "sent" ? (replyErr ? `sent;reply_failed:${replyErr}` : "sent") : `failed:${err}`;
}

async function listComments(mediaId: string): Promise<IgComment[]> {
  const out: IgComment[] = [];
  let after = "";
  for (let page = 0; page < SWEEP_MAX_PAGES; page++) {
    const q = new URLSearchParams({ fields: "id,text,timestamp,from", limit: "50", ...(after ? { after } : {}) });
    const r = await fetch(`${GRAPH}/${mediaId}/comments?${q}`, { headers: authHeaders, signal: AbortSignal.timeout(SEND_TIMEOUT_MS) });
    const j: any = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(`${r.status} ${j?.error?.code ?? ""} ${j?.error?.message ?? ""}`.trim().slice(0, 500));
    out.push(...(j.data ?? []));
    after = j.paging?.next ? j.paging?.cursors?.after ?? "" : "";
    if (!after) break;
  }
  return out;
}

// 메타가 알림을 빠뜨린 댓글 찾아 보내기(2026-12-15 실제로 1건 빠짐). 기록표에 없는 것만 → 같은 handleComment 로.
async function sweep(): Promise<string[]> {
  const results: string[] = [];
  const startedAt = Date.now();
  let sends = 0;
  for (const [mediaId, rule] of Object.entries(RULES)) {
    try {
      const found = candidates(await listComments(mediaId), rule.keyword, IG_USER_ID, Date.now());
      if (!found.length) continue;
      const done = new Set<string>();
      for (let i = 0; i < found.length; i += 100) {
        const { data, error } = await db.from("ig_comment_dms").select("comment_id").in("comment_id", found.slice(i, i + 100).map((c) => c.id));
        if (error) throw new Error(error.message);
        for (const d of data ?? []) done.add(d.comment_id);
      }
      for (const c of found) {
        if (done.has(c.id)) continue;
        if (sends >= SWEEP_MAX_SENDS || Date.now() - startedAt > SWEEP_BUDGET_MS) return [...results, "more_next_time"];
        sends++;
        const result = await handleComment({ ...c, media: { id: mediaId } });
        results.push(result);
        if (result.startsWith("failed:")) return results; // 권한·한도 문제면 나머지까지 실패로 굳는다 — 이번 회차는 멈춘다.
      }
    } catch (e) {
      results.push(`error:sweep:${mediaId}:${String(e).slice(0, 300)}`);
    }
  }
  return results;
}

Deno.serve(async (req: Request) => {
  const url = new URL(req.url);
  if (req.method === "GET") { // 메타 웹훅 등록 확인
    const ok = VERIFY_TOKEN && url.searchParams.get("hub.mode") === "subscribe" && url.searchParams.get("hub.verify_token") === VERIFY_TOKEN;
    return ok ? new Response(url.searchParams.get("hub.challenge") ?? "", { status: 200 }) : new Response("forbidden", { status: 403 });
  }
  if (req.method !== "POST") return new Response("method not allowed", { status: 405 });
  const sweepKey = req.headers.get("x-sweep-key");
  if (sweepKey !== null) {
    if (!SWEEP_KEY || !sameText(SWEEP_KEY, sweepKey)) return new Response("bad sweep key", { status: 401 });
    const results = await sweep();
    console.log(JSON.stringify({ object: "sweep", results }));
    const failed = results.some((x) => /^(error|failed):/.test(x));
    return new Response(JSON.stringify({ results }), { status: failed ? 502 : 200, headers: { "Content-Type": "application/json" } });
  }
  const raw = new Uint8Array(await req.arrayBuffer());
  if (!(await signatureOk(raw, req.headers.get("x-hub-signature-256")))) return new Response("bad signature", { status: 401 });
  let body: any;
  try { body = JSON.parse(new TextDecoder().decode(raw)); } catch { return new Response("bad json", { status: 400 }); }
  const results: string[] = [];
  for (const entry of body?.entry ?? []) {
    for (const ch of entry?.changes ?? []) {
      if (ch?.field === "comments") results.push(await handleComment(ch.value));
    }
  }
  console.log(JSON.stringify({ object: body?.object, results }));
  return new Response(JSON.stringify({ ok: true }), { status: 200, headers: { "Content-Type": "application/json" } });
});

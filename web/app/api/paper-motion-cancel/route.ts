// POST /api/paper-motion-cancel — 요청·처리 중·완료 결과를 철회한다. body: { id } (잡 id). 파일은 워커가 다음 순회에 지운다.
import { NextResponse } from "next/server";
import { httpStatusFor, parseJobId, parsePmError } from "@/lib/paperMotion";
import { paperMotionGate } from "@/lib/paperMotionServer";

export async function POST(request: Request) {
  const gate = await paperMotionGate();
  if ("denied" in gate) return gate.denied;

  const body = await request.json().catch(() => null);
  const keys = body && typeof body === "object" ? Object.keys(body) : [];
  const id = parseJobId(body?.id);
  if (!id || keys.some((k) => k !== "id")) {
    return NextResponse.json({ error: "id 하나만 보내야 한다", code: "bad_input" }, { status: 400 });
  }
  const { data, error } = await gate.client.rpc("pm_cancel", { p: { id } });
  if (error) {
    const e = parsePmError(error.message);
    return NextResponse.json({ error: e.message, code: e.code }, { status: httpStatusFor(e.code) });
  }
  return NextResponse.json({ ok: true, job: data });
}

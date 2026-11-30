// POST /api/paper-motion-request — 논문 2.5D 모션(한국어) 요청. body: { paper_id } 하나뿐.
// 전용 큐에만 적재한다. 기존 지시서·렌더 큐·공개 저장소·발행 경로를 건드리지 않는다.
// 기본 OFF(PAPER_MOTION_ENABLED), 전용 시험 DB 만, force·버전·언어·컷 키는 거절. 검사는 DB 함수(pm_request)가 서버에서 한다.
import { NextResponse } from "next/server";
import { httpStatusFor, parsePmError, parseRequestBody } from "@/lib/paperMotion";
import { paperMotionGate } from "@/lib/paperMotionServer";

export async function POST(request: Request) {
  const gate = await paperMotionGate();
  if ("denied" in gate) return gate.denied;

  const parsed = parseRequestBody(await request.json().catch(() => null));
  if (!parsed.ok) return NextResponse.json({ error: parsed.error, code: "bad_input" }, { status: 400 });

  const { data, error } = await gate.client.rpc("pm_request", { p: { paper_id: parsed.paperId } });
  if (error) {
    const e = parsePmError(error.message);
    return NextResponse.json({ error: e.message, code: e.code }, { status: httpStatusFor(e.code) });
  }
  const { pins: _pins, request_key: _key, attempt_token: _token, ...job } = (data ?? {}) as Record<string, unknown>;
  return NextResponse.json({ ok: true, job }, { status: job.duplicate ? 200 : 202 });
}

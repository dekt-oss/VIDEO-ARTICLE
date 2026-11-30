// POST /api/paper-motion-approve — 운영자가 "이 대본·초안으로 논문 모션을 만든다"를 명시적으로 승인한다. body: { paper_id } 하나뿐.
// 현재 대본·초안의 해시를 전용 승인 스냅샷에 남긴다. published.final_script("[영상] <주소>" 로 덮어써질 수 있음)는 승인 원천이 아니다.
import { NextResponse } from "next/server";
import { httpStatusFor, parsePmError, parseRequestBody } from "@/lib/paperMotion";
import { paperMotionGate } from "@/lib/paperMotionServer";

export async function POST(request: Request) {
  const gate = await paperMotionGate();
  if ("denied" in gate) return gate.denied;

  const parsed = parseRequestBody(await request.json().catch(() => null));
  if (!parsed.ok) return NextResponse.json({ error: parsed.error, code: "bad_input" }, { status: 400 });

  const { data, error } = await gate.client.rpc("pm_approve", { p: { paper_id: parsed.paperId } });
  if (error) {
    const e = parsePmError(error.message);
    return NextResponse.json({ error: e.message, code: e.code }, { status: e.code === "not_approvable" ? 409 : httpStatusFor(e.code) });
  }
  return NextResponse.json({ ok: true, state: data });
}

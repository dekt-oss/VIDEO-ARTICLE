// GET /api/paper-motion-status?paper_id= — 자격(정확한 DOI·전용 승인 스냅샷·기본 OFF)과 최근 잡 상태. 운영자 전용.
// visible=false 면 화면은 패널 자체를 그리지 않는다.
import { NextResponse } from "next/server";
import { parsePmError, parseRequestBody } from "@/lib/paperMotion";
import { paperMotionGate } from "@/lib/paperMotionServer";

export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  const gate = await paperMotionGate();
  if ("denied" in gate) return gate.denied;

  const parsed = parseRequestBody({ paper_id: new URL(request.url).searchParams.get("paper_id") });
  if (!parsed.ok) return NextResponse.json({ error: parsed.error, code: "bad_input" }, { status: 400 });

  const { data, error } = await gate.client.rpc("pm_status", { p: { paper_id: parsed.paperId } });
  if (error) {
    const e = parsePmError(error.message);
    return NextResponse.json({ error: e.message, code: e.code }, { status: 500 });
  }
  return NextResponse.json(data, { headers: { "Cache-Control": "private, no-store" } });
}

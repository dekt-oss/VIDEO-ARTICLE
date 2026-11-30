// GET /api/paper-motion-result?id= — 운영자 전용 비공개 결과 재생(공개 저장소 주소가 아니다).
// 완료(done)·미만료·승인/핀 불변(DB 가 철회 여부 판정)·파일 SHA 일치일 때만 내준다. Range 지원(<video> 재생·탐색).
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { NextResponse } from "next/server";
import { isSafeResultName, parseJobId, parsePmError, parseRange } from "@/lib/paperMotion";
import { paperMotionGate } from "@/lib/paperMotionServer";

export const dynamic = "force-dynamic";
const PRIVATE = { "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff" };

export async function GET(request: Request) {
  const gate = await paperMotionGate();
  if ("denied" in gate) return gate.denied;

  const id = parseJobId(new URL(request.url).searchParams.get("id"));
  if (!id) return NextResponse.json({ error: "id 가 올바르지 않다" }, { status: 400 });
  const dir = process.env.PAPER_MOTION_RESULT_DIR;
  const bucket = process.env.PAPER_MOTION_STORAGE_BUCKET;
  if (bucket ? bucket !== "paper-motion-results" : !dir) {
    return NextResponse.json({ error: "비공개 결과 저장소가 설정돼 있지 않다" }, { status: 503 });
  }

  const { data, error } = await gate.client.rpc("pm_get", { p: { id } });
  if (error) {
    const e = parsePmError(error.message);
    return NextResponse.json({ error: e.message, code: e.code }, { status: e.code === "not_found" ? 404 : 500 });
  }
  const job = data as { status: string; output_name: string | null; output_sha256: string | null };
  if (job.status !== "done" || !isSafeResultName(job.output_name)) {
    return NextResponse.json({ error: "재생할 결과가 없다", status: job.status }, { status: 410 });
  }
  let bytes: Buffer;
  try {
    if (bucket) {
      const { data: object, error: downloadError } = await gate.client.storage.from(bucket).download(job.output_name);
      if (downloadError || !object) throw new Error("private result unavailable");
      bytes = Buffer.from(await object.arrayBuffer());
    } else {
      bytes = await readFile(path.join(dir!, job.output_name));
    }
  } catch {
    return NextResponse.json({ error: "결과 파일이 없다" }, { status: 410 });
  }
  if (createHash("sha256").update(bytes).digest("hex") !== job.output_sha256) {
    return NextResponse.json({ error: "결과 파일 해시가 기록과 다르다" }, { status: 410 });
  }
  const range = parseRange(request.headers.get("range"), bytes.length);
  const base = { ...PRIVATE, "Content-Type": "video/mp4", "Accept-Ranges": "bytes", "Content-Disposition": "inline" };
  if (range) {
    const part = bytes.subarray(range.start, range.end + 1);
    return new NextResponse(new Uint8Array(part), {
      status: 206,
      headers: { ...base, "Content-Range": `bytes ${range.start}-${range.end}/${bytes.length}`, "Content-Length": String(part.length) },
    });
  }
  return new NextResponse(new Uint8Array(bytes), { status: 200, headers: { ...base, "Content-Length": String(bytes.length) } });
}

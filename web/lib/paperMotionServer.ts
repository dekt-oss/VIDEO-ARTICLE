// 논문 2.5D 모션 전용 라우트의 문(gate) — 서버 전용. 기존 지시서·렌더 큐·발행 라우트의 DB 연결과 섞이지 않는다.
//   1) 기본 OFF: PAPER_MOTION_ENABLED=1 이 없으면 404 로 끝낸다(DB 호출 0).
//   2) 무키 개발 예외 없음: OPERATOR_KEY 가 없으면 NODE_ENV=development 여도 503 (일반 requireOperator 는 개발에서 무키 통과).
//   3) PAPER_MOTION_SUPABASE_URL 필수. 운영 앱 DB 키는 명시적으로 켰고 두 URL이 같은 경우에만 재사용한다.
import { createClient, type SupabaseClient } from "@supabase/supabase-js";
import { NextResponse } from "next/server";

import { requireOperator } from "@/lib/apiGuard";
import { paperMotionServerEnabled } from "@/lib/paperMotion";

export async function paperMotionGate(): Promise<{ denied: NextResponse } | { client: SupabaseClient }> {
  if (!paperMotionServerEnabled(process.env)) {
    return { denied: NextResponse.json({ error: "disabled", code: "disabled" }, { status: 404 }) };
  }
  if (!process.env.OPERATOR_KEY) {
    return { denied: NextResponse.json({ error: "운영자 키가 필요합니다(개발 예외 없음)", code: "operator_key_required" }, { status: 503 }) };
  }
  const denied = await requireOperator();
  if (denied) return { denied };
  const url = process.env.PAPER_MOTION_SUPABASE_URL;
  const useAppDb = process.env.PAPER_MOTION_USE_APP_DB === "1"
    && url?.startsWith("https://")
    && url === process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = useAppDb ? process.env.SUPABASE_SERVICE_KEY : process.env.PAPER_MOTION_SUPABASE_KEY;
  if (!url || !key) {
    return { denied: NextResponse.json({ error: "전용 DB 설정이 없습니다", code: "not_configured" }, { status: 503 }) };
  }
  return { client: createClient(url, key, { auth: { persistSession: false, autoRefreshToken: false } }) };
}

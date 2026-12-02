// POST /api/report-directive-approve — 지시서 승인 → 렌더 큐 + report-video.yml(render) 트리거.
// body: { directive_id, langs? }. api/directive-approve(논문) 미러(report_* 타깃).
import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { triggerReportRender } from "@/lib/trigger-render";
import { requireOperator } from "@/lib/apiGuard";
import { queueWriter } from "@/lib/supabase/admin";
import { RENDER_STATUS_ACTIVE } from "@/lib/renderStatus";
import { reportApprovalBlockReasons } from "@/lib/approvalGate";
import { isReportMotion, savedMotionBlockReasons } from "@/lib/reportMotionGate";
import { blockLabel } from "@/lib/blockLabels";

export async function POST(request: Request) {
  // 비용·발행 라우트 — 운영자 키 게이트(web/lib/apiGuard.ts).
  const denied = await requireOperator();
  if (denied) return denied;

  const supabase = queueWriter(createClient());
  const body = await request.json().catch(() => null);
  if (!body?.directive_id) {
    return NextResponse.json({ error: "directive_id required" }, { status: 400 });
  }

  const { data: directive } = await supabase
    .from("report_directives")
    .select("id, report_id, status, version_type, header, cuts")
    .eq("id", body.directive_id)
    .maybeSingle();
  if (!directive) return NextResponse.json({ error: "directive 없음" }, { status: 404 });

  const motion = isReportMotion(directive);
  if (motion) {
    const { data: draft, error } = await supabase.from("report_drafts")
      .select("fact_sheet,financial_reasoning").eq("report_id", directive.report_id).maybeSingle();
    if (error) return NextResponse.json({ error: "모션 근거 조회 실패" }, { status: 500 });
    const reasons = savedMotionBlockReasons(directive.header ?? {}, directive.cuts, draft?.fact_sheet,
      draft?.financial_reasoning);
    if (reasons.length) {
      return NextResponse.json({ error: reasons.map(blockLabel).join(" · "),
        block_reasons: reasons, force_allowed: false }, { status: 409 });
    }
  }

  // 승인 시 컷에서 다시 계산한다. 생성 뒤 편집된 길이도 source adequacy 상한을 넘으면 막아야 한다.
  // 엔진에서만 판단 가능한 claim-id 오류와 설명 게이트는 helper가 저장값에서 보존한다.
  const blockReasons = reportApprovalBlockReasons(
    directive.header as Parameters<typeof reportApprovalBlockReasons>[0],
    directive.cuts as Parameters<typeof reportApprovalBlockReasons>[1],
  );
  if (blockReasons.length > 0) {
    if (!body.force) {
      return NextResponse.json(
        { error: "설명판형 필수 조건 미달 — 지시서를 재생성하세요.", block_reasons: blockReasons },
        { status: 409 }
      );
    }
    // 우회는 허용하되 조용히 넘기지 않는다(운영 사고 추적용).
    console.warn(
      `[report-directive-approve] explainer 게이트 우회: directive=${body.directive_id} 사유=${blockReasons.join(",")}`
    );
  }

  const ALLOWED = ["ko", "en"];
  const reqLangs: string[] = Array.isArray(body.langs) ? body.langs : ["ko"];
  const langs = [...new Set(reqLangs.filter((l) => ALLOWED.includes(l)))];
  if (langs.length === 0) langs.push("ko");
  // 모션그래픽은 장면 글자가 한국어라 한국어만 렌더한다(engine config.MOTION_LANGS).
  if (motion) langs.splice(0, langs.length, "ko");

  const { error: upErr } = await supabase
    .from("report_directives")
    .update({ status: "approved", approved_at: new Date().toISOString() })
    .eq("id", body.directive_id);
  if (upErr) return NextResponse.json({ error: upErr.message }, { status: 500 });

  const { data: activeJobs } = await supabase
    .from("report_render_jobs")
    .select("id, lang")
    .eq("directive_id", body.directive_id)
    .in("status", RENDER_STATUS_ACTIVE);   // ★ lib/renderStatus 가 정본
  const activeLangs = new Set((activeJobs ?? []).map((j) => j.lang ?? "ko"));

  const toInsert = langs
    .filter((l) => !activeLangs.has(l))
    .map((l) => ({ directive_id: body.directive_id, status: "queued", progress: 0, lang: l }));
  if (toInsert.length > 0) {
    const { error: jobErr } = await queueWriter(supabase).from("report_render_jobs").insert(toInsert);
    if (jobErr) return NextResponse.json({ error: jobErr.message }, { status: 500 });
  }

  const trig = await triggerReportRender("render");
  return NextResponse.json({ ok: true, status: "queued", langs, rendering: trig.triggered });
}

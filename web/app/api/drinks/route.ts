// POST /api/drinks — 주류 공장의 모든 쓰기. body: { action, payload }
//
// 동작 목록·URL 정규화·오류 변환은 lib/drinks/actions.ts, 상태 전이·소유 관계·동시 수정 검사는
// DB 함수(0050)가 한다. 이 라우트는 운영자 게이트 → service key rpc 연결만 한다.
// ★ 렌더·업로드·발행 큐(triggerRender·triggerDraft·trigger-publish)를 쓰지 않는다 — 주류는 유료 생성·외부 발행
//   경로로 이어질 길이 없어야 한다. 깨우는 워크플로는 수집 워커(drinks-collect.yml)·로컬·무료 제작 워커
//   (drinks-produce.yml)·밈 제작 워커(drinks-meme.yml, 로컬·무료)·소재 개발 워커(drinks-develop.yml)·
//   밈 틀 정밀화 워커(drinks-apify.yml, [쓰자] 클릭 승인분만 — 2026-11-02) 다섯뿐이다(tests/test_drinks_phase_a_guards.py 가 감시).
import { NextResponse } from "next/server";

import { requireOperator } from "@/lib/apiGuard";
import { createAdminClient } from "@/lib/supabase/admin";
import { runDrinksAction } from "@/lib/drinks/actions";
import { triggerWorkflow } from "@/lib/trigger-render";

export async function POST(request: Request) {
  const denied = await requireOperator();
  if (denied) return denied;
  // anon 폴백 없음: 주류 표는 anon 권한이 아예 없어서 폴백하면 엉뚱한 권한 오류만 난다.
  const admin = createAdminClient();
  if (!admin) {
    return NextResponse.json(
      { error: "서버에 SUPABASE_SERVICE_KEY 가 없어 저장할 수 없습니다.", code: "service_key_missing" },
      { status: 503 }
    );
  }
  const body = await request.json().catch(() => null);
  const action = (body as { action?: unknown } | null)?.action;
  if ((action === "request_jjeri_episode" || action === "approve_jjeri_episode")
      && process.env.DRINKS_JJERI_GENERATE_ENABLED === "0") {
    return NextResponse.json({ error: "째리 지시서 생성이 꺼져 있습니다.", code: "jjeri_generation_disabled" }, { status: 503 });
  }
  if (action === "request_jjeri_episode"
      && (body as { payload?: { format?: unknown } } | null)?.payload?.format === "jjeri_anatomy"
      && process.env.DRINKS_JJERI_ANATOMY_GENERATE_ENABLED === "0") {
    return NextResponse.json({ error: "째리 해부 지시서 생성이 꺼져 있습니다.", code: "jjeri_anatomy_generation_disabled" }, { status: 503 });
  }
  if ((action === "request_jjeri_render" || action === "request_jjeri_anatomy_render") && process.env.DRINKS_JJERI_ENABLED === "0") {
    return NextResponse.json({ error: "째리의 술 수업 렌더가 꺼져 있습니다.", code: "jjeri_disabled" }, { status: 503 });
  }
  if (action === "wake_develop") {
    // 이미 큐에 있는 근거·대본 요청을 다시 깨우기만 한다(새 요청·돈 없음). 워커는 결재 안의 요청만 처리한다.
    return NextResponse.json({ result: { woke: true }, dispatch: await triggerWorkflow("drinks-develop.yml", null) });
  }
  const res = await runDrinksAction((fn, p) => admin.rpc(fn, { p }), body);
  if (res.status === 200 && (body as { action?: unknown } | null)?.action === "request_run") {
    // 실행은 큐에 들어갔다. 토큰이 없으면 다음 일일 실행(KST 06:30)이 가져간다 — 화면이 그 사실을 보여준다.
    res.body.dispatch = await triggerWorkflow("drinks-collect.yml", null);
  }
  // 설명형 지시서·조립도 0원 작업이라 같은 제작 워커를 깨운다. 구매(explainer_request_buy)는 깨우지 않는다 — 실호출 스위치를 켠 워커만 처리할 수 있다.
  const renderAction = (body as { action?: unknown } | null)?.action;
  if (res.status === 200 && (renderAction === "request_render" || renderAction === "request_jjeri_render" || renderAction === "request_jjeri_anatomy_render" || renderAction === "explainer_request_plan" || renderAction === "explainer_request_assemble"
      || renderAction === "studio_generate")
      && (res.body.result as { existing?: boolean } | undefined)?.existing !== true) {
    res.body.dispatch = await triggerWorkflow("drinks-produce.yml", null);
  }
  // 그림 구매(사진클레이, 2026-11-10 운영자 "웹에서도 승인하면 자동으로"). 클립 편은 그 작업기가 거절하고 운영자 PC 워커가 산다.
  if (res.status === 200 && renderAction === "explainer_request_buy"
      && (res.body.result as { existing?: boolean } | undefined)?.existing !== true) {
    res.body.dispatch = await triggerWorkflow("drinks-explainer-buy.yml", null);
  }
  const go = res.body.result as { due_now?: boolean; publish_at?: string } | undefined;
  if (res.status === 200 && action === "publication_go" && go?.due_now === true) {
    // [게시](지금): 예약 크론이 꺼져 있어도 바로 올라가게 발행 워커를 깨운다. 실제 게시 여부는 워커가 DB 조건(계정·승인·시각)으로 다시 잰다.
    res.body.dispatch = await triggerWorkflow("drinks-publish.yml", null);
  } else if (res.status === 200 && action === "publication_go" && go?.publish_at) {
    // [예약 게시]: GitHub 크론은 하루 서너 번만 돈다(실측) — 예약 시각에 맞춰 깨우는 워크플로를 하나 건다(2026-11-18).
    res.body.dispatch = await triggerWorkflow("drinks-publish-at.yml", null, { at: new Date(go.publish_at).toISOString() });
  }
  if (res.status === 200 && action === "meme_draft_action"
      && (res.body.result as { status?: string } | undefined)?.status === "approved") {
    // 밈 제작 워커(로컬 렌더, 유료 키 없음). 토큰이 없으면 큐에만 남는다. 게시는 하지 않는다.
    res.body.dispatch = await triggerWorkflow("drinks-meme.yml", null);
  }
  if (res.status === 200 && action === "ig_card_use_refine"
      && (res.body.result as { refine?: { queued?: boolean } } | undefined)?.refine?.queued === true) {
    // 밈 틀 정밀화 워커(Apify + 영상 분석, 클릭 승인 1회분 — 상한·월 한도는 DB 가 센다). 토큰이 없으면 큐에만 남는다. 게시는 하지 않는다.
    res.body.dispatch = await triggerWorkflow("drinks-apify.yml", null);
  }
  // 콘텐츠 스튜디오(0076): 초안 준비·수정 지시는 개발 워커를, 생성(새 제작 작업)은 위의 제작 워커를 깨운다.
  const studio = res.body.result as { queued?: boolean; existing?: boolean } | undefined;
  const queued = action === "studio_prepare" || action === "studio_rewrite" || action === "studio_start"
    ? { queued: action === "studio_rewrite" || studio?.queued === true, existing: studio?.existing }
    : action === "pick_topic"
    // [이걸로]: 이어 만들기 요청이 새로 들어갔을 때만 깨운다(밈·이미 있는 초안은 큐에 안 들어간다).
    ? (res.body.result as { chain?: { queued?: boolean; existing?: boolean } } | undefined)?.chain
    : action === "apply_rescue" ? { queued: true, existing: (res.body.result as { existing?: boolean } | undefined)?.existing }
    : action === "request_develop" || action === "request_jjeri_episode" ? { queued: true, existing: studio?.existing } : null;
  if (res.status === 200 && queued?.queued && queued.existing !== true) {
    // 소재 개발 워커(근거 초안·대본 초안). 토큰이 없으면 큐에만 남고 화면이 그 사실을 보여준다. 돈은 워커가 결재 안에서만 쓴다.
    res.body.dispatch = await triggerWorkflow("drinks-develop.yml", null);
  }
  return NextResponse.json(res.body, { status: res.status });
}

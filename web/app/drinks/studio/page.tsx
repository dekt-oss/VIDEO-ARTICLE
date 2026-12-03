// 콘텐츠 스튜디오(/drinks/studio?topic=) — ① 소재 고르기 ② 초안 다듬기 ③ 버전·생성. 운영자 확정 목업(2026-11-07) 기준.
// 계약: docs/deviation-drinks-studio.md · supabase/migrations/0076_drinks_studio.sql. 규칙은 전부 DB 함수이고, 이 화면은 보여 주고 요청만 한다.
// ★ 실패를 빈 목록으로 바꾸지 않는다 — 읽기 실패는 그 칸에 이유를 적는다.
import "./studio.css";

import StudioClient, { type StudioCollectItem, type StudioOutput, type StudioProduction, type StudioPublish, type StudioResultFile } from "@/components/drinks/studio/StudioClient";
import { HeldTab, MineSection, STUDIO_TABS, StudioTabNav, type StudioTab } from "@/components/drinks/studio/StudioTabs";
import ManualEntry from "@/components/drinks/topics/ManualEntry";
import { JjeriEpisodePanel, type JjeriGeneration } from "@/components/drinks/JjeriEpisodePanel";
import QuickStart from "@/components/drinks/studio/QuickStart";
import WeeklyBudgetCard from "@/components/drinks/topics/WeeklyBudgetCard";
import { seoulDateOf, todayInSeoul } from "@/lib/date";
import { pickDefaults, weekOptions } from "@/lib/drinks/pickModal";
import { loadPlanProduction } from "@/lib/drinks/productionQueries";
import { loadPublishBoard } from "@/lib/drinks/publishQueries";
import { INSUFFICIENT, activePlan, type StudioLane, type StudioStatus } from "@/lib/drinks/studio";
import { isStopped } from "@/lib/drinks/studioList";
import { loadStudioCandidates } from "@/lib/drinks/topicsQueries";
import { loadWeeklyBudget } from "@/lib/drinks/weeklyBudget";
import { PLATFORM_LABEL } from "@/lib/drinks/discovery";
import { CATEGORY_LABEL } from "@/lib/drinks/model";
import { createAdminClient } from "@/lib/supabase/admin";
import { selectIn } from "@/lib/supabase/chunked";

export const dynamic = "force-dynamic";

const ID = /^[0-9a-f-]{36}$/i;

/** "naver_cafe:온미르클럽 · naver_blog:…" → "네이버 카페 온미르클럽 · …"(앞 두 곳만). */
function pathLabel(path: string | null): string | null {
  if (!path) return null;
  const parts = path.split(" · ").map((x) => { const [p, ...rest] = x.split(":"); return `${PLATFORM_LABEL[p] ?? p}${rest.length ? ` ${rest.join(":")}` : ""}`; });
  return parts.slice(0, 2).join(" · ") + (parts.length > 2 ? ` 외 ${parts.length - 2}곳` : "");
}

const isTest = (title: string) => title.startsWith("[테스트]");

export default async function StudioPage(props: { searchParams: Promise<{ topic?: string; tab?: string; page?: string; lane?: string; show?: string }> }) {
  const sp = await props.searchParams;
  const db = createAdminClient();
  if (!db) return <main className="container"><p className="banner-warn">서버에 SUPABASE_SERVICE_KEY 가 없어 읽을 수 없습니다.</p></main>;
  const topicId = sp.topic && ID.test(sp.topic) ? sp.topic : null;
  const lane: StudioLane | null = sp.lane === "card" || sp.lane === "explainer" ? sp.lane : null;
  const tab: StudioTab | null = !topicId && sp.tab && sp.tab in STUDIO_TABS ? (sp.tab as StudioTab) : null;
  if (tab) {
    return (
      <main className="container">
        <div className="dk-head"><p className="dk-eyebrow">CONTENT STUDIO</p><h1 className="dk-h1">{STUDIO_TABS[tab]}</h1></div>
        <StudioTabNav tab={tab} />
        {tab === "mine" && <MineSection />}
        {tab === "held" && <HeldTab page={Math.max(1, Number(sp.page) || 1)} />}
      </main>
    );
  }

  // 이번 주 한도 줄을 먼저 확보한다(없으면 DB 가 만든다).
  const wb = await loadWeeklyBudget();
  // 이미 있는 소재(제외·중복 처리 포함) — 같은 이야기를 후보로 다시 올리지 않는다. 시험 소재는 세지 않는다.
  const known = await db.from("drink_topics").select("id, title, question, status, categories, discovery_platforms, updated_at, series, presentation, publish_targets")
    .order("updated_at", { ascending: false }).range(0, 999);
  const knownRows = (known.data ?? []) as { id: string; title: string; question: string; status: string; categories: string[] | null; discovery_platforms: string[] | null; series?: string | null;
    presentation?: string | null; publish_targets?: string[] | null }[];
  const mineRows = knownRows.filter((t) => ["researching", "ready", "selected"].includes(t.status) && !isTest(t.title)).slice(0, 15);
  const mineIds = mineRows.map((t) => t.id);
  const [cands, lastRes, planRes, statusRes] = await Promise.all([
    loadStudioCandidates(knownRows.filter((t) => !isTest(t.title)).map((t) => ({ id: t.id, text: `${t.title} ${t.question}`, categories: t.categories ?? [] }))),
    mineIds.length ? db.from("drink_develop_requests").select("topic_id, status, error_code, created_at").in("topic_id", mineIds).neq("kind", "jjeri").order("created_at", { ascending: false }).range(0, 999) : Promise.resolve({ data: [], error: null }),
    mineIds.length ? db.from("drink_plan_revisions").select("topic_id, format, plan_status").in("topic_id", mineIds).in("plan_status", ["draft", "approved"]).is("blocked_at", null).range(0, 999) : Promise.resolve({ data: [], error: null }),
    topicId ? db.rpc("drinks_studio_status", { p: { topic_id: topicId } }) : Promise.resolve(null),
  ]);

  const items: StudioCollectItem[] = [];
  const problems: string[] = [];
  if (known.error) problems.push(`만들고 있는 소재: ${known.error.message}`);
  if (lastRes.error) problems.push(`소재 진행 상태: ${lastRes.error.message} — 멈춘 소재가 섞여 보일 수 있어요`);
  if (planRes.error) problems.push(`초안 형식: ${planRes.error.message}`);
  const lastByTopic = new Map<string, { status: string; error_code: string | null }>();
  for (const r of (lastRes.data ?? []) as { topic_id: string; status: string; error_code: string | null }[]) if (!lastByTopic.has(r.topic_id)) lastByTopic.set(r.topic_id, r);
  const plans = (planRes.data ?? []) as { topic_id: string; format: string }[];
  const stopped: string[] = [];
  for (const t of mineRows) {
    // 자료 부족 등으로 멈춘 소재는 다시 눌러도 같은 실패다 — 고를 목록에서 뺀다(내 소재 탭에는 남는다).
    if (isStopped(lastByTopic.get(t.id), INSUFFICIENT) && !plans.some((p) => p.topic_id === t.id)) { stopped.push(t.title); continue; }
    items.push({ key: `t:${t.id}`, started: [], drafts: [], collectedOn: null, topicId: t.id, candidateId: null, title: t.title, question: t.question,
      kind: (t.categories ?? []).map((c) => CATEGORY_LABEL[c as keyof typeof CATEGORY_LABEL] ?? c).join(" · ") || "주제 미정",
      origin: (t.discovery_platforms ?? []).map((p) => PLATFORM_LABEL[p] ?? p).join(" · ") || "직접 등록한 소재",
      angle: null, inProgress: true, payload: {} });
  }
  let summary: string | undefined;
  if (cands.state !== "ok") problems.push(`수집함: ${cands.state === "failed" ? cands.error : "서버 키 없음"}`);
  else {
    if (cands.data.evidenceProblem) problems.push(`근거 수: ${cands.data.evidenceProblem} — 근거가 없는 후보가 섞여 보일 수 있어요`);
    summary = `매일 아침(KST 06:30) 새 질문을 모아요. 수집한 날짜별로, 최신 날짜부터 보여요. 수집한 질문 ${cands.data.total}개 중 자동으로 초안까지 만들 수 있는 것만 보여요. 비슷한 질문은 하나로 묶었어요.${cands.data.scanCapped ? ` 최근 ${cands.data.scanCapped}묶음까지만 자료를 확인했어요 — 더 오래된 질문은 여기 안 보여요.` : ""}${stopped.length ? ` 자료가 부족해 멈춘 소재 ${stopped.length}개(${stopped.slice(0, 3).map((x) => `“${x}”`).join(", ")}${stopped.length > 3 ? " 등" : ""})는 목록에서 뺐어요 — 이유는 [내 소재] 탭에서 볼 수 있어요.` : ""}`;
    for (const { candidate: c, merged } of cands.data.rows) {
      const d = pickDefaults(c.key_question);
      items.push({ key: `c:${c.id}`, started: [], drafts: [], collectedOn: seoulDateOf(c.created_at), topicId: c.promoted_topic_id, candidateId: c.promoted_topic_id ? null : c.id, title: d.title, question: d.question,
        kind: d.categories.map((x) => CATEGORY_LABEL[x]).join(" · ") || "주제 미정",
        origin: [pathLabel(c.discovery_path), c.interest?.items ? `글 ${c.interest.items}개에서 나온 질문` : null, merged ? `비슷한 질문 ${merged}개 합침` : null]
          .filter(Boolean).join(" · ") || "수집된 질문",
        angle: c.reader_value ?? c.first_scene ?? null, inProgress: false,
        payload: { candidate_id: c.id, title: d.title, question: d.question, categories: d.categories, ...(c.reader_value ? { reader_value: c.reader_value } : {}) } });
    }
  }

  let status: StudioStatus | null = null;
  let statusProblem: string | null = null;
  if (statusRes) {
    if (statusRes.error) statusProblem = statusRes.error.message;
    else status = statusRes.data as StudioStatus;
  }
  if (status && !items.some((x) => x.topicId === status!.topic.id)) {
    items.unshift({ key: `t:${status.topic.id}`, started: [], drafts: [], collectedOn: null, topicId: status.topic.id, candidateId: null, title: status.topic.title, question: status.topic.question,
      kind: "", origin: "", angle: null, inProgress: true, payload: {} });
  }

  // 2026-12-03 운영자: "내가 주제를 제시하는 게 메인, 수집은 서브" — 첫 화면은 입력창 + 진행 중만. 수집 후보는 ?show=candidates 에서.
  const showCandidates = sp.show === "candidates";
  const candidateCount = items.filter((i) => !i.inProgress).length;
  const listItems = topicId || showCandidates ? items : items.filter((i) => i.inProgress);

  // 소재마다 시작한 유형·초안이 있는 유형. ① 화면이 어느 소재든 유형을 고르게 하고, 고른 유형에 맞는 일(열기·만들기·더하기)을 정한다.
  const picks = await selectIn<{ topic_id: string; format_intent: string }>(items.flatMap((i) => (i.topicId ? [i.topicId] : [])),
    (ids) => db.from("drink_topic_format_picks").select("topic_id, format_intent").in("topic_id", ids), "drink_topic_format_picks.topic_id");
  const intentOf = (format: string) => (format === "carousel" ? "card" : "explainer");
  for (const it of items) {
    it.started = picks.filter((p) => p.topic_id === it.topicId && p.format_intent !== "meme").map((p) => p.format_intent);
    const own = status && status.topic.id === it.topicId ? status.plans.filter((p) => p.current && !p.blocked).map((p) => p.format) : plans.filter((p) => p.topic_id === it.topicId).map((p) => p.format);
    it.drafts = [...new Set(own.map(intentOf))];
  }

  // 제작·검수·등록 상태: 승인된 초안의 최신 파일 묶음(서명 URL 1시간). 파일·검사 결과가 있는 것만 '완료'다.
  let files: StudioResultFile[] = [];
  let resultProblem: string | null = null;
  let production: StudioProduction | null = null;
  let publish: StudioPublish | null = null;
  const plan = activePlan(status, lane);
  if (plan && plan.plan_status === "approved") {
    const prod = await loadPlanProduction(plan.plan_revision_id);
    if (prod.state !== "ok") resultProblem = prod.state === "failed" ? prod.error : "제작 결과를 읽지 못했습니다";
    else {
      const latest = prod.data.manifests[0] ?? null;
      const active = prod.data.jobs.find((j) => j.status === "queued" || j.status === "running");
      files = latest ? latest.files.map((f) => ({ role: f.role, position: f.position, mime: f.mime, url: f.url, urlError: f.urlError,
        width: f.width, height: f.height, jobId: latest.manifest.job_id, reviewStatus: latest.review?.status ?? null,
        qa: (latest.review?.qa_summary as { ok?: boolean } | undefined)?.ok ?? null })) : [];
      production = {
        explainer: prod.data.explainer.is_explainer ? prod.data.explainer : null,
        activeJob: active ? { renderer: active.renderer, status: active.status } : null,
        outputReview: latest?.review ? { id: latest.review.id, version: latest.review.version, status: latest.review.status, hasReel: latest.files.some((f) => f.role === "final_video") } : null,
      };
      if (production.outputReview?.status === "approved") {
        const board = await loadPublishBoard();
        if (board.state === "ok") {
          const reqs = board.data.requests.filter((r) => r.plan_revision_id === plan.plan_revision_id && !["canceled"].includes(r.status));
          const req = reqs[0] ?? null;
          const shape = (r: typeof req) => r ? { id: r.id, version: r.version, status: r.status, approval_digest: r.approval_digest ?? null, caption: r.caption ?? null, publish_at: r.publish_at ?? null, external_url: r.external_url ?? null, account_id: r.account_id } : null;
          publish = {
            accounts: board.data.accounts.filter((a) => a.status !== "disabled" && a.publish_enabled).map((a) => ({ id: a.id, label: `${a.display_name} · ${a.external_account_id}`, postTypes: a.capabilities?.post_types ?? [], platform: a.platform })),
            requests: reqs.map((r) => shape(r)!),
            aiLabel: board.data.ai_label_text ?? null,
            categories: knownRows.find((t) => t.id === status?.topic.id)?.categories ?? [],
            request: shape(req),
          };
        }
      }
    }
  }

  // 째리 지시서(술 수업·해부 전용 엔진)는 그 분류로 넣은 소재에만 — 그 밖은 아래 한 길(대본 → 모션그래픽)만 보인다(2026-12-04).
  // 분류가 없는 옛 소재(0097 전)는 예전처럼 보인다 — 진행 중인 째리 지시서로 들어갈 길을 지우지 않는다(독립 검사 ⚠️).
  const topicSeries = knownRows.find((t) => t.id === topicId)?.series ?? null;
  const jjeriSeries = topicSeries === null || ["class", "anatomy"].includes(topicSeries);
  const jjeri = topicId && jjeriSeries && lane !== "card" && process.env.DRINKS_JJERI_GENERATE_ENABLED !== "0"
    ? await db.rpc("drinks_jjeri_generation_status", { p: { topic_id: topicId } }) : null;
  const generation = jjeri?.data as JjeriGeneration | null;
  const sel = topicId ? knownRows.find((t) => t.id === topicId) : undefined;
  const output: StudioOutput | null = sel ? { presentation: sel.presentation === "dialogue" ? "dialogue" : "explain",
    targets: ((sel.publish_targets ?? ["instagram", "youtube"]).filter((x) => x === "instagram" || x === "youtube") as StudioOutput["targets"]) } : null;
  return (
    <main className="container container--dw">
      {jjeri?.error && <p className="banner-warn">째리 지시서 상태를 조회하지 못했습니다. 생성용 DB 적용 상태를 확인하세요.</p>}
      {topicId && generation && <JjeriEpisodePanel key={`${topicId}-${generation.request?.request_id ?? "new"}`} topicId={topicId} generation={generation}
        defaultFormat={knownRows.find((t) => t.id === topicId)?.series === "anatomy" ? "jjeri_anatomy" : "jjeri_class"}
        anatomyEnabled={process.env.DRINKS_JJERI_ANATOMY_GENERATE_ENABLED !== "0"} />}
      <StudioClient items={listItems} problems={problems} status={status} statusProblem={statusProblem} files={files} resultProblem={resultProblem}
        selectedTopicId={topicId} today={todayInSeoul()} lane={lane} production={production} publish={publish} output={output}
        summary={topicId || showCandidates ? summary : undefined} listMode={topicId || showCandidates ? "candidates" : "mine"}
        pickContext={{ week: weekOptions(todayInSeoul(), 1)[0].value, budgetId: wb.state === "ok" ? wb.data?.budget_id ?? null : null }}
        header={<><StudioTabNav tab={null} />{!topicId && !showCandidates && <QuickStart />}
          <WeeklyBudgetCard budget={wb.state === "ok" ? wb.data : null} error={wb.state === "error" ? wb.message : undefined} />
          {!topicId && <p className="muted" style={{ fontSize: 13 }}>{showCandidates
            ? <><b>수집 후보(참고)</b> — 매일 모은 질문입니다. <a href="/drinks/studio">← 만들기로</a></>
            : <>{"진행 중인 내 작업만 보여요. "}<a href="/drinks/studio?show=candidates">수집 후보 {candidateCount}개 보기 ▸</a></>}</p>}</>}
        footer={<ManualEntry />} />
    </main>
  );
}

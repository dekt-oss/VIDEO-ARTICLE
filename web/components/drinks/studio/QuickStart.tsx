"use client";
// 술 스튜디오 첫 화면 맨 위 — "오늘 뭐 만들까요?"(2026-12-03 운영자: "내가 주제를 제시하는 게 메인, 수집은 서브").
// 한 줄 주제 + 분류(①~④) + 형태(설명형·대화형) + 주종 → 소재 등록(0097 series·presentation) → 근거 자동 수집·초안까지 한 번에(studio_prepare).
// 참고 링크는 근거 출처로 함께 붙는다. 메모(가격·판매처·조회일 등)는 소재의 '각도' 칸에 남아 초안 작성에 쓰인다.
import { useState } from "react";
import { useRouter } from "next/navigation";

import { CATEGORY_LABEL, type Category } from "@/lib/drinks/model";
import { STUDIO_START_MAX_LINKS, STUDIO_START_READ_LINKS } from "@/lib/drinks/actions";
import { EMPTY_SOURCE, sourcePayload } from "@/components/drinks/SourceFields";
import { useDrinksAction } from "@/components/drinks/useDrinksAction";
import WakeDevelop, { WAKE_FAILED_TEXT } from "@/components/drinks/studio/WakeDevelop";

import { SERIES_LABEL, SERIES_HINT, PRESENTATION_LABEL, guessCategories, type Series, type Presentation } from "@/lib/drinks/quickStart";

export default function QuickStart() {
  const [line, setLine] = useState("");
  const [series, setSeries] = useState<Series>("story");
  const [presentation, setPresentation] = useState<Presentation>("explain");
  const [cats, setCats] = useState<Category[] | null>(null);   // null = 자동 추정을 따른다
  const [links, setLinks] = useState("");
  const [memo, setMemo] = useState("");
  const [dup, setDup] = useState(false);
  const [stuck, setStuck] = useState<string | null>(null);   // 큐에 넣었지만 워커를 못 깨운 소재
  const { run, busy } = useDrinksAction();
  const router = useRouter();
  const chosen = cats ?? guessCategories(line);
  const urls = links.split(/\s+/).map((u) => u.trim()).filter(Boolean);
  const badLink = urls.find((u) => !/^https:\/\//i.test(u));
  const canSubmit = line.trim().length > 1 && chosen.length > 0 && !busy && !badLink && urls.length <= STUDIO_START_MAX_LINKS;

  async function start() {
    if (!canSubmit) return;
    const title = line.trim();
    const link = (url: string) => sourcePayload({ ...EMPTY_SOURCE, url, source_kind: "other" });
    // 등록·분류·링크·근거 수집·초안까지 DB 한 트랜잭션(0097 drinks_studio_start) — 중간에 끊겨 반쯤 만든 소재가 남지 않는다.
    const r = await run("studio_start", {
      title, question: title, categories: chosen, lane: "evergreen", question_kind: "general",
      series, presentation, ...(memo.trim() ? { angle: memo.trim().slice(0, 500) } : {}),
      ...(dup ? { confirm_not_duplicate: true } : {}),
      source: urls[0] ? link(urls[0]) : null, sources: urls.slice(1).map(link),
    }, "주제를 넣고 근거 모으기·초안을 시작했습니다", "대본 만들기");
    if (!r.ok) {
      if (r.code === "duplicate_suggested") setDup(true);
      return;
    }
    const topicId = r.result?.topic_id as string | undefined;
    if (!topicId) return;
    // 깨우기 실패를 숨기고 넘어가면 준비 화면에서 끝없이 기다린다 — 여기 머물러 알리고 다시 깨우게 한다.
    if (r.dispatch && !r.dispatch.triggered) { setStuck(topicId); return; }
    router.push(`/drinks/studio?topic=${topicId}&lane=explainer`);
  }

  return (
    <section className="sj-quick" aria-labelledby="quick-heading">
      <h2 id="quick-heading">오늘 뭐 만들까요?</h2>
      <textarea rows={2} value={line} maxLength={200} placeholder="예: 시바스 18 미즈나라는 왜 일본이 훨씬 쌀까"
        onChange={(e) => { setLine(e.target.value); setDup(false); }} aria-label="주제" />
      <div className="sj-chips" role="radiogroup" aria-label="분류">
        {(Object.keys(SERIES_LABEL) as Series[]).map((k) => (
          <button key={k} type="button" className="sj-chip" role="radio" aria-checked={series === k} data-on={series === k}
            onClick={() => setSeries(k)}>{SERIES_LABEL[k]}</button>
        ))}
      </div>
      <p className="sj-muted" style={{ fontSize: 13, margin: "4px 0" }}>{SERIES_HINT[series]}</p>
      <div className="sj-chips" role="radiogroup" aria-label="형태">
        {(Object.keys(PRESENTATION_LABEL) as Presentation[]).map((k) => (
          <button key={k} type="button" className="sj-chip" role="radio" aria-checked={presentation === k} data-on={presentation === k}
            onClick={() => setPresentation(k)}>{PRESENTATION_LABEL[k]}</button>
        ))}
      </div>
      {presentation === "dialogue" && <p className="sj-muted" style={{ fontSize: 13 }}>대화형은 째리 상대역(캐릭터·목소리)을 정하는 중이라 지금은 저장만 돼요 — 정해지면 이 표시대로 만들어요.</p>}
      <div className="sj-chips" role="group" aria-label="주종">
        <span className="sj-muted">주종</span>
        {(Object.keys(CATEGORY_LABEL) as Category[]).map((c) => (
          <button key={c} type="button" className="sj-chip" aria-pressed={chosen.includes(c)} data-on={chosen.includes(c)}
            onClick={() => setCats(chosen.includes(c) ? chosen.filter((x) => x !== c) : [...chosen, c])}>{CATEGORY_LABEL[c]}</button>
        ))}
      </div>
      <details>
        <summary className="sj-muted">참고 링크·가격·메모 (선택)</summary>
        <label className="sj-field">참고 링크(줄마다 하나, https) — 앞의 {STUDIO_START_READ_LINKS}개를 내려받아 근거로 읽고, 나머지는 기록만 해요(최대 {STUDIO_START_MAX_LINKS}개)
          <textarea rows={2} value={links} onChange={(e) => setLinks(e.target.value)} placeholder="https://…" /></label>
        <label className="sj-field">메모 — 가격·판매처·조회일, 꼭 넣을 이야기 등
          <textarea rows={2} value={memo} maxLength={500} onChange={(e) => setMemo(e.target.value)} /></label>
      </details>
      {dup && <p className="sj-warnline">비슷한 소재가 이미 있습니다. 그래도 새로 만들려면 한 번 더 누르세요.</p>}
      {chosen.length === 0 && line.trim() && <p className="sj-muted">주종을 하나 이상 골라 주세요.</p>}
      {badLink && <p className="sj-warnline">https:// 로 시작하는 링크만 근거로 읽을 수 있어요: {badLink.slice(0, 60)}</p>}
      {urls.length > STUDIO_START_MAX_LINKS && <p className="sj-warnline">참고 링크는 {STUDIO_START_MAX_LINKS}개까지예요.</p>}
      {stuck && <p className="sj-warnline" role="alert">{WAKE_FAILED_TEXT} <WakeDevelop />{" "}
        <a href={`/drinks/studio?topic=${stuck}&lane=explainer`}>소재 화면 열기 →</a></p>}
      <button type="button" className="sj-btn sj-main" disabled={!canSubmit} onClick={start}>
        {busy ? "시작하는 중…" : "대본 만들기 →"}
      </button>
      <p className="sj-muted" style={{ fontSize: 12 }}>근거는 엔진이 공식 출처·기사에서 찾아 원문과 대조합니다. 대본은 다음 화면에서 먼저 보고 고칩니다(이번 주 AI 초안 한도 안).</p>
    </section>
  );
}

"use client";

import { useState } from "react";
import { RenderRequest } from "./ProductionControls";

import { JJERI_AVAILABILITY_WARNING, type JjeriAvailability } from "@/lib/drinks/jjeri";

export function JjeriRenderOptions({ planId, availability, jjeriRetry, localRetry, allowLocal, blocked, hasOutput }: {
  planId: string;
  availability: JjeriAvailability;
  jjeriRetry?: string;
  localRetry?: string;
  allowLocal: boolean;
  blocked: boolean;
  hasOutput: boolean;
}) {
  const [choice, setChoice] = useState<"local" | "jjeri_class">("local");
  if (availability.state !== "ready") {
    return <>
      {availability.state !== "hidden" && <p className="banner-warn">{JJERI_AVAILABILITY_WARNING[availability.state]}</p>}
      {allowLocal && !blocked && <div className="actions">
        <RenderRequest planId={planId} label={hasOutput ? "다시 렌더" : "렌더 요청"} />
        {localRetry && <RenderRequest planId={planId} retryOf={localRetry} label="실패한 작업 재시도" />}
      </div>}
    </>;
  }
  const { episode } = availability;
  const jjeri = choice === "jjeri_class";
  const retryOf = jjeri ? jjeriRetry : localRetry;
  return (
    <div className="dk-sub">
      <label className="dk-row">
        렌더 형식
        <select value={choice} onChange={(event) => setChoice(event.target.value === "jjeri_class" ? "jjeri_class" : "local")}>
          <option value="local">{allowLocal ? "기존 영상" : "현재 제작 흐름"}</option>
          <option value="jjeri_class">째리의 술 수업</option>
        </select>
      </label>
      {jjeri && (
        <>
          <p>세로 모션그래픽 · 무료 Edge 음성 · 화면 가격 표시 없음</p>
          <details>
            <summary>{episode.topic} · 장면 {episode.scenes.length}개 · 지시서 미리보기</summary>
            <ol>
              {episode.scenes.map((scene) => (
                <li key={scene.id}>
                  <b>{episode.chapters.find((chapter) => chapter.from_scene === scene.id)?.title ?? scene.template}</b>
                  {scene.beats.map((beat, i) => <div key={i} style={{ whiteSpace: "pre-line" }}>{beat.text}</div>)}
                </li>
              ))}
            </ol>
          </details>
          <p className="muted">렌더 뒤 파일과 출처를 검수합니다. 게시에는 소유자 최종 판정이 필요합니다.</p>
        </>
      )}
      {!blocked && (jjeri || allowLocal) && (
        <div className="actions">
          <RenderRequest key={choice} planId={planId} renderer={jjeri ? "jjeri_class" : undefined}
            label={jjeri ? "째리의 술 수업 렌더 (0원)" : hasOutput ? "다시 렌더" : "렌더 요청"} />
          {retryOf && <RenderRequest key={choice + "-retry"} planId={planId}
            renderer={jjeri ? "jjeri_class" : undefined} retryOf={retryOf} label="실패한 작업 재시도" />}
        </div>
      )}
    </div>
  );
}


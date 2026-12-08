"use client";
// 소재 개발 워커(drinks-develop.yml)는 예약 실행이 없다 — 깨우기가 실패하면 요청이 큐에 남아 기다리기만 한다(코덱스 ❌ 2026-12-04).
// 그 사실을 말하고, 같은 큐를 다시 깨우는 버튼을 준다. 새 요청을 만들지 않으므로 돈은 들지 않는다.
import { useState } from "react";

export const WAKE_FAILED_TEXT = "작업 순서에는 넣었지만 작업기를 깨우지 못했어요. 아래 [작업기 다시 깨우기]를 눌러 주세요.";

export default function WakeDevelop() {
  const [state, setState] = useState<"idle" | "busy" | "ok" | "bad">("idle");
  const [why, setWhy] = useState("");
  async function wake() {
    setState("busy");
    const res = await fetch("/api/drinks", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ action: "wake_develop" }) })
      .then((r) => r.json()).catch(() => null) as { dispatch?: { triggered?: boolean; reason?: string } } | null;
    if (res?.dispatch?.triggered) setState("ok");
    else { setState("bad"); setWhy(res?.dispatch?.reason ?? "응답이 없어요"); }
  }
  return (
    <span>
      <button type="button" className="sj-btn" disabled={state === "busy" || state === "ok"} onClick={wake}>
        {state === "busy" ? "깨우는 중…" : state === "ok" ? "깨웠어요 — 몇 분 뒤 새로고침" : "작업기 다시 깨우기"}</button>
      {state === "bad" && <span className="sj-warnline"> 이번에도 못 깨웠어요({why}). Claude 에게 &ldquo;개발 작업 돌려 줘&rdquo;라고 말해 주세요.</span>}
    </span>
  );
}

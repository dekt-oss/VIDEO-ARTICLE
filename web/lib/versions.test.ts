// 순수 로직 테스트. 실행: `node --test web/lib/versions.test.ts` (Node 22 타입 스트리핑).
// 기존 web/lib/orderCost.test.ts 와 같은 방식(이 저장소는 vitest 를 쓰지 않는다).
//
// 검사 대상은 "발주 가능한 버전 목록". 2026-08-28 운영자 결정으로 웹툰·설명판형을 뺐다
// (docs/deviation-drop-explainer-webtoon.md) — 두 공장 모두 만화식·3D 그래픽만 만든다.
// 저장된 옛 행은 계속 열려야 하므로 라벨·타입은 남는다.
import test from "node:test";
import assert from "node:assert/strict";
import {
  VERSION_KEYS,
  REPORT_VERSION_KEYS,
  REPORT_DEFAULT_VERSION_KEY,
  isOfferedVersion,
  isOfferedReportVersion,
  reportVersionLabel,
  VERSION_META,
  REPORT_VERSION_META,
  DEFAULT_VERSION_KEY,
  PAUSED_VERSIONS,
  versionLabel,
  REPORT_REQUESTABLE_VERSIONS,
  KOREAN_ONLY_VERSIONS,
} from "./versions.ts";

// ★ 2026-09-30 운영자: "만화식으로 만드는 건 안 보이게. 엔진은 삭제하는 게 아닌데 당분간 렌더할 일은 없어."
//   화면(발주·탭·기본값)에서만 뺀다. 이름표는 남아 옛 기록이 "만화식"으로 보인다.
test("논문은 3D 그래픽, 리포트는 대화형(기본)·일반 설명형을 발주한다(2026-12-05)", () => {
  assert.deepEqual(PAUSED_VERSIONS, ["comic"]);
  // 2026-11-24 모션그래픽(리포트 전용) 추가. 기본값 전환은 운영 렌더 확인 뒤 별도 커밋.
  // 2026-12-03 운영자: 리포트는 모션그래픽이 메인, 3D 는 화면에서 숨김(논문은 하루 엔진이 설 때까지 3D 유지).
  assert.deepEqual(REPORT_VERSION_KEYS, ["haru", "motion"]);
  assert.deepEqual(VERSION_KEYS, ["photo"]);
  assert.equal(REPORT_DEFAULT_VERSION_KEY, "haru");
  assert.equal(DEFAULT_VERSION_KEY, "photo");
});

test("쉬는 버전도 이름표는 남는다 — 옛 지시서·렌더가 키로 보이지 않게", () => {
  assert.equal(versionLabel("comic"), "만화식");
  assert.equal(reportVersionLabel("comic"), "만화식");
});

test("폐기된 버전은 어느 화면에서도 발주할 수 없다", () => {
  for (const dead of ["webtoon", "explainer", "editorial"]) {
    assert.equal(VERSION_KEYS.includes(dead as never), false, `논문 화면에 남았다: ${dead}`);
    assert.equal(REPORT_VERSION_KEYS.includes(dead as never), false, `리포트 화면에 남았다: ${dead}`);
  }
});

test("?v= 검증은 발주 가능한 버전만 통과시킨다", () => {
  assert.equal(isOfferedReportVersion("comic"), false, "쉬는 버전은 ?v= 로도 열지 않는다");
  assert.equal(isOfferedReportVersion("photo"), false, "리포트 3D 는 쉬는 중");
  assert.equal(isOfferedReportVersion("motion"), true);
  assert.equal(isOfferedReportVersion("haru"), true);
  // 폐기된 버전을 ?v= 로 요청해도 통과시키지 않는다(기본값으로 떨어진다).
  assert.equal(isOfferedReportVersion("webtoon"), false);
  assert.equal(isOfferedReportVersion("explainer"), false);
  assert.equal(isOfferedReportVersion("editorial"), false);
  assert.equal(isOfferedReportVersion(undefined), false);
  assert.equal(isOfferedReportVersion(""), false);
  // 논문 쪽 검증도 대칭으로 동작한다.
  assert.equal(isOfferedVersion("comic"), false);
  assert.equal(isOfferedVersion("photo"), true);
  assert.equal(isOfferedVersion("webtoon"), false);
  assert.equal(isOfferedVersion("explainer"), false);
});

test("라벨은 저장된 옛 버전에도 무언가를 돌려준다", () => {
  assert.equal(reportVersionLabel("comic"), "만화식");
  // 폐기 버전은 목록에서 빠져 라벨이 없다 — 빈 문자열 대신 원래 키를 보여준다(⑥ 화면의
  // 옛 렌더 뱃지가 비어 보이지 않게).
  assert.equal(reportVersionLabel("explainer"), "explainer");
  assert.equal(reportVersionLabel("editorial"), "editorial");
});

test("표시 이름은 3D 그래픽이고 저장 키는 photo 그대로다", () => {
  // ★ 2026-09-08 운영자 지시로 이름만 바꿨다("실사형" → "3D 그래픽"). 화풍을 무광 CG 로
  //   확정하면서 REALITY 컷도 더는 사진이 아니라, 이름이 화면과 어긋나 있었다.
  //   ★★ **키는 절대 바꾸지 않는다** — 저장된 지시서·렌더 잡·업로드가 전부 `photo` 를 쓴다.
  //   이 테스트는 다음 사람이 "이름 바꾼 김에 키도" 하는 것을 막는다.
  assert.equal(reportVersionLabel("photo"), "3D 그래픽");
  assert.equal(VERSION_META.find((v) => v.key === "photo")?.label, "3D 그래픽");
  assert.equal(VERSION_KEYS.includes("photo"), true);
  for (const meta of [VERSION_META, REPORT_VERSION_META]) {
    assert.equal(meta.some((v) => v.label.includes("실사")), false, "옛 이름이 남았다");
  }
});

test("발주 API 허용 목록·한국어 전용 목록에 대화형이 있다", () => {
  assert.deepEqual([...REPORT_REQUESTABLE_VERSIONS].sort(), ["comic", "explainer", "haru", "motion", "photo"]);
  assert.deepEqual([...KOREAN_ONLY_VERSIONS].sort(), ["haru", "motion"]);
  assert.equal(reportVersionLabel("haru"), "하나 박사 대화형");
  assert.equal(reportVersionLabel("motion"), "일반 설명형");
});

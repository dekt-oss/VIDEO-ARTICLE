-- 0095 주류 글쓰기 모델을 Claude Haiku 5.5 로(2026-12-03 제작 개편 P1a). 예상 비용 가정값·단가표를 엔진 config 와 맞춘다.
-- 계기: 주류 엔진의 글쓰기 모델이 DeepSeek(키 없음)·Gemini 2.5 Flash(11-23 부터 텍스트 402)라 11-18 이후 엔진이 돌지 않았다.
--   텍스트 LLM 기본은 이미 Haiku 5.5(2026-11-26 운영자 결정, config.MODEL_TEXT_DEFAULT) — 주류만 남아 있었다.
-- 바뀌는 것: drinks_develop_price 에 claude-haiku-5-5(입력 $0.10·출력 $0.50 /M, config.TEXT_PRICING) 추가,
--   drinks_develop_estimate_params 의 extract/plan/fallback 모델을 haiku 로(엔진 estimate_usd 와 같은 금액).
-- 되돌리기: 0083 의 drinks_develop_estimate_params 와 0075 의 drinks_develop_price 를 다시 실행한다.

create or replace function drinks_develop_price(p_model text) returns jsonb language sql immutable set search_path = public, pg_temp as $$
  select case p_model
    when 'claude-haiku-5-5' then jsonb_build_object('in', 0.10 / 1e6, 'out', 0.50 / 1e6)
    when 'gemini-2.5-flash' then jsonb_build_object('in', 0.30 / 1e6, 'out', 2.50 / 1e6)
    when 'gemini-2.5-pro'   then jsonb_build_object('in', 1.25 / 1e6, 'out', 10.00 / 1e6)
    when 'deepseek-v4-pro'  then jsonb_build_object('in', 1.32 / 1e6, 'out', 3.96 / 1e6)
    when 'deepseek-flash'   then jsonb_build_object('in', 0.30 / 1e6, 'out', 1.20 / 1e6)
    else null end
$$;

create or replace function drinks_develop_estimate_params() returns jsonb language sql immutable set search_path = public, pg_temp as $$
  select jsonb_build_object(
    'extract_model', 'claude-haiku-5-5',       -- DRINKS_DEVELOP_EXTRACT_MODEL 기본값(= MODEL_TEXT_DEFAULT)
    'plan_model', 'claude-haiku-5-5',          -- DRINKS_DEVELOP_PLAN_MODEL 기본값(카드뉴스 DRINKS_CARD_PLAN_MODEL 도 같다)
    'fallback_model', 'claude-haiku-5-5',      -- Claude 경로엔 결제 대체가 없다(engine estimate_usd 는 gemini·deepseek 에만 대체 단가) — 같은 돈을 말하게
    'max_sources', 4,                          -- DRINKS_DEVELOP_MAX_SOURCES (근거 = 출처당 호출 1회)
    'source_max_chars', 40000,                 -- DRINKS_DEVELOP_SOURCE_MAX_CHARS
    'extract_max_tokens', 6000,                -- DRINKS_DEVELOP_EXTRACT_MAX_TOKENS
    'plan_max_tokens', 16000,                  -- DRINKS_DEVELOP_PLAN_MAX_TOKENS
    'chars_per_token', 2.0,                    -- DRINKS_DEVELOP_CHARS_PER_TOKEN
    'plan_prompt_chars', 12000,                -- 대본 프롬프트 뼈대 글자(근거 묶음은 따로 더한다) — 예상 상한용 가정값
    'factcheck_max_tokens', 4000,              -- DRINKS_DEVELOP_FACTCHECK_MAX_TOKENS (0075 AI 사실 확인, 추출과 같은 모델)
    'factcheck_prompt_chars', 15500)           -- 사실 확인 입력 글자(주장 16개 × 인용 + 지시문, 0081 질문 판정 포함) — 예상 상한용 가정값
$$;

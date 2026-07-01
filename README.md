# 마케팅 성과 인사이트 리포트 자동화 파이프라인

DA(데이터 분석가) 공통 과제 — **Problem 09** · 목표 레벨 **Challenge(160점 만점)** 완료

마케팅팀·경영진이 매주 받아보는 채널 성과 리포트를, raw CSV에서 직접 계산하고 해석해 만드는 파이프라인입니다.
**계산은 Python, 해석은 Claude**로 역할을 나눠 계산 오류를 없애고, "수치 나열"이 아닌 "그래서 무엇을 해야 하는가"까지 담았습니다.

## 무엇을 하는가

1. **정제**: 완전 중복 행 제거, 결측치는 채우지 않고 집계에서 제외, 채널 평균 대비 5배 넘는 매출 이상치 제외, 광고비 0원 채널의 ROI 0-나누기 방지
2. **계산 (Python)**: 채널별 합계·ROI·ROAS·CTR·CVR, 전주 대비(WoW) 변화율, 업계 벤치마크 대비 갭, 예산 배분 갭, Challenge 우선순위 점수까지 전부 `generate_report.py` 한 스크립트로 재현
3. **해석 (Claude)**: Python이 계산한 수치를 바탕으로 이슈 3가지 선정, 근거·비즈니스 영향·권장 조치 서술, 예산 재배분 기획안 작성

## 폴더 구조

```
.
├── README.md
├── CLAUDE.md                      # 참여자용 가이드 (레벨 구조·채점 기준·제약 조건)
├── problem.md                     # 문제 명세
├── decisions.md                   # 의사결정 로그 (정제 기준·이슈 선정 근거·산식 변경 이력)
├── design-conversation.md         # 과제 설계 과정 기록
├── generate_report.py             # 정제 + 계산 재현 파이프라인 (핵심 스크립트)
├── watch_pipeline.py              # CSV 변경 감지 자동 재실행
├── dashboard.py                   # 내부 QA/프리뷰용 Streamlit 대시보드 (참여자 제출 범위 아님)
├── dashboard.bat / watch.bat / requirements-dashboard.txt
├── .claude/skills/                # /plan → /analyze → /insight → /generate → /review
│   ├── plan.md
│   ├── analyze.md
│   ├── insight.md
│   ├── generate.md
│   └── review.md
├── context/
│   ├── company-info.md            # 지표 정의(CTR·CVR·ROI·ROAS)·채널 특성
│   └── industry-news.md           # 2026 채널별 업계 벤치마크·트렌드
├── data/
│   ├── marketing_performance.csv       # 분석 대상 (280행, 8주 × 5채널 × 7일)
│   └── marketing_performance_test.csv  # 재현성 검증용 대체 CSV
├── output/
│   ├── insight_report.md          # 최종 리포트 (Basic+Standard+Challenge)
│   ├── insight_report2.md         # 대체 CSV 기준 리포트 (재현성 검증 결과물)
│   ├── template.md                # 빈칸 양식
│   └── sample-basic.html / sample-standard.html / sample-challenge.html  # 레벨별 완성 예시
└── 발표자료/
    ├── 해커톤 결과물 포트폴리오 템플릿 ....md
    └── [수료생용] 해커톤 결과물 발표자료 셀프제작 가이드.md
```

## 실행 방법

```bash
py -X utf8 generate_report.py [csv_path]
```

- `csv_path` 생략 시 `data/marketing_performance.csv` 사용
- 새 CSV를 넣어도 정제 → 집계 → WoW → 이슈 후보 → 우선순위 점수까지 동일 기준으로 재현됩니다 (`marketing_performance_test.csv`로 검증 완료)

내부 QA/프리뷰 대시보드 (참여자 제출물이 아닌 기획자용 도구):

```bash
py -m streamlit run dashboard.py
```

## 핵심 결과 (`data/marketing_performance.csv` 기준)

| 지표 | 값 |
|---|---|
| 총 광고비 | 50,683,819원 |
| 총 매출 | 439,553,059원 |
| 전체 ROI | 767.2% |
| 총 전환수 | 22,694건 |

**채널별 ROI 순위**: 이메일(1042.2%) > 네이버광고(658.6%) > 카카오광고(343.3%) > 메타광고(258.7%) > 오가닉(광고비 0원으로 측정 불가, 매출 기여는 2위)

**이슈 3가지**: 메타광고 W5 광고비 급등(3.5배) → ROI 급락 / 카카오광고 W4 광고비 급락(-40%) / 오가닉 고전환·비용 불투명

**Challenge 예산 재배분 우선순위**: 메타→오가닉 재배분(score 0.631, P0) / 카카오 원인 확인 후 이메일 소폭 배정(score 0.531, P1)

전체 리포트는 [output/insight_report.md](output/insight_report.md)에서 확인할 수 있습니다.

## 레벨 구성

| 레벨 | 항목 | 배점 |
|---|---|---|
| 🟢 Basic | 핵심 수치 요약 · 채널별 ROI 비교 · 이슈 3가지 · 제출 형식 | 100점 |
| 🟡 Standard | 파이프라인 재현성 · 주간 리포트 설계 | +30점 |
| 🔴 Challenge | 예산 재배분 기획안 실효성 · 양식·우선순위 설계 | +30점 |

## 의사결정 기록

정제 기준, 이슈 3가지 선정 근거, 우선순위 산식 변경 이력(신뢰도 축 추가 등), 리뷰 중 발견한 계산 오류 수정 내역까지 모두 [decisions.md](decisions.md)에 시간순으로 기록되어 있습니다.

## 작성자

배진욱

# Skill: /generate — 리포트 생성

/insight 완료 후 실행. **Python으로 수치를 계산**하고 `output/insight_report.md`를 생성합니다.

---

## Step 1: Python 계산 코드 실행 (필수)

⚠️ 아래 코드를 직접 실행하세요. 수치를 손/머리로 계산하거나 Claude에게 계산을 위임하지 마세요.
Claude는 이 코드의 **출력 수치를 받아 해석·서술**만 합니다.

```python
import pandas as pd
import numpy as np

# 1) 로드 + 정제
df = pd.read_csv('data/marketing_performance.csv')
df = df.drop_duplicates()                                  # 완전 중복 1행 제거
for c in ['impressions','clicks','spend','conversions','revenue']:
    df[c] = pd.to_numeric(df[c], errors='coerce')

# 2) 이상치 플래그 (이메일 매출 입력 오류 의심) → 제외
outlier = (df['channel']=='이메일') & (df['date']=='2026-04-26')
print("=== 제외 이상치 ===")
print(df[outlier][['date','channel','conversions','revenue']].to_string(index=False))
df = df[~outlier].copy()

# 3) 채널별 합계 + 파생지표 (오가닉 spend=0 → ROI/ROAS 측정 불가)
g = df.groupby('channel').agg(
    총광고비=('spend','sum'), 총매출=('revenue','sum'),
    총전환수=('conversions','sum'),
    노출=('impressions','sum'), 클릭=('clicks','sum')
)
g['ROI(%)']  = (g['총매출']/g['총광고비']*100).where(g['총광고비']>0).round(1)
g['ROAS']    = (g['총매출']/g['총광고비']).where(g['총광고비']>0).round(2)
g['CTR(%)']  = (g['클릭']/g['노출']*100).round(2)
g['CVR(%)']  = (g['총전환수']/g['클릭']*100).round(2)
g = g.sort_values('ROI(%)', ascending=False)

# 4) 핵심 수치 요약 (전체)
총광고비 = g['총광고비'].sum()
총매출   = g['총매출'].sum()
전체ROI  = (총매출-총광고비)/총광고비*100
총전환   = g['총전환수'].sum()

# 5) 전주 대비 변화율 (W7 → W8)
def wsum(w,c): return df[df['week']==w][c].sum()
def ctr(w):
    s = df[df['week']==w]
    return s['clicks'].sum()/s['impressions'].sum()*100
def chg(a,b): return (b-a)/a*100 if a else np.nan

print("\n=== 핵심 수치 ===")
print(f"총지출 {총광고비:,.0f}원 | 총매출 {총매출:,.0f}원 | 전체ROI {전체ROI:.1f}% | 총전환 {총전환:,.0f}건")
print("\n=== 채널별 ROI 순위 ===")
print(g.round(2).to_string())
print("\n=== 전주 대비 (W7 → W8) ===")
for c,l in [('spend','지출'),('revenue','매출'),('conversions','전환수')]:
    a,b=wsum('W7',c),wsum('W8',c); print(f"{l}: {a:,.0f} → {b:,.0f} ({chg(a,b):+.1f}%)")
print(f"CTR: {ctr('W7'):.2f}% → {ctr('W8'):.2f}% ({chg(ctr('W7'),ctr('W8')):+.1f}%)")
```

---

## Step 2: output/insight_report.md 작성

Python 실행 결과를 `output/template.md` 형식에 삽입하여 `output/insight_report.md`로 저장합니다.

작성 규칙:
- 모든 수치는 Python 실행 결과에서 복사·붙여넣기
- "약 XXX", "대략 YYY" 같은 추정 표현 금지
- 중복·이상치·결측·오가닉ROI 처리 방법을 수치 옆에 명시
- 이슈 3가지는 각각 근거 수치 + 비즈니스 영향 + 권장 조치 포함
- **시각화 차트(이미지)는 만들지 않음** — 텍스트 리포트만

---

## Step 3: decisions.md 업데이트

아래 항목 기록:
- 완전 중복 1행 제거 / 결측 3건 처리 방법
- 이메일 매출 이상치 제외 기준
- 오가닉 ROI "측정 불가" 처리 방침
- 이슈 3가지 선정 근거
- ROI·변화율 계산 공식 + Python 사용 사실

---

## 완료 기준
- [ ] Python 코드 실행 완료 (오류 없음)
- [ ] output/insight_report.md 파일 존재
- [ ] 핵심 수치(총지출·총매출·전체ROI·총전환) 포함
- [ ] 채널별 ROI 순위표 포함 (오가닉 측정 불가 표기)
- [ ] 이슈 3가지 (근거 수치 포함)
- [ ] 전주 대비 변화율 표 포함 (W7→W8)
- [ ] decisions.md 업데이트 완료

→ 완료 후 /review 실행

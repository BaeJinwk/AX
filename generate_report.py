"""
마케팅 성과 데이터 정제 + 계산 파이프라인 (재현 가능)
사용법: py -X utf8 generate_report.py [csv_path]

정제 원칙(고정, decisions.md 근거):
- 완전 중복 행 제거
- 결측치는 채우지 않고 집계에서 자동 제외
- 매출 이상치: 채널 평균 AOV(전환당 매출)의 5배를 넘는 행은 집계에서 제외
- spend=0 채널은 ROI/ROAS "측정 불가" 처리

계산만 담당한다 (해석은 Claude가 작성). 새 CSV를 넣어도 동일 기준으로 재실행 가능.
"""
import sys
import pandas as pd

AOV_OUTLIER_MULTIPLIER = 5
WOW_THRESHOLD = 50  # ±50% 이상 변화 = 이슈 후보

# context/industry-news.md §1 그대로 하드코딩 (하위25%, 평균, 상위25%). 오가닉 ROAS는 광고비 0이라 측정불가.
INDUSTRY_BENCHMARKS = {
    '네이버광고': {'CTR(%)': (2.1, 4.5, 8.2), 'CVR(%)': (1.2, 3.1, 6.8), 'ROAS': (1.8, 3.2, 6.5)},
    '메타광고': {'CTR(%)': (0.3, 1.1, 2.4), 'CVR(%)': (0.8, 2.3, 5.0), 'ROAS': (1.2, 2.4, 4.8)},
    '카카오광고': {'CTR(%)': (0.8, 1.9, 3.5), 'CVR(%)': (0.5, 1.8, 4.2), 'ROAS': (1.5, 2.8, 5.1)},
    '오가닉': {'CTR(%)': (3.0, 6.5, 11.0), 'CVR(%)': (1.5, 3.2, 6.5), 'ROAS': None},
    '이메일': {'CTR(%)': (1.5, 3.2, 7.8), 'CVR(%)': (2.1, 5.4, 11.2), 'ROAS': (8.0, 18.5, 42.0)},
}

# context/industry-news.md §3 "예산 배분 권장 비율" 그대로 하드코딩 (인지/전환/리텐션 목표별).
RECOMMENDED_ALLOCATION = {
    '네이버광고': {'인지': 0.15, '전환': 0.35, '리텐션': 0.10},
    '카카오광고': {'인지': 0.20, '전환': 0.20, '리텐션': 0.05},
    '메타광고': {'인지': 0.30, '전환': 0.15, '리텐션': 0.10},
    '이메일': {'인지': 0.05, '전환': 0.15, '리텐션': 0.65},
    '오가닉': {'인지': 0.30, '전환': 0.15, '리텐션': 0.10},
}


def load_and_clean(path):
    df = pd.read_csv(path)
    n_raw = len(df)
    n_dup = int(df.duplicated().sum())
    df = df.drop_duplicates()
    for c in ['impressions', 'clicks', 'spend', 'conversions', 'revenue']:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    missing_rows = df[df.isna().any(axis=1)][['date', 'channel']].to_dict('records')
    return df, n_raw, n_dup, missing_rows


def flag_outliers(df):
    df = df.copy()
    df['aov'] = df['revenue'] / df['conversions'].replace(0, pd.NA)
    ch_avg_aov = df.groupby('channel')['aov'].transform('mean')
    df['is_outlier'] = df['aov'] > ch_avg_aov * AOV_OUTLIER_MULTIPLIER
    return df


def channel_table(df):
    g = df.groupby('channel').agg(
        spend=('spend', 'sum'), revenue=('revenue', 'sum'),
        conversions=('conversions', 'sum'),
        impressions=('impressions', 'sum'), clicks=('clicks', 'sum'),
    ).reset_index()
    g['ROI(%)'] = (g['revenue'] / g['spend'] * 100).where(g['spend'] > 0).round(1)
    g['ROAS'] = (g['revenue'] / g['spend']).where(g['spend'] > 0).round(2)
    g['CTR(%)'] = (g['clicks'] / g['impressions'] * 100).round(2)
    g['CVR(%)'] = (g['conversions'] / g['clicks'] * 100).round(2)
    return g.sort_values('revenue', ascending=False)


def weekly_wow(df):
    w = df.groupby('week').agg(
        spend=('spend', 'sum'), revenue=('revenue', 'sum'),
        conversions=('conversions', 'sum'),
        impressions=('impressions', 'sum'), clicks=('clicks', 'sum'),
    ).reset_index()
    w['CTR(%)'] = w['clicks'] / w['impressions'] * 100
    weeks = sorted(w['week'].unique(), key=lambda x: int(x[1:]))
    last2 = weeks[-2:]
    prev, cur = w[w['week'] == last2[0]].iloc[0], w[w['week'] == last2[1]].iloc[0]
    change = {}
    for col in ['spend', 'revenue', 'conversions', 'CTR(%)']:
        change[col] = round((cur[col] - prev[col]) / prev[col] * 100, 1)
    return w, last2, change


def find_issue_candidates(df):
    """채널×주차 단위로 spend/revenue가 '나머지 주 평균' 대비 ±WOW_THRESHOLD% 넘게 벗어나면 후보로 등록."""
    cw = df.groupby(['channel', 'week']).agg(spend=('spend', 'sum'), revenue=('revenue', 'sum')).reset_index()
    candidates = []
    for ch, sub in cw.groupby('channel'):
        sub = sub.sort_values('week')
        for col in ['spend', 'revenue']:
            for _, row in sub.iterrows():
                others_avg = sub[sub['week'] != row['week']][col].mean()
                if not others_avg:
                    continue
                pct = (row[col] - others_avg) / others_avg * 100
                if abs(pct) >= WOW_THRESHOLD:
                    candidates.append({
                        'channel': ch, 'week': row['week'], 'metric': col,
                        'value': round(row[col], 1), 'others_avg': round(others_avg, 1),
                        'pct_vs_others': round(pct, 1),
                    })
    return candidates


def channel_roi_confidence(df, channel):
    """주간 ROI(매출/광고비)의 변동성(CV=표준편차/평균)이 낮을수록 신뢰도를 높게 부여.
    특정 1주 이상치만으로 발생한 이슈는 CV가 커져 신뢰도가 낮아지고,
    여러 주에 걸쳐 꾸준한 패턴(구조적 문제)은 CV가 작아 신뢰도가 높아진다."""
    cw = df[df['channel'] == channel].groupby('week').agg(spend=('spend', 'sum'), revenue=('revenue', 'sum'))
    roi = (cw['revenue'] / cw['spend']).replace([float('inf'), -float('inf')], pd.NA).dropna()
    if len(roi) < 2 or roi.mean() == 0:
        return 0.5  # 주차 데이터가 부족하면 중립값
    cv = roi.std() / roi.mean()
    return round(max(0.0, 1 - min(cv, 1)), 3)


def benchmark_gap(g):
    """channel_table() 결과의 CTR/CVR/ROAS를 INDUSTRY_BENCHMARKS와 비교.
    CTR·CVR은 업계 평균과의 %p차, ROAS는 업계 평균 대비 배수로 gap을 표현하고 tier로 위치를 분류한다."""
    rows = []
    for _, r in g.iterrows():
        ch = r['channel']
        bm = INDUSTRY_BENCHMARKS.get(ch, {})
        for metric in ['CTR(%)', 'CVR(%)', 'ROAS']:
            bench = bm.get(metric)
            actual = r[metric]
            if bench is None or pd.isna(actual):
                rows.append({
                    'channel': ch, 'metric': metric,
                    'actual': None if pd.isna(actual) else actual,
                    'bottom25': None, 'avg': None, 'top25': None, 'gap': None, 'tier': '측정불가',
                })
                continue
            bottom25, avg, top25 = bench
            gap = round(actual / avg, 2) if metric == 'ROAS' else round(actual - avg, 2)
            if actual >= top25:
                tier = '상위25%이상'
            elif actual >= avg:
                tier = '평균-상위25%'
            elif actual >= bottom25:
                tier = '하위25%-평균'
            else:
                tier = '하위25%미달'
            rows.append({
                'channel': ch, 'metric': metric, 'actual': actual,
                'bottom25': bottom25, 'avg': avg, 'top25': top25, 'gap': gap, 'tier': tier,
            })
    return rows


def allocation_gap(g, objective='전환'):
    """channel_table() 결과의 spend 비중(=현재 예산 배분)을 RECOMMENDED_ALLOCATION의 objective 목표 비율과 비교.
    gap_pp = 현재비중% - 권장비중% (음수=권장보다 과소배분). objective 기본값은 '전환' —
    이 데이터셋엔 전환·매출·CVR만 있고 '인지'(도달/브랜드) 지표가 없어 인지 목표와는 비교하지 않는다."""
    total_spend = g['spend'].sum()
    rows = []
    for _, r in g.iterrows():
        ch = r['channel']
        rec = RECOMMENDED_ALLOCATION.get(ch, {}).get(objective)
        current_pct = round(r['spend'] / total_spend * 100, 1) if total_spend else 0.0
        if rec is None:
            rows.append({'channel': ch, 'objective': objective, 'current_pct': current_pct,
                         'recommended_pct': None, 'gap_pp': None})
            continue
        recommended_pct = round(rec * 100, 1)
        rows.append({
            'channel': ch, 'objective': objective, 'current_pct': current_pct,
            'recommended_pct': recommended_pct, 'gap_pp': round(current_pct - recommended_pct, 1),
        })
    return rows


def priority_score(proposals, weights=(0.4, 0.25, 0.15, 0.2)):
    """proposals: [{name, roi_gap, impact, difficulty, confidence}], 각 0~1 정규화 값. score = 가중합.
    confidence는 channel_roi_confidence()로 데이터에서 계산 — difficulty만 수동 입력값."""
    w_roi, w_impact, w_diff, w_conf = weights
    for p in proposals:
        p['score'] = round(
            p['roi_gap'] * w_roi + p['impact'] * w_impact + p['difficulty'] * w_diff + p['confidence'] * w_conf,
            3,
        )
    return sorted(proposals, key=lambda x: -x['score'])


def default_proposals(df_clean, g, total_revenue):
    """Challenge 예산 재배분 기획안 2건의 4요소(score 계산 전). difficulty만 수동 입력(정성 판단),
    나머지는 데이터로 계산 — run()과 dashboard.py가 동일 로직을 공유하기 위해 분리."""
    return [
        {
            'name': '메타광고 예산 축소 -> 오가닉(콘텐츠/SEO) 재배분',
            'roi_gap': round((g['ROI(%)'].max() - g.loc[g['channel'] == '메타광고', 'ROI(%)'].values[0]) / g['ROI(%)'].max(), 3),
            'impact': round(g.loc[g['channel'] == '오가닉', 'revenue'].values[0] / total_revenue, 3),
            'difficulty': 0.8,  # 수동 입력(정성 판단): 내부 예산 재배정만으로 즉시 착수 가능
            'confidence': channel_roi_confidence(df_clean, '메타광고'),
        },
        {
            'name': '카카오광고 원인 확인 후 정상화, 여유예산은 이메일로 소폭 배정',
            'roi_gap': round((g['ROI(%)'].max() - g.loc[g['channel'] == '카카오광고', 'ROI(%)'].values[0]) / g['ROI(%)'].max(), 3),
            'impact': round(g.loc[g['channel'] == '카카오광고', 'revenue'].values[0] / total_revenue, 3),
            'difficulty': 0.4,  # 수동 입력(정성 판단): 원인 확인 선행 필요, 확정 전까지 실행 보류
            'confidence': channel_roi_confidence(df_clean, '카카오광고'),
        },
    ]


def run(path):
    df, n_raw, n_dup, missing_rows = load_and_clean(path)
    df = flag_outliers(df)
    outliers = df[df['is_outlier']][['date', 'channel', 'revenue', 'conversions']]
    df_clean = df[~df['is_outlier']].copy()

    g = channel_table(df_clean)
    w, last2, wow_change = weekly_wow(df_clean)
    issues = find_issue_candidates(df_clean)

    total_spend = g['spend'].sum()
    total_revenue = g['revenue'].sum()
    total_conv = int(g['conversions'].sum())
    total_roi_net = round((total_revenue - total_spend) / total_spend * 100, 1)
    total_roi_rank = round(total_revenue / total_spend * 100, 1)

    print(f"[정제] 원본 {n_raw}행 / 완전중복 {n_dup}건 제거 / 결측 {len(missing_rows)}건(집계 제외) / 이상치 {len(outliers)}건(집계 제외)")
    for m in missing_rows:
        print("  - 결측:", m)
    for _, o in outliers.iterrows():
        print("  - 이상치:", o['date'], o['channel'], f"매출 {o['revenue']:,.0f}원 / 전환 {int(o['conversions'])}건")

    print(f"\n[핵심 수치] 총광고비 {total_spend:,.0f}원 / 총매출 {total_revenue:,.0f}원 / "
          f"전체ROI(순수익률) {total_roi_net}% / 전체ROI(매출/광고비) {total_roi_rank}% / 총전환 {total_conv:,}건")

    print("\n[채널별 표]")
    print(g.to_string(index=False))

    bmg = benchmark_gap(g)
    alloc = allocation_gap(g, '전환')
    email_retention = [r for r in allocation_gap(g, '리텐션') if r['channel'] == '이메일']

    print("\n[업계 벤치마크 갭] CTR/CVR=업계평균과 %p차, ROAS=업계평균 대비 배수 (context/industry-news.md §1)")
    for r in bmg:
        print("  -", r)

    print("\n[예산 배분 갭] 전환 목표 권장비중 대비, gap_pp = 현재% - 권장% (context/industry-news.md §3)")
    for r in alloc:
        print("  -", r)
    print("  [이메일만 리텐션 목표 기준도 병행 표시]")
    for r in email_retention:
        print("  -", r)

    print(f"\n[전주 대비] {last2[0]} -> {last2[1]}: {wow_change}")

    print(f"\n[이슈 후보] |변화율| >= {WOW_THRESHOLD}% 인 채널×주차×지표 {len(issues)}건")
    for c in sorted(issues, key=lambda x: -abs(x['pct_vs_others'])):
        print("  -", c)

    proposals = priority_score(default_proposals(df_clean, g, total_revenue))
    print("\n[Challenge 우선순위 점수] score = ROI개선폭*0.4 + 비즈니스임팩트*0.25 + 실행난이도*0.15 + 신뢰도*0.2")
    for p in proposals:
        print("  -", p)


if __name__ == '__main__':
    csv_path = sys.argv[1] if len(sys.argv) > 1 else 'data/marketing_performance.csv'
    run(csv_path)
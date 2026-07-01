"""기획자용 내부 프리뷰 대시보드. 참여자 제출 범위 밖(CLAUDE.md·design-conversation.md §7: 대시보드/웹 UI 제외).
계산은 generate_report.py를 그대로 호출 — 이 파일은 그 결과를 시각화·비교만 한다.
실행: py -m streamlit run dashboard.py
"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
import generate_report as gr

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
DECISIONS_PATH = BASE_DIR / "decisions.md"

REPORT_MAP = {
    "marketing_performance.csv": "insight_report.md",
    "marketing_performance_test.csv": "insight_report2.md",
}
METRIC_LABEL = {"spend": "광고비", "revenue": "매출"}
TIER_CLASS = {
    "상위25%이상": "tier-top",
    "평균-상위25%": "tier-midtop",
    "하위25%-평균": "tier-midlow",
    "하위25%미달": "tier-low",
    "측정불가": "tier-na",
}
PALETTE = ["#2d6a4f", "#4361ee", "#7048e8", "#e76f51", "#e63946"]
RANK_MARK = ["①", "②", "③", "④", "⑤"]

st.set_page_config(page_title="마케팅 인사이트 대시보드", page_icon="📊", layout="wide")

CSS = """
<style>
.stat-row{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:20px;}
.stat{background:#fff;border-radius:10px;padding:20px;text-align:center;box-shadow:0 1px 4px rgba(0,0,0,.06);border-top:4px solid;}
.stat-n{font-size:26px;font-weight:800;}
.stat-label{font-size:13px;color:#666;margin-top:2px;}
.stat-sub{font-size:12px;color:#999;margin-top:4px;}
.c-red{border-color:#e63946;color:#e63946;} .c-blue{border-color:#4361ee;color:#4361ee;}
.c-green{border-color:#2d6a4f;color:#2d6a4f;} .c-purple{border-color:#7048e8;color:#7048e8;}

.bar-row{margin-bottom:12px;} .bar-meta{display:flex;justify-content:space-between;font-size:13px;margin-bottom:5px;font-weight:500;}
.bar-track{background:#f0f2f5;border-radius:6px;height:30px;overflow:hidden;}
.bar-fill{height:100%;border-radius:6px;display:flex;align-items:center;padding-left:12px;color:#fff;font-size:12px;font-weight:700;}
.bar-na{height:30px;background:repeating-linear-gradient(45deg,#eef0f3,#eef0f3 8px,#e3e6ea 8px,#e3e6ea 16px);border-radius:6px;display:flex;align-items:center;padding-left:12px;color:#888;font-size:12px;font-weight:700;}

.tag{display:inline-block;font-size:11px;font-weight:700;padding:2px 8px;border-radius:5px;}
.t-best{background:#d0ebe0;color:#1f5c3d;} .t-mid{background:#dde3ff;color:#3452cc;}
.t-low{background:#fff3cd;color:#856404;} .t-na{background:#e9ecef;color:#495057;}

.insight-card{border-radius:10px;padding:18px;border:1px solid #eee;height:100%;}
.i-num{font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;}
.i-title{font-size:13px;font-weight:700;line-height:1.5;margin-bottom:10px;}
.i-section-label{font-size:10px;font-weight:700;text-transform:uppercase;color:#888;margin-bottom:3px;}
.i-section-body{font-size:12px;line-height:1.6;color:#333;}

.pipeline{display:flex;align-items:center;gap:0;flex-wrap:wrap;margin-bottom:8px;}
.pipe-step{background:#f0f4ff;border:2px solid #4361ee;border-radius:8px;padding:10px 14px;text-align:center;min-width:110px;}
.pipe-step .cmd{font-size:12px;font-weight:800;color:#4361ee;font-family:monospace;}
.pipe-step .desc{font-size:10px;color:#555;margin-top:3px;}
.pipe-arrow{font-size:18px;color:#adb5bd;padding:0 6px;}
.pipe-step.input{background:#fff8e1;border-color:#f4a261;} .pipe-step.input .cmd{color:#e76f51;}
.pipe-step.output{background:#e8f5e9;border-color:#2d6a4f;} .pipe-step.output .cmd{color:#2d6a4f;}

.kpi-row{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px;}
.kpi{border-radius:8px;padding:14px;text-align:center;}
.kpi-n{font-size:22px;font-weight:800;} .kpi-l{font-size:12px;margin-top:2px;color:#666;}
.kpi-ch{font-size:11px;margin-top:4px;font-weight:600;}
.up{color:#2d6a4f;} .down{color:#e63946;}
.kpi-blue{background:#f0f3ff;} .kpi-green{background:#f0faf5;} .kpi-purple{background:#f4f0ff;} .kpi-gray{background:#f8f9fa;}

.badge{display:inline-block;font-size:11px;font-weight:700;padding:3px 9px;border-radius:5px;}
.urg-high,.b-p0,.pb-p0{background:#ffe0e3;color:#c9323e;}
.urg-mid,.b-p1,.pb-p1{background:#fff3cd;color:#856404;}

.pattern-item{background:#f8f9fa;border-radius:6px;padding:12px 16px;font-size:13px;margin-bottom:8px;}
.pattern-kw{display:inline-block;background:#dde3ff;color:#4361ee;font-size:11px;font-weight:600;padding:2px 7px;border-radius:3px;margin-right:6px;}

.priority-item{background:#f8f9fa;border-radius:8px;padding:16px;border-top:3px solid;height:100%;}
.priority-name{font-size:13px;font-weight:700;margin-bottom:4px;}
.priority-desc{font-size:12px;color:#555;}
.priority-weight{font-size:20px;font-weight:800;}
.pw-blue{border-color:#4361ee;color:#4361ee;} .pw-orange{border-color:#e76f51;color:#e76f51;}
.pw-green{border-color:#2d6a4f;color:#2d6a4f;} .pw-purple{border-color:#7048e8;color:#7048e8;}

.proposal{border-radius:12px;border:1px solid #e9ecef;margin-bottom:16px;overflow:hidden;}
.proposal-header{padding:18px 22px;display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap;align-items:flex-start;}
.proposal-title{font-size:15px;font-weight:800;margin-bottom:5px;}
.proposal-num{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:1px;color:#888;margin-bottom:6px;}
.priority-badge{display:flex;flex-direction:column;align-items:center;justify-content:center;border-radius:10px;padding:8px 16px;min-width:70px;}
.pb-label{font-size:10px;font-weight:700;text-transform:uppercase;margin-bottom:2px;}
.pb-score{font-size:20px;font-weight:900;}

.score-row{display:flex;justify-content:space-between;align-items:center;font-size:12px;margin-bottom:6px;}
.score-bar-track{background:#e9ecef;border-radius:3px;height:8px;flex:1;margin:0 10px;}
.score-bar-fill{height:100%;border-radius:3px;background:#4361ee;}
.score-val{font-weight:700;font-size:13px;color:#333;min-width:44px;text-align:right;}

.gap-row{display:flex;align-items:center;gap:10px;margin-bottom:10px;font-size:12.5px;}
.gap-label{min-width:120px;font-weight:600;}
.gap-track{position:relative;flex:1;background:#f0f2f5;border-radius:6px;height:20px;}
.gap-cur{position:absolute;top:0;left:0;height:100%;border-radius:6px;background:#4361ee;}
.gap-mark{position:absolute;top:-3px;bottom:-3px;width:3px;background:#e63946;}
.gap-val{min-width:190px;text-align:right;font-variant-numeric:tabular-nums;}

.tier-badge{font-size:10.5px;font-weight:700;padding:2px 7px;border-radius:5px;}
.tier-top{background:#d0ebe0;color:#1f5c3d;} .tier-midtop{background:#dde3ff;color:#3452cc;}
.tier-midlow{background:#fff3cd;color:#856404;} .tier-low{background:#ffe0e3;color:#c9323e;}
.tier-na{background:#e9ecef;color:#495057;}

.gap-table,.bm-table{width:100%;border-collapse:collapse;font-size:13px;}
.gap-table th,.bm-table th{background:#f8f9fa;font-size:11px;font-weight:700;text-transform:uppercase;color:#6c757d;padding:8px 10px;text-align:left;border-bottom:2px solid #e9ecef;}
.gap-table td,.bm-table td{padding:8px 10px;border-bottom:1px solid #f0f2f5;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_data(show_spinner="계산 중...")
def load_all(csv_path_str):
    df, n_raw, n_dup, missing_rows = gr.load_and_clean(csv_path_str)
    df = gr.flag_outliers(df)
    outliers = df[df["is_outlier"]][["date", "channel", "revenue", "conversions"]]
    df_clean = df[~df["is_outlier"]].copy()

    g = gr.channel_table(df_clean)
    w, last2, wow_change = gr.weekly_wow(df_clean)
    issues = gr.find_issue_candidates(df_clean)
    bmg = gr.benchmark_gap(g)
    alloc = gr.allocation_gap(g, "전환")
    email_retention = [r for r in gr.allocation_gap(g, "리텐션") if r["channel"] == "이메일"]

    total_spend = g["spend"].sum()
    total_revenue = g["revenue"].sum()
    total_conv = int(g["conversions"].sum())
    total_roi_rank = round(total_revenue / total_spend * 100, 1) if total_spend else None

    return dict(
        df=df, n_raw=n_raw, n_dup=n_dup, missing_rows=missing_rows, outliers=outliers,
        df_clean=df_clean, g=g, w=w, last2=last2, wow_change=wow_change,
        issues=issues, bmg=bmg, alloc=alloc, email_retention=email_retention,
        total_spend=total_spend, total_revenue=total_revenue, total_conv=total_conv,
        total_roi_rank=total_roi_rank,
    )


def fmt_won(n):
    return f"{n:,.0f}원"


def channel_rank(g, channel):
    names = list(g["channel"])
    return names.index(channel) + 1 if channel in names else None


def roi_tag(rank, n_valid):
    if rank is None:
        return "t-na", "측정 불가"
    if rank == 1:
        return "t-best", "최고 효율"
    if rank <= max(1, (n_valid + 1) // 2):
        return "t-mid", "양호"
    return "t-low", "개선 필요"


def top_n_issues(issues, n=3):
    return sorted(issues, key=lambda x: -abs(x["pct_vs_others"]))[:n]


def issue_card_html(idx, issue):
    direction = "급증" if issue["pct_vs_others"] > 0 else "급락"
    color = "#e63946" if direction == "급증" else "#4361ee"
    metric = METRIC_LABEL.get(issue["metric"], issue["metric"])
    return f'''<div class="insight-card" style="border-left:4px solid {color}">
      <div class="i-num" style="color:{color}">이슈 0{idx} · {metric} {direction}</div>
      <div class="i-title">{issue["channel"]} {issue["week"]} {metric} {direction}</div>
      <div class="i-section-label">근거 수치</div>
      <div class="i-section-body">{issue["week"]} {metric} {issue["value"]:,.0f} (다른 주 평균 {issue["others_avg"]:,.0f} 대비 {issue["pct_vs_others"]:+.1f}%)</div>
    </div>'''


# ---------------- Basic ----------------
def render_basic(data):
    g = data["g"]

    stat_html = (
        '<div class="stat-row">'
        f'<div class="stat c-blue"><div class="stat-n">{fmt_won(data["total_spend"])}</div><div class="stat-label">총 지출 (유료)</div></div>'
        f'<div class="stat c-green"><div class="stat-n">{fmt_won(data["total_revenue"])}</div><div class="stat-label">총 매출 (전 채널)</div></div>'
        f'<div class="stat c-red"><div class="stat-n">{data["total_roi_rank"]}%</div><div class="stat-label">전체 ROI</div>'
        f'<div class="stat-sub">ROAS {round(data["total_revenue"]/data["total_spend"],2) if data["total_spend"] else "-"}배</div></div>'
        f'<div class="stat c-purple"><div class="stat-n">{data["total_conv"]:,}</div><div class="stat-label">총 전환수 (건)</div></div>'
        '</div>'
    )
    st.markdown(stat_html, unsafe_allow_html=True)

    st.markdown("#### 📊 채널별 ROI 순위 (ROI = 매출 / 광고비 × 100)")
    valid = g[g["ROI(%)"].notna()].sort_values("ROI(%)", ascending=False)
    max_roi = valid["ROI(%)"].max() if len(valid) else 1
    bars = ""
    for i, (_, r) in enumerate(valid.iterrows()):
        width = round(r["ROI(%)"] / max_roi * 100, 1)
        color = PALETTE[i % len(PALETTE)]
        mark = RANK_MARK[i] if i < len(RANK_MARK) else str(i + 1)
        bars += (
            f'<div class="bar-row"><div class="bar-meta"><span>{mark} {r["channel"]}</span><span>{r["ROI(%)"]:.1f}%</span></div>'
            f'<div class="bar-track"><div class="bar-fill" style="width:{width}%;background:{color}">{r["ROI(%)"]:.1f}% · ROAS {r["ROAS"]:.2f}</div></div></div>'
        )
    for _, r in g[g["ROI(%)"].isna()].iterrows():
        bars += (
            f'<div class="bar-row"><div class="bar-meta"><span>– {r["channel"]}</span><span>측정 불가</span></div>'
            f'<div class="bar-na">광고비 0원 · 전환 {int(r["conversions"]):,}건 · CVR {r["CVR(%)"]:.2f}%</div></div>'
        )
    st.markdown(bars, unsafe_allow_html=True)

    st.markdown("#### 📋 채널별 상세 (Python 계산값)")
    st.caption("광고비 0 채널은 ROI/ROAS 0으로 나누기 발생 → '측정 불가'로 표기(집계 제외 아님).")
    show = g[["channel", "spend", "revenue", "conversions", "ROI(%)", "ROAS", "CTR(%)", "CVR(%)"]]
    st.dataframe(
        show, hide_index=True, width="stretch",
        column_config={
            "channel": "채널",
            "spend": st.column_config.NumberColumn("광고비(원)", format="%,.0f"),
            "revenue": st.column_config.NumberColumn("매출(원)", format="%,.0f"),
            "conversions": st.column_config.NumberColumn("전환수", format="%,.0f"),
            "ROI(%)": st.column_config.NumberColumn("ROI(%)", format="%.1f%%"),
            "ROAS": st.column_config.NumberColumn("ROAS"),
            "CTR(%)": st.column_config.NumberColumn("CTR(%)", format="%.2f%%"),
            "CVR(%)": st.column_config.NumberColumn("CVR(%)", format="%.2f%%"),
        },
    )

    st.markdown(f"#### 💡 이슈 신호 (다른 주 평균 대비 ±{gr.WOW_THRESHOLD}% 이상)")
    top_issues = top_n_issues(data["issues"], 3)
    if top_issues:
        cols = st.columns(len(top_issues))
        for col, (i, issue) in zip(cols, enumerate(top_issues, 1)):
            with col:
                st.markdown(issue_card_html(i, issue), unsafe_allow_html=True)
    else:
        st.caption(f"±{gr.WOW_THRESHOLD}% 기준을 넘는 이슈 신호가 없습니다.")

    organic = g[(g["channel"] == "오가닉") & (g["spend"] == 0)]
    if len(organic):
        rank = channel_rank(g, "오가닉")
        st.markdown(
            f'''<div class="insight-card" style="border-left:4px solid #4361ee;margin-top:12px">
              <div class="i-num" style="color:#4361ee">구조적 시그널 · 비용 불투명 채널</div>
              <div class="i-title">오가닉 — 매출 {rank}위, 광고비 0원</div>
              <div class="i-section-body">spend=0은 "무비용"이 아니라 이 데이터셋이 콘텐츠·SEO·브랜드 효과 등 실제 비용을 포착하지 못한다는 뜻. ROI/ROAS는 측정 불가로 유지.</div>
            </div>''',
            unsafe_allow_html=True,
        )

    st.markdown("#### 📈 전주 대비 변화율")
    last2, wow, w = data["last2"], data["wow_change"], data["w"]
    prev_row = w[w["week"] == last2[0]].iloc[0]
    cur_row = w[w["week"] == last2[1]].iloc[0]
    wow_df = pd.DataFrame([
        {"지표": "지출", "이전주": prev_row["spend"], "현재주": cur_row["spend"], "변화율(%)": wow["spend"]},
        {"지표": "매출", "이전주": prev_row["revenue"], "현재주": cur_row["revenue"], "변화율(%)": wow["revenue"]},
        {"지표": "전환수", "이전주": prev_row["conversions"], "현재주": cur_row["conversions"], "변화율(%)": wow["conversions"]},
        {"지표": "CTR(%)", "이전주": round(prev_row["CTR(%)"], 2), "현재주": round(cur_row["CTR(%)"], 2), "변화율(%)": wow["CTR(%)"]},
    ])
    st.dataframe(
        wow_df, hide_index=True, width="stretch",
        column_config={
            "이전주": st.column_config.NumberColumn(format="%,.1f"),
            "현재주": st.column_config.NumberColumn(format="%,.1f"),
            "변화율(%)": st.column_config.NumberColumn(format="%+.1f%%"),
        },
    )
    st.caption(f"{last2[0]} → {last2[1]} 비교")

    with st.expander(
        f"🔍 데이터 품질 상세 — 원본 {data['n_raw']}행 · 중복 {data['n_dup']}건 제거 · "
        f"결측 {len(data['missing_rows'])}건 · 이상치 {len(data['outliers'])}건 (모두 집계 제외)"
    ):
        st.write("**결측** (0으로 채우지 않고 집계에서 자동 제외)")
        st.dataframe(pd.DataFrame(data["missing_rows"]), hide_index=True, width="stretch") if data["missing_rows"] else st.caption("없음")
        st.write(f"**매출 이상치** (채널 평균 AOV의 {gr.AOV_OUTLIER_MULTIPLIER}배 초과)")
        st.dataframe(data["outliers"], hide_index=True, width="stretch") if len(data["outliers"]) else st.caption("없음")

    with st.expander("📝 의사결정 로그 (decisions.md)"):
        if DECISIONS_PATH.exists():
            st.markdown(DECISIONS_PATH.read_text(encoding="utf-8"))
        else:
            st.caption("decisions.md 파일이 없습니다.")


# ---------------- Standard ----------------
def render_standard(data, csv_choice):
    g = data["g"]

    st.markdown("#### ⚙️ 파이프라인 구성 — 새 CSV 넣으면 자동 재현")
    st.markdown(
        '''<div class="pipeline">
          <div class="pipe-step input"><div class="cmd">새 CSV</div><div class="desc">data/ 폴더에 추가</div></div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-step"><div class="cmd">/analyze</div><div class="desc">정제·품질 점검</div></div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-step"><div class="cmd">/insight</div><div class="desc">ROI·이슈·변화율</div></div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-step"><div class="cmd">/generate</div><div class="desc">generate_report.py 계산</div></div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-step"><div class="cmd">/review</div><div class="desc">자가 점검</div></div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-step output"><div class="cmd">제출</div><div class="desc">insight_report.md</div></div>
        </div>
        <div class="pipeline" style="margin-top:6px">
          <div class="pipe-step input"><div class="cmd">watch_pipeline.py</div><div class="desc">data/ 폴더 실시간 감시</div></div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-step output"><div class="cmd">calc_*.md</div><div class="desc">저장 즉시 자동 계산</div></div>
        </div>''',
        unsafe_allow_html=True,
    )
    st.caption(f"지금 이 화면은 「{csv_choice.name}」 기준으로 위 파이프라인의 계산 단계를 실시간 재현한 것입니다 — 사이드바에서 CSV를 바꾸면 전체 지표가 다시 계산됩니다.")

    st.markdown(f"#### 📬 주간 성과 리포트 — {data['last2'][1]}")
    last2, wow, w = data["last2"], data["wow_change"], data["w"]
    cur = w[w["week"] == last2[1]].iloc[0]

    def kpi(color, val, label, chg):
        cls = "up" if chg >= 0 else "down"
        arrow = "↑" if chg >= 0 else "↓"
        return f'<div class="kpi kpi-{color}"><div class="kpi-n">{val}</div><div class="kpi-l">{label}</div><div class="kpi-ch {cls}">{arrow} {chg:+.1f}% (전주)</div></div>'

    kpi_html = '<div class="kpi-row">' + \
        kpi("blue", fmt_won(cur["spend"]), f"{last2[1]} 지출", wow["spend"]) + \
        kpi("green", fmt_won(cur["revenue"]), f"{last2[1]} 매출", wow["revenue"]) + \
        kpi("purple", f'{int(cur["conversions"]):,}', "전환수", wow["conversions"]) + \
        kpi("gray", f'{cur["CTR(%)"]:.2f}%', "전체 CTR", wow["CTR(%)"]) + \
        '</div>'
    st.markdown(kpi_html, unsafe_allow_html=True)

    st.markdown("**🧭 경영진용 — 채널 효율 시그널**")
    valid = g[g["ROI(%)"].notna()].sort_values("ROI(%)", ascending=False).reset_index(drop=True)
    rank_map = {row["channel"]: i + 1 for i, row in valid.iterrows()}
    n_valid = len(valid)
    rows = ""
    for _, r in g.iterrows():
        rank = rank_map.get(r["channel"])
        cls, label = roi_tag(rank, n_valid)
        roi_txt = "측정 불가" if pd.isna(r["ROI(%)"]) else f'{r["ROI(%)"]:.1f}%'
        rows += f'<tr><td>{r["channel"]}</td><td>{roi_txt}</td><td><span class="tag {cls}">{label}</span></td></tr>'
    st.markdown(f'<table class="gap-table"><thead><tr><th>채널</th><th>누적 ROI</th><th>시그널</th></tr></thead><tbody>{rows}</tbody></table>', unsafe_allow_html=True)

    st.markdown("**🚨 마케팅팀용 — 이번 주기 이상 항목**")
    top_issues = top_n_issues(data["issues"], 3)
    if top_issues:
        rows = ""
        for c in top_issues:
            urg_cls, urg_label = ("urg-high", "🔴 높음") if abs(c["pct_vs_others"]) >= 100 else ("urg-mid", "🟡 중간")
            metric = METRIC_LABEL.get(c["metric"], c["metric"])
            rows += (
                f'<tr><td>{c["channel"]} {c["week"]} {metric}</td>'
                f'<td>{c["value"]:,.0f} (평균 대비 {c["pct_vs_others"]:+.1f}%)</td>'
                f'<td><span class="badge {urg_cls}">{urg_label}</span></td></tr>'
            )
        st.markdown(f'<table class="gap-table"><thead><tr><th>항목</th><th>현상</th><th>긴급도</th></tr></thead><tbody>{rows}</tbody></table>', unsafe_allow_html=True)
    else:
        st.caption("이상 항목 없음")

    st.markdown("**🔁 반복 패턴 & 전략 시그널**")
    patterns = ""
    zero_spend = g[g["spend"] == 0]
    for _, r in zero_spend.iterrows():
        rank = channel_rank(g, r["channel"])
        patterns += (
            f'<div class="pattern-item"><span class="pattern-kw">{r["channel"]}</span>'
            f'<strong>광고비 0원으로 매출 {rank}위({r["revenue"]:,.0f}원):</strong> '
            f'spend 컬럼이 콘텐츠·SEO 등 실제 비용을 포착하지 못하는 채널일 가능성 — ROI는 "측정 불가"로 유지.</div>'
        )
    if len(valid) >= 2:
        best, worst = valid.iloc[0], valid.iloc[-1]
        if worst["ROI(%)"]:
            ratio = best["ROI(%)"] / worst["ROI(%)"]
            patterns += (
                f'<div class="pattern-item"><span class="pattern-kw">효율 격차</span>'
                f'<strong>{best["channel"]}({best["ROI(%)"]:.0f}%) vs {worst["channel"]}({worst["ROI(%)"]:.0f}%) ROI {ratio:.1f}배 격차:</strong> '
                f'저효율 채널 예산 일부를 고효율 채널로 이동 검토.</div>'
            )
    st.markdown(patterns or '<p class="section-note">패턴 없음</p>', unsafe_allow_html=True)


# ---------------- Challenge ----------------
def render_challenge(data):
    g, df_clean = data["g"], data["df_clean"]

    st.markdown("#### 📈 업계 벤치마크 갭 (context/industry-news.md §1)")
    rows = ""
    for r in data["bmg"]:
        cls = TIER_CLASS.get(r["tier"], "tier-na")
        actual = "-" if r["actual"] is None else f'{r["actual"]:.2f}'
        b25 = "-" if r["bottom25"] is None else f'{r["bottom25"]:.2f}'
        avg = "-" if r["avg"] is None else f'{r["avg"]:.2f}'
        t25 = "-" if r["top25"] is None else f'{r["top25"]:.2f}'
        if r["gap"] is None:
            gap_txt = "-"
        elif r["metric"] == "ROAS":
            gap_txt = f'{r["gap"]:.2f}배'
        else:
            gap_txt = f'{r["gap"]:+.2f}%p'
        rows += (
            f'<tr><td>{r["channel"]}</td><td>{r["metric"]}</td><td>{actual}</td><td>{b25}</td><td>{avg}</td><td>{t25}</td>'
            f'<td>{gap_txt}</td><td><span class="tier-badge {cls}">{r["tier"]}</span></td></tr>'
        )
    st.markdown(
        f'<table class="bm-table"><thead><tr><th>채널</th><th>지표</th><th>실측</th><th>하위25%</th><th>평균</th><th>상위25%</th><th>격차</th><th>등급</th></tr></thead><tbody>{rows}</tbody></table>',
        unsafe_allow_html=True,
    )

    st.markdown("#### 💰 예산 배분 갭 (전환 목표 권장비중 대비, §3)")
    gap_html = ""
    for r in data["alloc"]:
        if r["recommended_pct"] is None:
            continue
        gap_html += (
            f'<div class="gap-row"><span class="gap-label">{r["channel"]}</span>'
            f'<div class="gap-track"><div class="gap-cur" style="width:{min(r["current_pct"],100)}%"></div>'
            f'<div class="gap-mark" style="left:{min(r["recommended_pct"],100)}%"></div></div>'
            f'<span class="gap-val">현재 {r["current_pct"]}% · 권장 {r["recommended_pct"]}% ({r["gap_pp"]:+.1f}%p)</span></div>'
        )
    for r in data["email_retention"]:
        if r["recommended_pct"] is None:
            continue
        gap_html += (
            f'<div class="gap-row"><span class="gap-label">{r["channel"]}(리텐션 기준)</span>'
            f'<div class="gap-track"><div class="gap-cur" style="width:{min(r["current_pct"],100)}%;background:#7048e8"></div>'
            f'<div class="gap-mark" style="left:{min(r["recommended_pct"],100)}%"></div></div>'
            f'<span class="gap-val">현재 {r["current_pct"]}% · 권장 {r["recommended_pct"]}% ({r["gap_pp"]:+.1f}%p)</span></div>'
        )
    st.markdown(gap_html, unsafe_allow_html=True)
    st.caption("파란/보라 막대=현재 예산비중, 빨간 선=업계 권장비중. 이 데이터셋엔 '인지' 지표가 없어 전환 목표 기준으로만 비교(이메일은 리텐션 기준도 병행).")

    st.markdown("#### ⚖️ 우선순위 판단 기준")
    default_w = gr.priority_score.__defaults__[0]
    weight_items = [
        ("ROI 개선폭", default_w[0], "pw-blue"),
        ("비즈니스 임팩트", default_w[1], "pw-orange"),
        ("실행 난이도", default_w[2], "pw-green"),
        ("신뢰도(데이터 기반)", default_w[3], "pw-purple"),
    ]
    cols = st.columns(4)
    for col, (name, val, cls) in zip(cols, weight_items):
        col.markdown(
            f'<div class="priority-item {cls}"><div class="priority-weight {cls}">{val*100:.0f}%</div><div class="priority-name">{name}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("#### 🧮 우선순위 점수 계산기 (가중치를 직접 조정)")
    c1, c2, c3, c4 = st.columns(4)
    w_roi = c1.slider("ROI 개선폭", 0.0, 1.0, float(default_w[0]), 0.05, key="w_roi")
    w_impact = c2.slider("비즈니스 임팩트", 0.0, 1.0, float(default_w[1]), 0.05, key="w_impact")
    w_diff = c3.slider("실행 난이도", 0.0, 1.0, float(default_w[2]), 0.05, key="w_diff")
    w_conf = c4.slider("신뢰도", 0.0, 1.0, float(default_w[3]), 0.05, key="w_conf")
    wsum = w_roi + w_impact + w_diff + w_conf
    note = "" if abs(wsum - 1) < 1e-6 else " — 1.0이 아니면 점수는 절대값이 아닌 상대 비교용으로만 참고하세요"
    st.caption(f"가중치 합계: {wsum:.2f}{note}")

    raw_proposals = gr.default_proposals(df_clean, g, data["total_revenue"])
    scored = gr.priority_score([dict(p) for p in raw_proposals], weights=(w_roi, w_impact, w_diff, w_conf))

    def proposal_card(idx, p, badge, badge_cls):
        return f'''<div class="proposal">
          <div class="proposal-header" style="background:#fafbfc;border-bottom:1px solid #eee">
            <div><div class="proposal-num">기획안 0{idx}</div><div class="proposal-title">{p["name"]}</div></div>
            <div class="priority-badge {badge_cls}"><div class="pb-label">Priority</div><div class="pb-score">{badge}</div></div>
          </div>
          <div style="padding:0 22px 20px">
            <div class="score-row"><span>ROI 개선폭</span><div class="score-bar-track"><div class="score-bar-fill" style="width:{p['roi_gap']*100:.0f}%"></div></div><span class="score-val">{p['roi_gap']:.3f}</span></div>
            <div class="score-row"><span>비즈니스 임팩트</span><div class="score-bar-track"><div class="score-bar-fill" style="width:{p['impact']*100:.0f}%"></div></div><span class="score-val">{p['impact']:.3f}</span></div>
            <div class="score-row"><span>실행 난이도</span><div class="score-bar-track"><div class="score-bar-fill" style="width:{p['difficulty']*100:.0f}%"></div></div><span class="score-val">{p['difficulty']:.3f}</span></div>
            <div class="score-row"><span>신뢰도</span><div class="score-bar-track"><div class="score-bar-fill" style="width:{p['confidence']*100:.0f}%"></div></div><span class="score-val">{p['confidence']:.3f}</span></div>
            <div class="score-row" style="font-weight:700;font-size:14px"><span>총점</span><div class="score-bar-track"><div class="score-bar-fill" style="width:{min(p['score']*100,100):.0f}%;background:#e63946"></div></div><span class="score-val" style="color:#e63946">{p['score']:.3f}</span></div>
          </div>
        </div>'''

    for i, p in enumerate(scored):
        badge = "P0" if i == 0 else f"P{i}"
        badge_cls = "pb-p0" if i == 0 else "pb-p1"
        st.markdown(proposal_card(i + 1, p, badge, badge_cls), unsafe_allow_html=True)

    with st.expander("➕ 직접 시나리오 추가해서 비교해보기"):
        name = st.text_input("시나리오 이름", "새 시나리오", key="sc_name")
        s1, s2, s3, s4 = st.columns(4)
        v_roi = s1.slider("ROI 개선폭", 0.0, 1.0, 0.5, 0.05, key="sc_roi")
        v_impact = s2.slider("비즈니스 임팩트", 0.0, 1.0, 0.5, 0.05, key="sc_impact")
        v_diff = s3.slider("실행 난이도", 0.0, 1.0, 0.5, 0.05, key="sc_diff")
        v_conf = s4.slider("신뢰도", 0.0, 1.0, 0.5, 0.05, key="sc_conf")
        if st.button("시나리오 점수 계산", key="sc_run"):
            custom = {"name": name, "roi_gap": v_roi, "impact": v_impact, "difficulty": v_diff, "confidence": v_conf}
            combined = gr.priority_score([dict(p) for p in raw_proposals] + [custom], weights=(w_roi, w_impact, w_diff, w_conf))
            names = [c["name"] for c in combined]
            rank = names.index(name) + 1
            st.success(f'"{name}" 점수 {combined[names.index(name)]["score"]:.3f} · 전체 {len(combined)}건 중 {rank}위')

    st.markdown("#### 🗺️ 재배분 로드맵 요약")
    roadmap_rows = "".join(
        f'<tr><td><span class="badge {"b-p0" if i==0 else "b-p1"}">{"P0" if i==0 else f"P{i}"}</span></td>'
        f'<td><strong>{p["name"]}</strong></td><td>{p["score"]:.3f}</td></tr>'
        for i, p in enumerate(scored)
    )
    st.markdown(
        f'<table class="gap-table"><thead><tr><th>우선순위</th><th>기획안</th><th>점수</th></tr></thead><tbody>{roadmap_rows}</tbody></table>',
        unsafe_allow_html=True,
    )
    st.caption("카드의 지표는 실시간 계산 요약입니다. 트렌드 상태·재배분 인사이트 등 서술 해석은 '리포트 원문' 탭에서 확인하세요.")


# ---------------- 리포트 원문 ----------------
def render_report_viewer(csv_choice):
    report_name = REPORT_MAP.get(csv_choice.name)
    report_path = OUTPUT_DIR / report_name if report_name else None
    calc_path = OUTPUT_DIR / f"calc_{csv_choice.stem}.md"
    if report_path and report_path.exists():
        st.caption(f"{csv_choice.name} ↔ {report_path.name} (Claude 해석 포함 최종 리포트, 읽기 전용)")
        st.markdown(report_path.read_text(encoding="utf-8"))
    elif calc_path.exists():
        st.caption(f"{csv_choice.name} ↔ {calc_path.name} (watch_pipeline.py 계산 결과만, 해석 없음)")
        st.markdown(calc_path.read_text(encoding="utf-8"))
    else:
        st.info("이 CSV에 대응하는 리포트(.md)가 아직 없습니다. 다른 탭의 실시간 계산 결과를 참고하세요.")


# ---------------- main ----------------
csv_files = sorted(DATA_DIR.glob("*.csv"))
if not csv_files:
    st.error(f"{DATA_DIR}에 CSV가 없습니다.")
    st.stop()

st.sidebar.title("⚙️ 데이터 소스")
csv_names = [p.name for p in csv_files]
csv_selected_name = st.sidebar.selectbox("CSV 선택", csv_names)
csv_choice = DATA_DIR / csv_selected_name
data = load_all(str(csv_choice))
st.sidebar.caption(
    f"원본 {data['n_raw']}행 · 중복 {data['n_dup']}건 · 결측 {len(data['missing_rows'])}건 · "
    f"이상치 {len(data['outliers'])}건 제외 후 집계"
)
st.sidebar.info("🛈 기획자용 내부 프리뷰 도구 — 참여자 제출 범위 아님(CLAUDE.md 참고).")

st.title("📊 마케팅 성과 인사이트 대시보드")
st.caption("계산은 generate_report.py(Python) 고정 로직 그대로 사용 — 이 화면은 시각화·비교만 담당합니다.")

tab_basic, tab_standard, tab_challenge, tab_report = st.tabs(["🟢 Basic", "🟡 Standard", "🔴 Challenge", "📄 리포트 원문"])
with tab_basic:
    render_basic(data)
with tab_standard:
    render_standard(data, csv_choice)
with tab_challenge:
    render_challenge(data)
with tab_report:
    render_report_viewer(csv_choice)

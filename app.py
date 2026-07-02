import pandas as pd
import streamlit as st

# 1. 웹사이트 상단 제목 설정
st.set_page_config(layout="wide", page_title="나만의 퀀트 스크리너")
st.title("📈 퀀트 시그널 스크리너")
st.caption("🔄 신호 기준일: 2026-07-02 | 매일 새벽 자동 업데이트")

# 2. 이지인베스팅 스타일 필터 바 (가로 배치)
col1, col2, col3, col4 = st.columns(4)
with col1:
    nation = st.selectbox("🌐 국가", ["전체", "한국", "미국"])
with col2:
    asset = st.selectbox("📦 자산", ["전체", "주식", "ETF"])
with col3:
    signal = st.selectbox("⚡ 신호", ["전체", "이평선 근접", "신고가 돌파"])
with col4:
    mcap = st.selectbox("💰 시총", ["전체", "≥$1B", "≥$10B", "≥$100B"])

# 3. 정렬 버튼
sort_by = st.radio("📊 정렬 기준", ["승률순", "수익률순"], horizontal=True)


# 4. 임시 데이터 (나중에 자동으로 채워질 가짜 데이터입니다)
def get_mock_data():
    return pd.DataFrame(
        [
            {
                "종목코드": "AAPL",
                "종목명": "애플 (Apple)",
                "국가": "미국",
                "자산": "주식",
                "신호": "이평선 근접",
                "시총": "≥$100B",
                "승률(%)": 100.0,
                "평균수익률(%)": 4.9,
            },
            {
                "종목코드": "005930",
                "종목명": "삼성전자",
                "국가": "한국",
                "자산": "주식",
                "신호": "신고가 돌파",
                "시총": "≥$100B",
                "승률(%)": 85.5,
                "평균수익률(%)": 3.2,
            },
            {
                "종목코드": "SPY",
                "종목명": "SPDR S&P 500 ETF",
                "국가": "미국",
                "자산": "ETF",
                "신호": "이평선 근접",
                "시총": "≥$100B",
                "승률(%)": 78.1,
                "평균수익률(%)": 2.1,
            },
        ]
    )


df = get_mock_data()

# 5. 필터링 로직 작동
filtered_df = df.copy()
if nation != "전체":
    filtered_df = filtered_df[filtered_df["국가"] == nation]
if asset != "전체":
    filtered_df = filtered_df[filtered_df["자산"] == asset]
if signal != "전체":
    filtered_df = filtered_df[filtered_df["신호"] == signal]
if mcap != "전체":
    filtered_df = filtered_df[filtered_df["시총"] == mcap]

# 정렬 적용
if sort_by == "승률순":
    filtered_df = filtered_df.sort_values(by="승률(%)", ascending=False)
else:
    filtered_df = filtered_df.sort_values(by="평균수익률(%)", ascending=False)

# 6. 화면에 표 그리기
st.subheader(f"🔍 조건 검색 결과 ({len(filtered_df)}개)")
st.dataframe(filtered_df, use_container_width=True, hide_index=True)

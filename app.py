import datetime
import pandas as pd
import streamlit as st
import yfinance as yf

# 1. 웹사이트 레이아웃 설정
st.set_page_config(layout="wide", page_title="전천후 계절성 스크리너")
st.title("🎯 매수일 기준 최적 보유기간 x 종목 매칭 스크리너")
st.caption(
    "지정한 날짜에 매수했을 때, 몇 일 동안 보유해야 가장 승률이 높은지 모든 경우의 수를 계산합니다."
)

# 분석할 핵심 우량주 및 ETF 유니버스
TICKERS = {
    "애플 (AAPL)": "AAPL",
    "엔비디아 (NVDA)": "NVDA",
    "테슬라 (TSLA)": "TSLA",
    "마이크로소프트 (MSFT)": "MSFT",
    "아마존 (AMZN)": "AMZN",
    "구글 (GOOGL)": "GOOGL",
    "메타 (META)": "META",
    "S&P500 ETF (SPY)": "SPY",
    "나스닥100 ETF (QQQ)": "QQQ",
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "현대차": "005380.KS",
    "기아": "000270.KS",
    "네이버 (NAVER)": "035420.KS",
    "에코프로비엠": "247540.KQ",
    "코스피 200 ETF (KODEX 200)": "069500.KS",
}

# 2. 사이드바 제어판 설정
st.sidebar.header("🎛️ 스크리닝 조건 설정")

market_filter = st.sidebar.selectbox("🌐 국가 선택", ["전체", "미국 주식/ETF", "한국 주식/ETF"])

# 유저가 원하는 매수 기준일 (예: 7월 3일)
base_date = st.sidebar.date_input(
    "📅 매수 기준일 선택 (월/일 데이터만 활용)", datetime.date(2026, 7, 3)
)
target_month = base_date.month
target_day = base_date.day

years = st.sidebar.slider("⏳ 분석 기간 (과거 몇 년?)", min_value=3, max_value=15, value=10)
min_win_rate = st.sidebar.slider(
    "🎯 최소 승률 커트라인 (%)", min_value=50, max_value=100, value=70
)

# 💡 컴퓨터가 자동으로 테스트해 볼 보유 기간 리스트 (일주일, 2주, 3주, 한달, 45일, 두달, 석달)
HOLDING_PERIODS = [7, 14, 21, 30, 45, 60, 90]


# KeyError를 방지하기 위해 종목별로 안전하게 따로 다운로드하는 함수 (캐싱 적용)
@st.cache_data(ttl=3600)
def get_safe_ticker_data(ticker_code, lookback_years):
    current_year = datetime.datetime.now().year
    start_date = f"{current_year - lookback_years - 2}-01-01"
    try:
        df = yf.download(ticker_code, start=start_date, progress=False)
        if df.empty:
            return None
        # 데이터 구조 안정화 처리
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df["Adj Close"].dropna()
    except Exception:
        return None


# 3. 스크리닝 실행 버튼
if st.button("🔍 모든 종목 x 보유 기간 자동 연산 스크리닝 시작"):
    results = []
    current_year = datetime.datetime.now().year

    # 진행률 표시 바
    progress_bar = st.progress(0)
    ticker_items = list(TICKERS.items())

    for idx, (name, ticker) in enumerate(ticker_items):
        # 진행도 업데이트
        progress_bar.progress((idx + 1) / len(ticker_items))

        # 국가 필터링
        if market_filter == "미국 주식/ETF" and ".K" in ticker:
            continue
        if market_filter == "한국 주식/ETF" and ".K" not in ticker:
            continue

        # 데이터 가져오기
        stock_series = get_safe_ticker_data(ticker, years)
        if stock_series is None or len(stock_series) == 0:
            continue

        # 💡 하나의 종목에 대해 7일, 14일, 21일... 모든 기간을 대입하며 백테스팅
        for days in HOLDING_PERIODS:
            yearly_returns = []

            for y in range(current_year - years, current_year):
                try:
                    start_p = datetime.date(y, target_month, target_day)
                    end_p = start_p + datetime.timedelta(days=days)

                    start_str = start_p.strftime("%Y-%m-%d")
                    end_str = end_p.strftime("%Y-%m-%d")

                    # 해당 연도의 특정 기간 주가 추출
                    period_data = stock_series.loc[start_str:end_str]

                    if len(period_data) >= 2:
                        buy_price = period_data.iloc[0]
                        sell_price = period_data.iloc[-1]

                        if hasattr(buy_price, "item"):
                            buy_price = buy_price.item()
                        if hasattr(sell_price, "item"):
                            sell_price = sell_price.item()

                        ret = ((sell_price - buy_price) / buy_price) * 100
                        yearly_returns.append(ret)
                except Exception:
                    continue

            # 결과 집계
            if yearly_returns:
                wins = sum(1 for r in yearly_returns if r > 0)
                win_rate = (wins / len(yearly_returns)) * 100
                avg_return = sum(yearly_returns) / len(yearly_returns)

                # 날짜 가독성을 위해 매도 타깃 날짜 계산
                dummy_start = datetime.date(2026, target_month, target_day)
                dummy_end = dummy_start + datetime.timedelta(days=days)

                results.append(
                    {
                        "종목명": name,
                        "보유 기간": f"{days}일 동안 보유",
                        "매수일": f"{target_month}월 {target_day}일",
                        "예정 매도일": f"{dummy_end.month}월 {dummy_end.day}일",
                        "승률 (%)": round(win_rate, 1),
                        "평균 수익률 (%)": round(avg_return, 2),
                        "성공 데이터": f"{wins}년 성공 / {len(yearly_returns)}년 중",
                    }
                )

    # 4. 결과 출력
    if results:
        res_df = pd.DataFrame(results)
        # 유저가 설정한 최소 승률 커트라인 필터 적용
        filtered_df = res_df[res_df["승률 (%)"] >= min_win_rate]

        # 승률 높은 순(1차) -> 평균 수익률 높은 순(2차)으로 정렬
        filtered_df = filtered_df.sort_values(
            by=["승률 (%)", "평균 수익률 (%)"], ascending=[False, False]
        )

        st.success(
            f"📊 **{target_month}월 {target_day}일** 매수 기준, 역대 승률이 가장 높았던 마법의 보유 기간 순위"
        )
        st.dataframe(
            filtered_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "승률 (%)": st.column_config.NumberColumn(format="%.1f%%"),
                "평균 수익률 (%)": st.column_config.NumberColumn(format="%.2f%%"),
            },
        )
    else:
        st.warning("조건에 부합하는 결과가 없습니다. 승률 커트라인을 낮춰보세요.")

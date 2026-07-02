import datetime
import pandas as pd
import streamlit as st
import yfinance as yf

# 1. 웹사이트 레이아웃 설정
st.set_page_config(layout="wide", page_title="대형주 계절성 스크리너")
st.title("🚀 한국/미국 주도주 계절성(Seasonality) 스크리너")
st.caption("지정한 날짜에 매수했을 때, 과거 역사적으로 가장 승률이 높았던 종목을 찾아냅니다.")

# 2. 분석할 핵심 종목 유니버스 정의 (무료 서버 안정성을 위해 알짜배기로 구성)
TICKERS = {
    # 미국 주식 및 대표 ETF
    "애플 (AAPL)": "AAPL",
    "엔비디아 (NVDA)": "NVDA",
    "테슬라 (TSLA)": "TSLA",
    "마이크로소프트 (MSFT)": "MSFT",
    "아마존 (AMZN)": "AMZN",
    "구글 (GOOGL)": "GOOGL",
    "메타 (META)": "META",
    "AMD (AMD)": "AMD",
    "S&P500 ETF (SPY)": "SPY",
    "나스닥100 ETF (QQQ)": "QQQ",
    "반도체 ETF (SOXX)": "SOXX",
    # 한국 주식 및 대표 ETF
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "현대차": "005380.KS",
    "기아": "000270.KS",
    "네이버 (NAVER)": "035420.KS",
    "카카오": "035720.KS",
    "셀트리온": "068270.KS",
    "POSCO홀딩스": "005490.KS",
    "에코프로비엠": "247540.KQ",
    "에코프로": "086520.KQ",
    "코스피 200 ETF (KODEX 200)": "069500.KS",
    "코스닥 150 ETF (KODEX 코스닥150)": "229200.KS",
}

# 3. 사이드바 제어판 설정
st.sidebar.header("🎛️ 스크리닝 조건 설정")

# 국가 필터
market_filter = st.sidebar.selectbox("🌐 국가 선택", ["전체", "미국 주식/ETF", "한국 주식/ETF"])

# 날짜 선택 (기본값 7월 3일)
base_date = st.sidebar.date_input(
    "📅 매수 기준일 선택 (월/일만 활용됨)", datetime.date(2026, 7, 3)
)
target_month = base_date.month
target_day = base_date.day

# 보유 기간 및 분석 연도 설정
holding_days = st.sidebar.number_input(
    "⏳ 보유 기간 (달력일 기준 몇 일 동안 보유?)", min_value=1, max_value=90, value=14
)
years = st.sidebar.slider("⏳ 분석 기간 (과거 몇 년?)", min_value=3, max_value=15, value=10)
min_win_rate = st.sidebar.slider(
    "🎯 최소 승률 커트라인 (%)", min_value=0, max_value=100, value=70
)


# 4. 데이터 일괄 다운로드 함수 (캐싱 적용으로 속도 극대화)
@st.cache_data(ttl=3600)
def download_all_data(ticker_list, lookback_years):
    current_year = datetime.datetime.now().year
    start_date = f"{current_year - lookback_years - 2}-01-01"
    # 모든 종목 데이터를 한 번에 긁어옵니다
    df = yf.download(list(ticker_list.values()), start=start_date, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df = df["Adj Close"]
    return df


# 5. 스크리닝 연산 및 실행
if st.button("🔍 조건에 맞는 승률 종목 정렬하기"):
    with st.spinner("한국 및 미국 주가 데이터를 분석하여 승률을 계산 중입니다..."):
        all_data = download_all_data(TICKERS, years)

        screener_results = []
        current_year = datetime.datetime.now().year

        # 각 종목별로 루프 돌며 승률 계산
        for name, ticker in TICKERS.items():
            # 국가 필터링 적용
            if market_filter == "미국 주식/ETF" and ".K" in ticker:
                continue
            if market_filter == "한국 주식/ETF" and ".K" not in ticker:
                continue

            yearly_returns = []

            # 과거 N개년 동안 반복
            for y in range(current_year - years, current_year):
                try:
                    # 과거 해당 연도의 시작일과 종료일 계산
                    start_p = datetime.date(y, target_month, target_day)
                    end_p = start_p + datetime.timedelta(days=holding_days)

                    start_str = start_p.strftime("%Y-%m-%d")
                    end_str = end_p.strftime("%Y-%m-%d")

                    # 해당 기간의 주가 데이터 추출
                    stock_series = all_data[ticker].dropna()
                    period_data = stock_series.loc[start_str:end_str]

                    if len(period_data) >= 2:
                        buy_price = period_data.iloc[0]
                        sell_price = period_data.iloc[-1]
                        ret = ((sell_price - buy_price) / buy_price) * 100
                        yearly_returns.append(ret)
                except Exception:
                    continue

            # 승률 및 평균 수익률 집계
            if yearly_returns:
                wins = sum(1 for r in yearly_returns if r > 0)
                win_rate = (wins / len(yearly_returns)) * 100
                avg_return = sum(yearly_returns) / len(yearly_returns)

                # 최적화된 종료 날짜 구하기
                end_month_day = start_p + datetime.timedelta(days=holding_days)
                end_date_str = f"{end_month_day.month}월 {end_month_day.day}일"

                screener_results.append(
                    {
                        "종목명": name,
                        "종목코드": ticker,
                        "매수일": f"{target_month}월 {target_day}일",
                        "매도일(예정)": end_date_str,
                        "승률 (%)": round(win_rate, 1),
                        "평균 수익률 (%)": round(avg_return, 2),
                        "백테스팅 기간": f"{wins}년 상승 / {len(yearly_returns)}년 기록",
                    }
                )

        # 결과 데이터프레임 시각화
        if screener_results:
            res_df = pd.DataFrame(screener_results)
            # 유저 필터 적용
            filtered_df = res_df[res_df["승률 (%)"] >= min_win_rate]
            # 승률 내

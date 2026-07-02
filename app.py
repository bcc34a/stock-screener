import datetime
import pandas as pd
import streamlit as st
import yfinance as yf

# 1. 웹사이트 레이아웃 설정
st.set_page_config(layout="wide", page_title="시즌별 최적화 스크리너")
st.title("📅 주식 계절성(Seasonality) 날짜 최적화 스크리너")

# 2. 사이드바에 필터 컨트롤러 배치
st.sidebar.header("🎛️ 필터 및 옵션 설정")

# 주요 추천 종목 딕셔너리 (한국 주식은 끝에 .KS, 미국은 그대로)
ticker_dict = {
    "애플 (AAPL)": "AAPL",
    "테슬라 (TSLA)": "TSLA",
    "엔비디아 (NVDA)": "NVDA",
    "마이크로소프트 (MSFT)": "MSFT",
    "삼성전자 (005930)": "005930.KS",
    "SK하이닉스 (000660)": "000660.KS",
    "현대차 (005380)": "005380.KS",
}

selected_preset = st.sidebar.selectbox("🔥 추천 주요 종목 선택", list(ticker_dict.keys()))
custom_ticker = st.sidebar.text_input(
    "✍️ 다른 종목 직접 입력 (예: AMZN, 035420.KS)", ""
)

# 입력값이 있으면 커스텀 종목, 없으면 선택한 추천 종목 사용
ticker = custom_ticker.strip() if custom_ticker else ticker_dict[selected_preset]

# 유저가 조절할 수 있는 최근 연도와 최소 승률 슬라이더
years = st.sidebar.slider(
    "⏳ 분석 기간 (최근 몇 년?)", min_value=3, max_value=15, value=10
)
min_win_rate = st.sidebar.slider(
    "🎯 최소 승률 필터 (%)", min_value=50, max_value=100, value=80
)

# 3. 1년 중 보름 단위로 쪼갠 24개의 시즌 윈도우 후보 생성 (최적화용)
windows = []
for month in range(1, 13):
    windows.append((f"{month:02d}-01", f"{month:02d}-15"))
    windows.append((f"{month:02d}-16", f"{month:02d}-28"))


# 4. 야후 파이낸스 데이터 실시간 다운로드 함수 (캐싱 처리로 속도 향상)
@st.cache_data(ttl=3600)
def fetch_stock_data(ticker_code, lookback_years):
    current_yr = datetime.datetime.now().year
    start_dt = f"{current_yr - lookback_years - 1}-01-01"
    try:
        df_stock = yf.download(ticker_code, start=start_dt, progress=False)
        if df_stock.empty:
            return None
        if isinstance(df_stock.columns, pd.MultiIndex):
            df_stock.columns = df_stock.columns.get_level_values(0)
        return df_stock[["Adj Close"]].dropna()
    except Exception:
        return None


# 5. 분석 시작 버튼
if st.button("🚀 계절성 최적화 날짜 분석 시작"):
    with st.spinner("야후 파이낸스에서 실시간 데이터를 가져와 백테스팅 중입니다..."):
        data = fetch_stock_data(ticker, years)

        if data is None or len(data) == 0:
            st.error(
                "종목 코드가 올바르지 않거나 데이터를 가져올 수 없습니다. (한국 주식은 뒤에 .KS 나 .KQ를 붙여보세요)"
            )
        else:
            results = []
            current_yr = datetime.datetime.now().year

            # 24개 날짜 구간을 돌며 지난 N개년 승률 계산
            for start_mmdd, end_mmdd in windows:
                yearly_returns = []
                for y in range(current_yr - years, current_yr):
                    try:
                        # 해당 연도의 시작일~종료일 추출
                        period_data = data.loc[f"{y}-{start_mmdd}":f"{y}-{end_mmdd}"]
                        if len(period_data) >= 2:
                            b_p = period_data["Adj Close"].iloc[0].item()
                            s_p = period_data["Adj Close"].iloc[-1].item()
                            ret = ((s_p - b_p) / b_p) * 100
                            yearly_returns.append(ret)
                    except Exception:
                        continue

                if yearly_returns:
                    wins = sum(1 for r in yearly_returns if r > 0)
                    win_rate = (wins / len(yearly_returns)) * 100
                    avg_ret = sum(yearly_returns) / len(yearly_returns)

                    results.append(
                        {
                            "시작일": f"{start_mmdd.split('-')[0]}월 {start_mmdd.split('-')[1]}일",
                            "종료일": f"{end_mmdd.split('-')[0]}월 {end_mmdd.split('-')[1]}일",
                            "승률 (%)": round(win_rate, 1),
                            "평균 수익률 (%)": round(avg_ret, 2),
                            "상승 기록": f"{wins}년 성공 / {len(yearly_returns)}년 중",
                        }
                    )

            # 결과 표 생성 및 필터링
            res_df = pd.DataFrame(results)
            if not res_df.empty:
                # 유저가 설정한 최소 승률 필터 적용
                filtered_res = res_df[res_df["승률 (%)"] >= min_win_rate]
                filtered_res = filtered_res.sort_values(
                    by="승률 (%)", ascending=False
                )

                st.success(
                    f"📊 **{ticker}** 종목의 최근 **{years}년**간 가장 돈을 잘 벌어다 준 최적의 날짜 리스트"
                )
                st.dataframe(
                    filtered_res,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "승률 (%)": st.column_config.NumberColumn(format="%.1f%%"),
                        "평균 수익률 (%)": st.column_config.NumberColumn(
                            format="%.2f%%"
                        ),
                    },
                )
            else:
                st.warning(
                    "설정하신 최소 승률 조건에 맞는 날짜 구간이 없습니다. 사이드바에서 승률 커트라인을 낮춰보세요!"
                )

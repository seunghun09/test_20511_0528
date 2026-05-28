import streamlit as st
import requests
import pandas as pd

# 1. 페이지 기본 설정
st.set_page_config(page_title="전 세계 축구장 지도", page_icon="⚽", layout="wide")

st.title("⚽ 전 세계 축구장 위치 시각화 대시보드")
st.write("원하는 국가를 선택하면 해당 국가에 있는 모든 축구장/구장 정보를 지도에 표시합니다.")

# 2. 사이드바 - 국가 선택 (ISO 국가 코드 목록)
st.sidebar.header("🗺️ 국가 검색 설정")
country_options = {
    "대한민국 (KR)": "KR",
    "영국 (GB)": "GB",
    "독일 (DE)": "DE",
    "스페인 (ES)": "ES",
    "브라질 (BR)": "BR",
    "프랑스 (FR)": "FR",
    "이탈리아 (IT)": "IT",
    "미국 (US)": "US",
    "일본 (JP)": "JP"
}
selected_country_label = st.sidebar.selectbox("국가를 선택하세요", list(country_options.keys()))
country_code = country_options[selected_country_label]

# 3. 오픈스트리트맵 API 데이터 호출 함수
@st.cache_data(show_spinner=False)  # 동일 데이터 반복 호출 시 캐싱하여 속도 향상
def get_stadium_data(code):
    overpass_url = "http://overpass-api.de/api/interpreter"
    
    # 경기장(stadium) 및 축구구장(pitch + sport=soccer) 검색 쿼리
    overpass_query = f"""
    [out:json][timeout:90];
    area["ISO3166-1"="{code}"]->.searchArea;
    (
      node["leisure"="stadium"]["sport"="soccer"](area.searchArea);
      way["leisure"="stadium"]["sport"="soccer"](area.searchArea);
      node["leisure"="pitch"]["sport"="soccer"](area.searchArea);
      way["leisure"="pitch"]["sport"="soccer"](area.searchArea);
    );
    out center;
    """
    
    response = requests.post(overpass_url, data={'data': overpass_query})
    if response.status_code != 200:
        return None
        
    data = response.json()
    stadiums = []
    
    for element in data.get('elements', []):
        tags = element.get('tags', {})
        name = tags.get('name', tags.get('name:en', '이름 없는 축구장'))
        
        # 스트림릿 지도(st.map)가 인식할 수 있도록 위도/경도 컬럼명을 정확히 lat, lon으로 지정
        lat = element.get('lat', element.get('center', {}).get('lat'))
        lon = element.get('lon', element.get('center', {}).get('lon'))
        
        if lat and lon:
            stadiums.append({
                '이름': name,
                'lat': float(lat),
                'lon': float(lon),
                '유형': "전문 경기장(Stadium)" if tags.get('leisure') == 'stadium' else "일반 구장(Pitch)"
            })
            
    return pd.DataFrame(stadiums)

# 4. 데이터 로드 및 시각화 실행
if st.sidebar.button("⚽ 축구장 데이터 불러오기", type="primary"):
    with st.spinner(f"{selected_country_label}의 축구장 데이터를 불러오는 중입니다... (몇 초 정도 걸릴 수 있습니다)"):
        df = get_stadium_data(country_code)
        
    if df is not None and not df.empty:
        # 상단 통계 지표
        st.success(f"성공적으로 데이터를 가져왔습니다!")
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric(label="총 검색된 축구 시설 수", value=f"{len(df):,} 개")
        with col2:
            st.metric(label="전문 경기장 수", value=f"{len(df[df['유형']=='전문 경기장(Stadium)']):,} 개")

        # 메인 시각화: 지도 (st.map은 데이터프레임에 lat, lon 컬럼이 있으면 자동으로 지도를 그려줍니다)
        st.subheader("📍 축구장 위치 지도")
        st.map(df)
        
        # 데이터 테이블
        st.subheader("📋 축구장 상세 목록")
        st.dataframe(df[['이름', '유형', 'lat', 'lon']], use_container_width=True)
        
    else:
        st.error("데이터를 가져오지 못했거나 해당 국가의 데이터가 없습니다.")
else:
    st.info("왼쪽 사이드바에서 국가를 선택한 뒤 **[축구장 데이터 불러오기]** 버튼을 눌러주세요.")
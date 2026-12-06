import streamlit as st

from src.hcm_dashboard import render as hcm
from src.la_dashboard import render as los_angeles

st.set_page_config(page_title='TrafficScope · Phân tích giao thông', page_icon='🚦', layout='wide')
st.markdown("""<style>
.block-container{max-width:1320px;padding-top:2.65rem;padding-bottom:3rem}
h1,h2,h3{letter-spacing:-.035em}
[data-testid="stMetric"]{border:1px solid #d7e5e5;border-top:3px solid #168778;border-radius:.7rem;padding:.85rem 1rem;background:white}
[data-testid="stMetricValue"]{color:#153e47;font-variant-numeric:tabular-nums}
[data-testid="stSidebar"]{border-right:1px solid #d7e5e5}
.city-banner{background:linear-gradient(112deg,#103944,#17665f);color:white;border-radius:16px;padding:1.4rem 1.75rem;margin-bottom:1rem}
.city-banner h1{color:white;font-size:clamp(1.65rem,3vw,2.6rem);padding:0 0 .3rem}
.city-banner p{color:#d7eeeb;font-size:.9rem;margin:0}
[data-testid="stRadio"] [role="radiogroup"]{gap:.5rem;flex-wrap:wrap}
[data-testid="stRadio"] [role="radiogroup"] label{padding:.32rem .75rem;border:1px solid #cfdddf;border-radius:8px}
[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked){background:#e1f3ee;border-color:#78aa9d}
</style>""", unsafe_allow_html=True)
st.sidebar.title('TrafficScope')
city = st.sidebar.selectbox('Bộ dữ liệu', ['TP. Hồ Chí Minh', 'Los Angeles'], key='city')
if city == 'TP. Hồ Chí Minh':
    hcm()
else:
    los_angeles()

import streamlit as st

from src.hcm_dashboard import render as hcm
from src.la_dashboard import render as los_angeles

st.set_page_config(page_title='TrafficScope · Phân tích giao thông', page_icon='🚦', layout='wide')
st.markdown("""<style>
.block-container{max-width:1490px;padding-top:3.5rem}
[data-testid="stAppViewContainer"],[data-testid="stApp"]{font-family:Arial,sans-serif}
h1,h2,h3{font-family:Arial,sans-serif;letter-spacing:normal;line-height:1.35}
.js-plotly-plot .main-svg text{font-family:Arial,sans-serif!important}
[data-testid="stMetric"]{padding:.55rem .8rem;border-left:1px solid #bcc8c2}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums;color:#35423c;font-size:1.45rem;font-weight:500}
.st-key-primary_metric [data-testid="stMetric"]{border-left:4px solid #24634e;background:#edf4ef}
.st-key-primary_metric [data-testid="stMetricValue"]{color:#164735;font-size:clamp(1.8rem,3vw,2.35rem);font-weight:700}
.st-key-primary_metric [data-testid="stMetricLabel"] p{font-weight:700;color:#24372d}
.st-key-warning_result strong{color:#803619}
[data-testid="stSidebar"]{border-right:1px solid #dbd9d0}
.city-banner{border-bottom:1px solid #c8c7bc;padding:.7rem 0 .8rem}
.city-banner h1{font-family:Arial,sans-serif;font-weight:600;font-size:clamp(1.7rem,3vw,2.25rem);line-height:1.35;padding:0;color:#202927}
.city-banner p{color:#505950;margin:.3rem 0 0}
[data-testid="stRadio"] [role="radiogroup"]{gap:1rem;flex-wrap:wrap}
[data-testid="stRadio"] label:has(input:checked){border-bottom:2px solid #27715e}
</style>""", unsafe_allow_html=True)
st.sidebar.title('TrafficScope')
city = st.sidebar.selectbox('Bộ dữ liệu', ['TP. Hồ Chí Minh', 'Los Angeles'], key='city')
if city == 'TP. Hồ Chí Minh':
    hcm()
else:
    los_angeles()

"""Explore historical traffic updates and out-of-sample forecasts in HCMC."""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

OUT = Path(__file__).resolve().parents[1] / 'outputs'
SOURCE = 'https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam'
TEAL = '#167d78'


@st.cache_data(max_entries=3)
def read_table(path, stamp):
    return pd.read_parquet(path)


def table(name):
    path = OUT / name
    return read_table(path, path.stat().st_mtime_ns)


def show_observations(data):
    months = data.local_time.dt.strftime('%Y-%m')
    left, right = st.columns([1, 2])
    month = left.selectbox('Tháng quan sát', sorted(months.unique(), reverse=True))
    period = data[months == month]
    streets = period.street_name.value_counts().index.tolist()
    street = right.selectbox('Tên đường', [None, *streets], format_func=lambda x: x or 'Tất cả các đường')
    selected = period if street is None else period[period.street_name == street]
    a, b, c = st.columns(3)
    a.metric('Tốc độ trung vị', f'{selected.velocity.median():.1f} km/h')
    b.metric('Đoạn đường có dữ liệu', f'{selected.segment_id.nunique():,}')
    c.metric('Lượt cập nhật', f'{len(selected):,}')
    st.caption('Mỗi lượt cập nhật có cùng trọng số. Các đoạn đường có tần suất ghi nhận khác nhau.')
    main, detail = st.columns([1.45, 1])
    with main:
        st.subheader('Tốc độ theo đoạn đường')
        points = selected.groupby('segment_id', as_index=False).agg(
            lat=('lat','first'), lon=('long','first'), road=('street_name','first'),
            speed=('velocity','median'), n=('velocity','size')).dropna(subset=['lat','lon'])
        if not points.empty:
            fig = px.scatter_map(points, lat='lat', lon='lon', color='speed', hover_name='road',
                                 hover_data={'lat':False,'lon':False,'segment_id':True,'n':True},
                                 labels={'speed':'km/h','n':'Lượt cập nhật','segment_id':'Đoạn'},
                                 color_continuous_scale=['#ae3736','#f3b65e','#178779'],
                                 center={'lat':points.lat.median(),'lon':points.lon.median()},
                                 zoom=10 if street is None else 12, map_style='carto-positron')
            fig.update_layout(height=380, margin=dict(l=0,r=0,t=0,b=0))
            st.plotly_chart(fig, width='stretch')
            st.caption('Mỗi điểm là trung điểm hai đầu đoạn đường. Màu biểu thị tốc độ trung vị.')
        else:
            st.info('Phạm vi này thiếu tọa độ để vẽ bản đồ.')
    with detail:
        st.subheader('Tốc độ theo giờ')
        hours = selected.groupby(selected.local_time.dt.hour).velocity.agg(['median','size']).reset_index()
        fig = px.bar(hours,x='local_time',y='median',hover_data=['size'],
                     labels={'local_time':'Giờ Việt Nam','median':'Trung vị (km/h)','size':'Lượt cập nhật'},
                     color_discrete_sequence=[TEAL])
        fig.update_xaxes(range=[-.5,23.5], dtick=3)
        fig.update_layout(height=380,margin=dict(l=0,r=8,t=12,b=0))
        st.plotly_chart(fig,width='stretch')
        st.caption('Giờ trống là giờ thiếu quan sát trong phạm vi đang xem.')
    with st.expander('Bảng quan sát và tải CSV'):
        rows = selected[['local_time','street_name','segment_id','velocity']].sort_values('local_time')
        rows.columns = ['Giờ Việt Nam','Tên đường','Mã đoạn','Tốc độ (km/h)']
        st.dataframe(rows.head(500), hide_index=True, width='stretch')
        st.download_button('Tải toàn bộ quan sát đã lọc',rows.to_csv(index=False).encode('utf-8-sig'),
                           f'giao-thong-tphcm-{month}.csv','text/csv')


def show_model(data):
    metrics_path = OUT / 'hcm_metrics.json'
    if not metrics_path.exists() or not (OUT / 'hcm_predictions.parquet').exists():
        st.info('Chạy scripts/train_hcm.py bằng Spark để xem kết quả đánh giá.')
        return
    metrics = json.loads(metrics_path.read_text(encoding='utf-8'))
    st.subheader('Dự báo tốc độ trong 15 phút kế tiếp')
    st.write('Mỗi mẫu gồm hai khung 15 phút liên tiếp trên cùng đoạn đường. Mục tiêu là tốc độ trung vị của khung thứ hai.')
    rf = metrics['test']['random_forest']
    base = metrics['test']['persistence']
    a,b,c = st.columns(3)
    a.metric('Sai số Random Forest', f"{rf['mae_kmh']:.2f} km/h")
    b.metric('Sai số khi giữ tốc độ cũ', f"{base['mae_kmh']:.2f} km/h")
    c.metric('Cặp quan sát kiểm tra', f"{metrics['test_rows']:,}")
    st.caption('MAE là độ lệch tuyệt đối trung bình trên toàn tập kiểm tra. Giá trị nhỏ hơn thể hiện dự báo sát quan sát hơn.')
    st.write(f"Tập kiểm tra từ {metrics['test_start'][:10]} đến {metrics['test_end'][:10]}. "
             f"Spark huấn luyện Random Forest trên {metrics['train_rows']:,} cặp quan sát trước giai đoạn này.")
    predictions = table('hcm_predictions.parquet')
    roads = data.drop_duplicates('segment_id').set_index('segment_id').street_name
    segment = st.selectbox('Đoạn đường trong tập kiểm tra',predictions.segment_id.value_counts().index.tolist(),
                           format_func=lambda x: f'{roads.get(x, "Chưa có tên")} · {x}')
    chosen = predictions[predictions.segment_id == segment].sort_values('forecast_time')
    values = chosen.rename(columns={'forecast_time':'Đầu khung dự báo','label':'Quan sát','prediction':'Random Forest',
                                     'speed':'Giữ tốc độ cũ'})
    fig = px.scatter(values,x='Đầu khung dự báo',y=['Quan sát','Random Forest','Giữ tốc độ cũ'],
                     labels={'value':'Tốc độ (km/h)','variable':'Chuỗi'},color_discrete_sequence=['#163e4d',TEAL,'#ce822e'])
    fig.update_traces(marker_size=8)
    fig.update_layout(height=360,legend_title_text='',legend_orientation='h',margin=dict(t=15,b=0))
    st.plotly_chart(fig,width='stretch')
    st.caption(f'{len(chosen):,} khung dự báo có quan sát đối chiếu trên đoạn đã chọn. Các khoảng thiếu dữ liệu được để trống.')



def show_los():
    st.subheader('Cảnh báo ùn tắc cho khung 30 phút kế tiếp')
    st.write('LOS (Level of Service) mô tả chất lượng giao thông theo sáu mức A–F. '
             'Đồ án quy ước E/F là nhóm cần cảnh báo. Mô hình dự báo nhóm của khung kế tiếp '
             'từ trạng thái đã ghi nhận của cùng đoạn đường.')
    metrics_path = OUT / 'los_metrics.json'
    if not metrics_path.is_file() or not (OUT / 'los_predictions.parquet').is_file():
        st.info('Thiếu kết quả LOS. Trong bản mã nguồn đầy đủ, chạy scripts/train_los.py bằng Spark rồi mở lại trang.')
        return

    metrics = json.loads(metrics_path.read_text(encoding='utf-8'))
    forecasts = table('los_predictions.parquet')
    rf = metrics['test']['random_forest']
    baseline = metrics['test']['persistence']
    n = metrics['test_rows']
    a, b, c = st.columns(3)
    a.metric('Khung kiểm tra', f'{n:,}')
    b.metric('Khung có LOS E/F', f"{rf['tp'] + rf['fn']:,} / {n:,}")
    c.metric('Cảnh báo đúng của mô hình', f"{rf['tp']:,} / {rf['tp'] + rf['fp']:,}")
    st.caption(f"Từ {metrics['test_start'][:10]} đến {metrics['test_end'][:10]} có {metrics['test_segments']} đoạn và "
               f"{metrics['test_days']} ngày đủ cặp quan sát trong tập kiểm tra. Các chỉ số phía trên dùng toàn tập.")

    st.markdown('#### Đối chiếu theo ngày')
    dates = forecasts.forecast_time.dt.date
    day = st.selectbox('Ngày bắt đầu khung đích', sorted(dates.unique()), key='los_day',
                       format_func=lambda value: value.strftime('%d/%m/%Y'))
    detail = forecasts.loc[dates == day].sort_values(['forecast_time', 'segment_id']).copy()
    group_names = {0: 'A–D', 1: 'E/F · cảnh báo'}
    detail['prediction'] = detail.prediction.map(group_names)
    detail['baseline'] = detail.baseline.map(group_names)
    display = detail[['street_name', 'segment_id', 'input_time', 'current_los', 'forecast_time',
                      'prediction', 'target_los', 'baseline']].copy()
    display.columns = ['Đường', 'Mã đoạn', 'Đầu khung trước', 'LOS trước', 'Đầu khung đích',
                       'Mô hình dự báo', 'LOS thực tế', 'Giữ LOS trước']
    st.dataframe(display, hide_index=True, width='stretch')
    st.caption('Hai mốc là giờ bắt đầu khung theo bảng nguồn và cách nhau đúng 30 phút. '
               'Đối chiếu cột dự báo với LOS thực tế để nhận ra cảnh báo đúng và trường hợp bỏ sót.')

    st.markdown('#### Hiệu quả trên toàn tập kiểm tra')
    comparisons = []
    for name, result in [('Random Forest', rf), ('Giữ LOS trước', baseline)]:
        comparisons.append({
            'Phương pháp': name, 'Precision': result['precision'], 'Recall': result['recall'],
            'F1': result['f1'], 'Balanced accuracy': result['balanced_accuracy'], 'Cảnh báo đúng': result['tp'],
            'Cảnh báo nhầm': result['fp'], 'Bỏ sót E/F': result['fn'], 'Đúng A–D': result['tn'],
        })
    st.dataframe(pd.DataFrame(comparisons).round(3), hide_index=True, width='stretch')
    st.caption(f"Huấn luyện trên {metrics['train_rows']:,} cặp ở giai đoạn trước. "
               "Precision là tỷ lệ cảnh báo đúng trong số lần phát cảnh báo. Recall là tỷ lệ khung E/F "
               "được phát hiện. F1 của E/F có thể cao khi E/F chiếm đa số. Balanced accuracy là trung bình tỷ lệ nhận diện đúng của hai nhóm A–D và E/F.")


def show_density():
    st.subheader('Mật độ phương tiện theo đoạn quan sát')
    counts_file = OUT / 'hcm_density.csv'
    source_file = OUT / 'hcm_density_source.json'
    if not counts_file.is_file() or not source_file.is_file():
        st.info('Chưa có kết quả đếm xe và thông tin hiệu chuẩn cho mục mật độ.')
        return
    counts = pd.read_csv(counts_file)
    source = json.loads(source_file.read_text(encoding='utf-8'))
    st.write(source['scope'])
    locations = counts.drop_duplicates('segment_id').set_index('segment_id').segment_name
    segment = st.selectbox('Đoạn quan sát', locations.index.tolist(),
                           format_func=locations.get, key='density_segment')
    samples = counts[counts.segment_id == segment].sort_values('frame_id').set_index('frame_id')
    frame = st.selectbox('Khung hình', samples.index.tolist(), key='density_frame')
    selected = samples.loc[frame]
    a, b, c = st.columns(3)
    a.metric('Xe ghi nhận trong đoạn', f'{int(selected.vehicle_count)} xe')
    b.metric('Chiều dài đoạn ước tính', f'{selected.length_m:.2f} m')
    c.metric('Mật độ ước tính', f'{selected.density_veh_km:.1f} xe/km')
    st.caption(f'{int(selected.vehicle_count)} xe × 1.000 / {selected.length_m:.2f} m. '
               'Mỗi lần đếm sử dụng một khung hình riêng.')
    comparison = counts[counts.frame_id == frame][
        ['segment_name','vehicle_count','length_m','density_veh_km']].copy()
    comparison.columns = ['Đoạn quan sát','Xe ghi nhận','Chiều dài (m)','Mật độ (xe/km)']
    st.dataframe(comparison.round(2), hide_index=True, width='stretch')
    st.caption(source['method'])
    st.write(source['limitations'])
    st.markdown(f"[Xem dữ liệu ảnh gốc]({source['dataset_url']}) · "
                f"[Đối chiếu khung hình dùng để đếm]({source['frame_url']})")
    st.download_button('Tải số đếm và mật độ của các đoạn', counts.to_csv(index=False).encode('utf-8-sig'),
                       'mat-do-doan-duong-tphcm.csv', 'text/csv')


def render():
    if not (OUT / 'hcm_observations.parquet').exists():
        st.info('Chạy python scripts/prepare_hcm.py để tải và chuẩn bị dữ liệu TP.HCM.')
        return
    data = table('hcm_observations.parquet')
    st.markdown(f'<header class="city-banner"><h1>Giao thông TP. Hồ Chí Minh</h1>'
                '<p>Quan sát tốc độ, cảnh báo LOS và mật độ theo đoạn đường</p></header>',
                unsafe_allow_html=True)
    page = st.radio('Góc nhìn', ['Quan sát','Dự báo 15 phút','Cảnh báo LOS 30 phút','Mật độ xe/km','Nguồn dữ liệu'],index=0,
                                horizontal=True,label_visibility='collapsed')
    if page == 'Dự báo 15 phút':
        show_model(data)
    elif page == 'Cảnh báo LOS 30 phút':
        show_los()
    elif page == 'Mật độ xe/km':
        show_density()
    elif page == 'Nguồn dữ liệu':
        st.subheader('Dữ liệu tốc độ theo đoạn đường')
        st.write(f'{len(data):,} lượt cập nhật trên {data.segment_id.nunique():,} đoạn đường. Mỗi bản ghi có mã đoạn, thời điểm cập nhật và tốc độ. Tên đường và tọa độ được ghép qua bảng đoạn đường và nút giao.')
        st.write('Nguồn ghi nhận không đều theo thời gian và khu vực. Vì vậy, tốc độ tổng hợp mô tả các lượt ghi nhận trong bộ lọc. Việc suy rộng cho toàn thành phố cần dữ liệu có độ phủ đại diện.')
        st.write('Tốc độ được đọc từ segment_status.csv và hiển thị theo giờ Việt Nam. Cảnh báo LOS sử dụng nhãn A–F trong train.csv và giữ nguyên ngày, khung giờ của bảng nguồn.')
        st.markdown(f'[Xem bộ dữ liệu gốc của Thành Nguyễn trên Kaggle]({SOURCE})')
    else:
        show_observations(data)


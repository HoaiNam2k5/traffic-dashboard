"""Dashboard reads real, completed pipeline outputs without starting Spark."""
import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pyarrow.dataset as ds
import streamlit as st


OUT = Path(__file__).resolve().parents[1] / 'outputs'

def render():
    st.title('Dự báo tốc độ tại Los Angeles')
    if not (OUT / 'SUCCESS.json').exists():
        st.warning('Chưa có kết quả xử lý hoàn chỉnh. Chạy scripts/run.ps1 rồi tải lại trang.')
        st.stop()

    @st.cache_data
    def read_metadata(stamp):
        return (json.loads((OUT/'metrics.json').read_text(encoding='utf-8')),
                json.loads((OUT/'quality.json').read_text(encoding='utf-8')),
                pd.read_csv(OUT/'sensor_summary.csv', dtype={'sensor_id': str}))

    stamp = (OUT/'SUCCESS.json').stat().st_mtime_ns
    metrics, quality, sensors = read_metadata(stamp)
    threshold = metrics['congestion_threshold_mph']
    test = metrics['test']['random_forest']
    baseline = metrics['test']['persistence']
    st.info(f'Phát lại dữ liệu lịch sử {quality["start"][:10]} đến {quality["end"][:10]}. '
            f'Ùn tắc quy ước: tốc độ < {threshold:g} mph ({threshold*1.609344:.1f} km/h). '
            'Đây là chỉ báo từ tốc độ, chưa có nhãn ùn tắc thực địa.')

    with st.sidebar:
        st.markdown('## Khám phá giao thông')
        region = st.selectbox('Khu vực', ['Tất cả'] + sorted(sensors.region.unique().tolist()))
        available = sensors if region == 'Tất cả' else sensors[sensors.region == region]
        sensor_id = st.selectbox('Cảm biến', available.sensor_id.sort_values().tolist())
        units = st.radio('Đơn vị tốc độ', ['km/h', 'mph'], horizontal=True)
        factor = 1.609344 if units == 'km/h' else 1.0
        st.divider()
        st.caption('HDFS lưu trữ · Spark xử lý và học máy · Dashboard đọc kết quả đã xuất')
        st.caption('Chạy trên một máy. Nhóm khu vực Bắc/Nam chia theo vĩ độ 34.08, phục vụ khám phá dữ liệu.')

    @st.cache_data(max_entries=12)
    def read_sensor(sensor, stamp):
        data = ds.dataset(OUT/'predictions', format='parquet').to_table(filter=ds.field('sensor_id') == sensor).to_pandas()
        data = data.sort_values('timestamp')
        data['forecast_time'] = pd.to_datetime(data.label_epoch, unit='s')
        return data

    data = read_sensor(sensor_id, stamp)
    if data.empty:
        st.warning('Cảm biến này không có mẫu test hợp lệ.')
        st.stop()
    with st.sidebar:
        days = sorted(data.forecast_time.dt.date.unique())
        selected_day = st.selectbox('Ngày trong tập kiểm tra', days, index=len(days)-1)
        st.caption('Thời gian giữ nguyên đồng hồ nguồn, không đổi sang giờ Việt Nam.')
    selected = data[data.forecast_time.dt.date == selected_day].copy()
    if selected.empty:
        st.warning('Ngày này không có quan sát hợp lệ.')
        st.stop()
    overview, geography, evaluation, provenance = st.tabs(['Diễn biến và dự đoán', 'Không gian và giờ cao điểm', 'Chất lượng mô hình', 'Dữ liệu và phương pháp'])
    with overview:
        st.subheader(f'Cảm biến {sensor_id} · {selected_day}')
        a,b,c,d = st.columns(4)
        a.metric('Tốc độ quan sát trung bình', f'{selected.label.mean()*factor:.1f} {units}', help='Tại thời điểm đích t+15 phút, trong ngày và cảm biến đã chọn.')
        with b.container(key='primary_metric'):
            st.metric('Tỷ lệ ùn tắc quy ước', f'{(selected.label < threshold).mean()*100:.1f}%', help='Tỷ lệ mẫu hợp lệ có tốc độ đích dưới ngưỡng.')
        c.metric('Sai số dự đoán MAE', f'{(selected.prediction-selected.label).abs().mean()*factor:.2f} {units}')
        d.metric('Quan sát hợp lệ', f'{len(selected):,}', help='Mỗi mẫu dự đoán dùng dữ liệu tại t và đánh giá bằng tốc độ quan sát tại t+15 phút.')
        fig = go.Figure()
        timeline = selected.set_index('forecast_time').asfreq('5min')

        for column, label, color, dash in [('label','Quan sát tại t+15','#193c55','solid'),('prediction','Random Forest','#13a99b','solid'),('speed','Baseline giữ tốc độ tại t','#a9b3c1','dot')]:
            fig.add_trace(go.Scatter(x=timeline.index,y=timeline[column]*factor,name=label,line={'color':color,'width':2.5,'dash':dash}))
        fig.add_hline(y=threshold*factor,line_dash='dash',line_color='#dd8452',annotation_text='Ngưỡng ùn tắc quy ước')
        fig.update_layout(height=400,margin={'l':10,'r':10,'t':20,'b':10},legend={'orientation':'h','y':1.15},
                          xaxis_title='Thời điểm được dự đoán t+15 phút',yaxis_title=f'Tốc độ ({units})',hovermode='x unified')
        st.plotly_chart(fig, width='stretch')
        slow = selected.nsmallest(1, 'prediction').iloc[0]
        st.write(f'Tốc độ dự đoán thấp nhất trong phạm vi đang xem là **{slow.prediction*factor:.1f} {units}**, '
                 f'tại **{slow.forecast_time:%H:%M}**. Các khoảng mất dữ liệu đã bị loại khỏi đánh giá.')
        table = selected[['timestamp','forecast_time','speed','label','prediction']].copy()
        speed_columns = ['speed', 'label', 'prediction']
        table[speed_columns] = table[speed_columns] * factor
        table.columns = ['Thời điểm đầu vào','Thời điểm dự đoán',f'Tốc độ tại t ({units})',
                         f'Quan sát t+15 ({units})',f'Dự đoán t+15 ({units})']
        with st.expander('Xem và tải quan sát'):
            st.dataframe(table,hide_index=True,width='stretch')
            st.download_button('Tải CSV của bộ lọc',table.to_csv(index=False).encode('utf-8-sig'),f'traffic-{sensor_id}-{selected_day}.csv','text/csv')
    with geography:
        st.subheader('Phân bố các cảm biến trong tập kiểm tra')
        st.caption('Bản đồ và xếp hạng dưới đây dùng toàn bộ thời gian test của khu vực đã chọn. Bộ lọc ngày và cảm biến chỉ áp dụng cho tab diễn biến.')
        points = available.copy()
        points['Tỷ lệ dưới ngưỡng (%)'] = points.congestion_rate*100
        fig = px.scatter_map(points,lat='latitude',lon='longitude',color='Tỷ lệ dưới ngưỡng (%)',
                             hover_name='sensor_id',hover_data=['region','n'],color_continuous_scale=['#16a394','#f4bf66','#cf5148'],
                             zoom=9,height=450,map_style='carto-positron')
        fig.update_layout(margin={'l':0,'r':0,'t':0,'b':0})
        st.plotly_chart(fig,width='stretch')
        left,right = st.columns(2)
        with left:
            profile = pd.read_csv(OUT/'hourly_profile.csv')
            heat = profile.pivot(index='dow',columns='hour',values='congestion_rate')*100
            fig = px.imshow(heat,labels={'x':'Giờ quan sát đích','y':'Ngày trong tuần (1=CN)','color':'Dưới ngưỡng %'},color_continuous_scale='YlOrRd',aspect='auto')
            fig.update_layout(title='Nhịp giao thông toàn mạng lưới',height=330)
            st.plotly_chart(fig,width='stretch')
        with right:
            top = points.nlargest(10,'congestion_rate').sort_values('congestion_rate')
            fig = px.bar(top,x='Tỷ lệ dưới ngưỡng (%)',y='sensor_id',orientation='h',color_discrete_sequence=['#193c55'])
            fig.update_layout(title='10 cảm biến thường có tốc độ thấp',yaxis_type='category',height=330)
            st.plotly_chart(fig,width='stretch')
    with evaluation:
        st.subheader('Đánh giá trên cùng tập kiểm tra theo thời gian')
        st.caption('Các kết quả trong tab này là kết quả toàn cục, không thay đổi theo bộ lọc cảm biến/ngày. Ngưỡng 30 mph được đặt trước thực nghiệm.')
        rows=[]
        for name, r in metrics['test'].items():
            rows.append({'Mô hình':name,'MAE (mph)':r['mae_mph'],'RMSE (mph)':r['rmse_mph'],
                         'Precision':r['precision'],'Recall':r['recall'],'F1':r['f1'],'Số mẫu':r['n']})
        st.dataframe(pd.DataFrame(rows).round(4),hide_index=True,width='stretch')
        delta=(baseline['mae_mph']-test['mae_mph'])/baseline['mae_mph']*100
        if delta >= 0:
            st.write(f'Random Forest giảm MAE **{delta:.2f}%** so với persistence trên tập test.')
        else:
            st.warning(f'Random Forest có MAE cao hơn baseline {-delta:.2f}%. Đây là kết quả thực nghiệm cần trình bày và phân tích trong báo cáo.')
        if test['f1'] < baseline['f1']:
            st.write(f'Với nhãn ùn tắc quy ước, **baseline có F1 tốt hơn** '
                     f'({baseline["f1"]:.3f} so với {test["f1"]:.3f}). '
                     'Random Forest ưu tiên dự báo tốc độ theo MAE; kết quả không chứng minh mô hình tốt hơn về mọi chỉ tiêu cảnh báo.')
        left,right=st.columns(2)
        with left:
            matrix=[[test['tn'],test['fp']],[test['fn'],test['tp']]]
            fig=px.imshow(matrix,x=['Dự đoán thông thoáng','Dự đoán ùn tắc'],y=['Thực tế thông thoáng','Thực tế ùn tắc'],text_auto=True,color_continuous_scale='Blues')
            fig.update_layout(title='Ma trận nhầm lẫn theo nhãn quy ước',height=350)
            st.plotly_chart(fig,width='stretch')
        with right:
            err=pd.read_csv(OUT/'errors_by_hour.csv').sort_values('hour')
            fig=px.line(err,x='hour',y=['mae_mph','baseline_mae_mph'],labels={'value':'MAE (mph)','hour':'Giờ đầu vào'},color_discrete_sequence=['#13a99b','#193c55'])
            fig.update_layout(title='Sai số theo giờ trên toàn mạng lưới',height=350)
            st.plotly_chart(fig,width='stretch')
        st.write(f'Huấn luyện trên **{metrics["train_sample_rows"]:,}** mẫu lấy riêng từ train. '
                 f'Chọn độ sâu **{metrics["selected_depth"]}** bằng MAE validation, sau đó đánh giá test một lần.')
        st.dataframe(pd.DataFrame(metrics['validation_candidates']).round(4),hide_index=True,width='stretch')
    with provenance:
        st.subheader('Dòng dữ liệu và phạm vi ứng dụng')
        st.code('METR-LA HDF5 → HDFS Bronze → Spark làm sạch → HDFS Silver\n→ Đặc trưng nhân quả → Spark MLlib → Kết quả Parquet → Dashboard',language=None)
        st.write(f'Dữ liệu gốc có **{quality["raw_rows"]:,}** phép đo từ **{quality["sensors"]}** cảm biến. '
                 f'Sau làm sạch còn **{quality["clean_rows"]:,}** phép đo. Thời gian chạy pipeline: **{metrics["duration_seconds"]:.0f} giây**.')
        st.write('Không nội suy từ tương lai. Loại tốc độ 0 do không thể phân biệt thiếu dữ liệu và xe dừng. '
                 'Chia train/validation/test theo thời gian 70/10/20 và loại nhãn vượt ranh giới. '
                 'Không suy diễn số xe hoặc mật độ từ dữ liệu chỉ có tốc độ.')
        st.write('Dữ liệu đường cao tốc Los Angeles trong quá khứ chưa phản ánh trực tiếp giao thông Việt Nam. '
                 'Bản đồ dùng nền trực tuyến; các biểu đồ và kết quả đã lưu có thể xem khi không có dữ liệu trực tiếp.')
        st.markdown('[Nguồn nghiên cứu và dữ liệu gốc](https://github.com/liyaguang/DCRNN) · '
                    '[Bản sao tệp dữ liệu đã tải](https://github.com/leilin-research/GCGRNN/tree/master/data/METR-LA_traffic_speed)')
        st.json({'quality':quality,'splits':metrics['splits'],'spark_version':metrics['spark_version'],'master':metrics['spark_master']},expanded=False)

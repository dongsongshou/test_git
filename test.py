import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import re
from fake_useragent import UserAgent
import json
from PIL import Image
from io import BytesIO
import base64
import csv
from geopy.geocoders import Nominatim
import folium
from streamlit_folium import folium_static
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import numpy as np
import os
from IPython.display import display, HTML
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 设置页面配置
st.set_page_config(page_title="Trip.com 酒店信息爬取器",
                   page_icon="🏨",
                   layout="wide",
                   initial_sidebar_state="expanded")

# Streamlit 页面标题和说明
st.title("Trip.com 酒店信息爬取器")
st.markdown('''
爬取 Trip.com 网站上的酒店信息，包括价格、位置、设施等详细数据。

**使用说明:**
1. 输入目标 URL 和爬取参数
2. 点击"开始爬取"按钮开始数据获取
3. 查看和分析爬取的酒店数据
4. 使用筛选功能和可视化工具进一步分析数据

**注意:** 请确保遵守相关网站的使用条款和机器人协议
''')

# 侧边栏设置
with st.sidebar:
    st.header("爬取参数设置")
    # URL 输入
    url = st.text_input("目标 URL",
                        value="https://sg.trip.com/hotels/list/searchresults?city=553&hotelid=60669314&locale=en_sg&curr=sgd&allianceid=30074&sid=4142015&ppcid=ckid-111034913874_adid-738469887826_akid-kwd-449218791828_adgid-174727070085&utm_source=google&utm_medium=cpc&utm_campaign=13273326147&gad_source=1&gad_campaignid=13273326147&gbraid=0AAAAABn2eFLR3g3cBzbx2eyqw2H5z9EG8&gclid=Cj0KCQjw_8rBBhCFARIsAJrc9yCXjEJk7tTnHby2KFWOzBe9x0bIAQsZ2TrReMo0kBbfllm7OEya1x4aApd1EALw_wcB")

    # 爬取设置
    max_pages = st.slider("最大爬取页数", 1, 20, 5)
    delay_between_requests = st.slider("请求间隔(秒)", 0.5, 5.0, 2.0, 0.5)
    timeout = st.slider("请求超时时间(秒)", 5, 30, 15)

    # 数据保存选项
    save_to_csv = st.checkbox("保存到 CSV 文件", value=True)
    save_to_json = st.checkbox("保存到 JSON 文件", value=False)

    # 执行按钮
    if st.button("开始爬取"):
        st.session_state.crawling = True

    if "crawling" not in st.session_state:
        st.session_state.crawling = False

    if "hotels_data" not in st.session_state:
        st.session_state.hotels_data = []

    if "crawling_progress" not in st.session_state:
        st.session_state.crawling_progress = 0

# 设置随机用户代理
ua = UserAgent()
headers = {
    'User-Agent': ua.random,
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1'
}

# 创建会话
session = requests.Session()
session.headers.update(headers)


# 爬取函数
def crawl_hotel_data(url, max_pages, delay_between_requests, timeout):
    """爬取酒店数据"""
    hotels = []
    page = 1

    # 检查现有进度
    if st.session_state.crawling_progress > 0:
        page = st.session_state.crawling_progress

    while page <= max_pages:
        # 构建分页 URL
        # 注意: Trip.com 的分页可能需要特殊处理，这里简化为简单添加页码参数
        # 实际应用中需要根据目标网站的分页机制调整
        page_url = f"{url}&page={page}"

        try:
            # 随机延迟和随机用户代理
            time.sleep(random.uniform(0.5, delay_between_requests))
            session.headers.update({'User-Agent': ua.random})

            # 显示爬取进度
            progress_text = f"正在爬取第 {page} 页，共 {max_pages} 页..."
            with st.spinner(progress_text):
                response = session.get(page_url, timeout=timeout)

                if response.status_code == 200:
                    # 使用 Selenium 解析动态加载的内容
                    options = webdriver.ChromeOptions()
                    options.add_argument('--headless')
                    options.add_argument('--disable-gpu')
                    options.add_argument('--no-sandbox')
                    options.add_argument('--disable-dev-shm-usage')

                    driver = webdriver.Chrome(options=options)
                    driver.get(page_url)

                    # 等待页面加载完成
                    try:
                        WebDriverWait(driver, 10).until(
                            EC.presence_of_element_located((By.CLASS_NAME, 'hotel-list'))
                        )
                    except TimeoutException:
                        st.error(f"页面加载超时: 第 {page} 页")
                        driver.quit()
                        break

                    # 获取页面源码
                    page_source = driver.page_source
                    driver.quit()

                    # 解析页面
                    soup = BeautifulSoup(page_source, 'html.parser')

                    # 查找酒店列表
                    hotel_list = soup.find_all('div', class_='hotel-list-item')

                    if not hotel_list:
                        st.warning(f"第 {page} 页未找到酒店数据，可能已到达最后一页")
                        break

                    # 提取酒店信息
                    for hotel in hotel_list:
                        hotel_data = {}

                        # 酒店名称
                        name = hotel.find('div', class_='hotel-name')
                        hotel_data['name'] = name.text.strip() if name else "未知名称"

                        # 酒店价格
                        price = hotel.find('span', class_='price')
                        hotel_data['price'] = float(
                            price.text.strip().replace('S$', '').replace(',', '')) if price else 0.0

                        # 酒店评分
                        rating = hotel.find('span', class_='score')
                        hotel_data['rating'] = float(rating.text.strip()) if rating else 0.0

                        # 酒店评论数
                        review_count = hotel.find('span', class_='review-count')
                        hotel_data['review_count'] = int(
                            review_count.text.strip().replace('(', '').replace(')', '').replace('reviews', '').replace(
                                'review', '').strip()) if review_count else 0

                        # 酒店位置
                        location = hotel.find('p', class_='location')
                        hotel_data['location'] = location.text.strip() if location else "未知位置"

                        # 酒店设施
                        amenities = hotel.find_all('span', class_='amenity')
                        hotel_data['amenities'] = [a.text.strip() for a in amenities] if amenities else []

                        # 酒店图片
                        image = hotel.find('img', class_='hotel-image')
                        hotel_data['image_url'] = image['src'] if image and 'src' in image.attrs else None

                        # 酒店详情链接
                        detail_link = hotel.find('a', class_='detail-link')
                        hotel_data['detail_url'] = detail_link[
                            'href'] if detail_link and 'href' in detail_link.attrs else None

                        # 添加到结果列表
                        hotels.append(hotel_data)

                    # 更新进度
                    st.session_state.crawling_progress = page
                    st.session_state.hotels_data = hotels

                    # 显示进度条
                    progress_bar = st.progress(page / max_pages)

                    page += 1
                else:
                    st.error(f"请求失败，状态码: {response.status_code}")
                    break
        except Exception as e:
            st.error(f"爬取错误: {str(e)}")
            break

    # 爬取完成
    st.session_state.crawling = False
    st.success(f"爬取完成，共获取 {len(hotels)} 家酒店信息")
    return hotels


# 如果用户点击了爬取按钮
if st.session_state.crawling:
    hotels_data = crawl_hotel_data(url, max_pages, delay_between_requests, timeout)
else:
    hotels_data = st.session_state.hotels_data if hasattr(st.session_state, 'hotels_data') else []

# 数据展示
if hotels_data:
    st.markdown('## 爬取结果')

    # 显示概览
    col1, col2, col3 = st.columns(3)
    col1.metric("酒店总数", len(hotels_data))
    if len(hotels_data) > 0:
        avg_price = sum(hotel['price'] for hotel in hotels_data) / len(hotels_data)
        avg_rating = sum(hotel['rating'] for hotel in hotels_data) / len(hotels_data)
        col2.metric("平均价格(S$)", f"{avg_price:.2f}")
        col3.metric("平均评分", f"{avg_rating:.1f}")

    # 筛选器
    st.markdown('### 数据筛选')
    min_price = st.slider("最低价格", 0, int(max(hotel['price'] for hotel in hotels_data)), 0)
    max_price = st.slider("最高价格", 0, int(max(hotel['price'] for hotel in hotels_data)),
                          int(max(hotel['price'] for hotel in hotels_data)))
    min_rating = st.slider("最低评分", 0.0, 10.0, 0.0, 0.5)

    # 可多选的设施
    all_amenities = list(set(amenity for hotel in hotels_data for amenity in hotel['amenities']))
    selected_amenities = st.multiselect("选择设施", all_amenities, [])

    # 应用筛选
    filtered_hotels = [
        hotel for hotel in hotels_data
        if (min_price <= hotel['price'] <= max_price) and
           (hotel['rating'] >= min_rating) and
           (all(amenity in hotel['amenities'] for amenity in selected_amenities))
    ]

    # 显示筛选结果
    st.markdown(f'### 筛选后结果 ({len(filtered_hotels)})')

    # 酒店展示方式选择
    display_format = st.radio("选择展示方式", ["表格", "卡片", "地图"])

    if display_format == "表格":
        # 转换为 DataFrame
        df = pd.DataFrame(filtered_hotels)
        # 显示表格
        st.dataframe(df)

        # 下载选项
        if save_to_csv:
            csv_data = df.to_csv(index=False)
            b64 = base64.b64encode(csv_data.encode()).decode()
            href = f'<a href="data:file/csv;base64,{b64}" download="hotels_data.csv">下载 CSV 文件</a>'
            st.markdown(href, unsafe_allow_html=True)

        if save_to_json:
            json_data = df.to_json(orient='records')
            b64 = base64.b64encode(json_data.encode()).decode()
            href = f'<a href="data:file/json;base64,{b64}" download="hotels_data.json">下载 JSON 文件</a>'
            st.markdown(href, unsafe_allow_html=True)

    elif display_format == "卡片":
        # 卡片式展示
        for hotel in filtered_hotels:
            col1, col2 = st.columns([2, 4])
            with col1:
                if hotel['image_url']:
                    try:
                        response = requests.get(hotel['image_url'])
                        image = Image.open(BytesIO(response.content))
                        st.image(image, use_column_width=True)
                    except:
                        st.write("无法加载图片")
                else:
                    st.write("无图片")
            with col2:
                st.subheader(hotel['name'])
                st.markdown(f"**价格:** S$ {hotel['price']:.2f}")
                st.markdown(f"**评分:** {hotel['rating']:.1f} ({hotel['review_count']} 条评论)")
                st.markdown(f"**位置:** {hotel['location']}")
                st.markdown("**设施:** " + ", ".join(hotel['amenities']))
                if hotel['detail_url']:
                    st.markdown(f"[查看详情]({hotel['detail_url']})")

    elif display_format == "地图":
        # 地图可视化
        if not hasattr(st.session_state, 'geolocator'):
            st.session_state.geolocator = Nominatim(user_agent="hotel_map")

        hotel_locations = []
        for hotel in filtered_hotels:
            try:
                location = st.session_state.geolocator.geocode(hotel['location'])
                if location:
                    hotel_locations.append({
                        'name': hotel['name'],
                        'lat': location.latitude,
                        'lon': location.longitude,
                        'price': hotel['price'],
                        'rating': hotel['rating']
                    })
            except:
                continue

        if hotel_locations:
            # 创建地图
            m = folium.Map(location=[sum(loc['lat'] for loc in hotel_locations) / len(hotel_locations),
                                     sum(loc['lon'] for loc in hotel_locations) / len(hotel_locations)],
                           zoom_start=12)

            # 添加标记
            for loc in hotel_locations:
                folium.Marker(
                    location=[loc['lat'], loc['lon']],
                    popup=f"{loc['name']}<br>价格: S$ {loc['price']:.2f}<br>评分: {loc['rating']:.1f}",
                    icon=folium.Icon(color="blue", icon="hotel")
                ).add_to(m)

            folium_static(m)
        else:
            st.warning("无法获取酒店位置数据")

    # 数据可视化
    st.markdown('### 数据可视化')

    # 价格分布
    fig = px.histogram([hotel['price'] for hotel in filtered_hotels], nbins=20, title="酒店价格分布")
    fig.update_xaxes(title_text="价格 (S$)")
    fig.update_yaxes(title_text="酒店数量")
    st.plotly_chart(fig)

    # 评分分布
    fig = px.histogram([hotel['rating'] for hotel in filtered_hotels], nbins=10, title="酒店评分分布")
    fig.update_xaxes(title_text="评分")
    fig.update_yaxes(title_text="酒店数量")
    st.plotly_chart(fig)

    # 价格与评分关系
    fig = px.scatter(
        x=[hotel['price'] for hotel in filtered_hotels],
        y=[hotel['rating'] for hotel in filtered_hotels],
        title="价格与评分关系",
        labels={'x': '价格 (S$)', 'y': '评分'}
    )
    st.plotly_chart(fig)

    # 设施统计
    amenities_counts = {}
    for hotel in filtered_hotels:
        for amenity in hotel['amenities']:
            if amenity in amenities_counts:
                amenities_counts[amenity] += 1
            else:
                amenities_counts[amenity] = 1

    if amenities_counts:
        amenities_df = pd.DataFrame.from_dict(amenities_counts, orient='index', columns=['count'])
        amenities_df = amenities_df.sort_values('count', ascending=False)

        fig = px.bar(amenities_df, x=amenities_df.index, y='count', title="酒店设施分布")
        fig.update_xaxes(title_text="设施")
        fig.update_yaxes(title_text="酒店数量")
        st.plotly_chart(fig)

    # 添加更多可视化选项
    st.markdown('### 自定义可视化')
    visualization_type = st.selectbox("选择可视化类型", ["价格变化趋势", "地区分布", "设施对比"])

    if visualization_type == "价格变化趋势":
        # 创建日期范围
        date_range = pd.date_range(start='2023-01-01', end=datetime.now().strftime('%Y-%m-%d'), periods=12)

        # 模拟价格变化数据
        price_trends = []
        for date in date_range:
            for hotel in filtered_hotels[:5]:  # 只取前5家酒店
                # 模拟价格波动
                base_price = hotel['price']
                fluctuation = np.random.normal(0, base_price * 0.1)
                price_trends.append({
                    'date': date,
                    'hotel': hotel['name'],
                    'price': max(base_price + fluctuation, 0)
                })

        # 创建时间序列图表
        df_trends = pd.DataFrame(price_trends)
        fig = px.line(df_trends, x='date', y='price', color='hotel', title="酒店价格变化趋势")
        fig.update_xaxes(title_text="日期")
        fig.update_yaxes(title_text="价格 (S$)")
        st.plotly_chart(fig)

    elif visualization_type == "地区分布":
        # 使用地理编码将位置转换为坐标
        if not hasattr(st.session_state, 'geolocator'):
            st.session_state.geolocator = Nominatim(user_agent="hotel_map")

        location_coords = {}
        for hotel in filtered_hotels:
            try:
                if hotel['location'] not in location_coords:
                    location = st.session_state.geolocator.geocode(hotel['location'])
                    if location:
                        location_coords[hotel['location']] = {
                            'lat': location.latitude,
                            'lon': location.longitude
                        }
            except:
                continue

        # 创建地图
        if location_coords:
            m = folium.Map(location=[
                sum(loc['lat'] for loc in location_coords.values()) / len(location_coords),
                sum(loc['lon'] for loc in location_coords.values()) / len(location_coords)
            ], zoom_start=11)

            # 添加标记
            for location, coords in location_coords.items():
                hotels_in_location = [h for h in filtered_hotels if h['location'] == location]
                avg_price = sum(h['price'] for h in hotels_in_location) / len(
                    hotels_in_location) if hotels_in_location else 0
                hotel_count = len(hotels_in_location)

                popup_content = f"{location}<br>酒店数量: {hotel_count}<br>平均价格: S$ {avg_price:.2f}"

                folium.Marker(
                    location=[coords['lat'], coords['lon']],
                    popup=popup_content,
                    icon=folium.Icon(color="green", icon="map-marker")
                ).add_to(m)

            folium_static(m)
        else:
            st.warning("无法获取位置数据")

    elif visualization_type == "设施对比":
        # 创建设施对比图表
        if amenities_counts:
            top_amenities = dict(sorted(amenities_counts.items(), key=lambda item: item[1], reverse=True)[:10])

            # 创建水平条形图
            fig = go.Figure(go.Bar(
                x=list(top_amenities.values()),
                y=list(top_amenities.keys()),
                orientation='h',
                marker=dict(color='orange')
            ))

            fig.update_layout(
                title="最受欢迎的酒店设施",
                xaxis_title="酒店数量",
                yaxis_title="设施"
            )
            st.plotly_chart(fig)

    # 数据分析洞察
    st.markdown('### 数据洞察')
    if len(filtered_hotels) > 0:
        # 最贵酒店
        most_expensive = max(filtered_hotels, key=lambda x: x['price'])
        st.markdown(f"**最贵酒店:** {most_expensive['name']} (S$ {most_expensive['price']:.2f})")

        # 最便宜酒店
        cheapest = min(filtered_hotels, key=lambda x: x['price'])
        st.markdown(f"**最便宜酒店:** {cheapest['name']} (S$ {cheapest['price']:.2f})")

        # 评分最高酒店
        highest_rated = max(filtered_hotels, key=lambda x: x['rating'])
        st.markdown(f"**评分最高酒店:** {highest_rated['name']} ({highest_rated['rating']:.1f} 分)")

        # 评论最多酒店
        most_reviewed = max(filtered_hotels, key=lambda x: x['review_count'])
        st.markdown(f"**评论最多酒店:** {most_reviewed['name']} ({most_reviewed['review_count']} 条评论)")

else:
    if not st.session_state.crawling:
        st.info("尚未开始爬取数据，请点击'开始爬取'按钮")
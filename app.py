"""
物业智析 - 工单数据分析与报修预测系统（稳定版）
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
from datetime import datetime

# 页面配置
st.set_page_config(
    page_title="物业智析 - 专业版",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .kpi-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 1rem;
        text-align: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .insight-box {
        background-color: #e8f4f8;
        border-left: 4px solid #00b4d8;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# 标题
st.markdown('<div class="main-header"><h1>🏢 物业智析 · 专业版</h1><p>工单数据分析与智能预测系统</p></div>', unsafe_allow_html=True)
st.markdown("---")

# ==================== 侧边栏 ====================
with st.sidebar:
    st.markdown("### ⚙️ 控制面板")
    
    uploaded_file = st.file_uploader(
        "📂 上传工单数据",
        type=["xlsx", "csv"],
        help="支持格式：.xlsx, .csv"
    )
    
    st.markdown("---")
    
    st.markdown("### 📊 分析设置")
    show_outliers = st.checkbox("显示异常值检测", value=True)
    
    st.markdown("---")
    st.caption("💡 提示：上传包含【报修类型、楼栋、报修时间、维修耗时】的Excel文件")

# ==================== 数据加载函数 ====================
def safe_get_mode(series):
    """安全获取众数"""
    if series.empty:
        return "暂无数据"
    mode_result = series.mode()
    if len(mode_result) > 0:
        return mode_result.iloc[0]
    return "暂无数据"

# ==================== 主界面 ====================

if uploaded_file is not None:
    try:
        # 读取数据
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
        
        # 标准化列名
        column_mapping = {
            '故障类型': '报修类型', '类型': '报修类型', 'category': '报修类型',
            '楼宇': '楼栋', 'building': '楼栋',
            '时间': '报修时间', 'date': '报修时间',
            '耗时': '维修耗时', 'duration': '维修耗时', '维修时长': '维修耗时'
        }
        df = df.rename(columns=column_mapping)
        
        # 检查必要列
        required_cols = ['报修类型', '楼栋', '报修时间']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            st.error(f"❌ 缺少必要列：{missing_cols}")
            st.info("请确保Excel包含以下列：报修类型、楼栋、报修时间")
            st.stop()
        
        # 数据预处理
        df['报修时间'] = pd.to_datetime(df['报修时间'], errors='coerce')
        df = df.dropna(subset=['报修时间'])
        
        if '维修耗时' in df.columns:
            df['维修耗时'] = pd.to_numeric(df['维修耗时'], errors='coerce')
        
        # 添加辅助列
        df['年月'] = df['报修时间'].dt.to_period('M').astype(str)
        df['星期'] = df['报修时间'].dt.dayofweek
        weekday_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        df['星期名称'] = df['星期'].apply(lambda x: weekday_names[x] if 0 <= x < 7 else '未知')
        df['日期'] = df['报修时间'].dt.date
        
        st.success(f"✅ 数据加载成功！共 {len(df)} 条工单")
        st.info(f"📅 时间范围：{df['报修时间'].min().date()} 至 {df['报修时间'].max().date()}")
        
        # ==================== KPI卡片 ====================
        st.markdown("### 📈 核心指标看板")
        
        col1, col2, col3, col4, col5 = st.columns(5)
        
        total_orders = len(df)
        avg_duration = df['维修耗时'].mean() if '维修耗时' in df else 0
        top_type = safe_get_mode(df['报修类型'])
        top_building = safe_get_mode(df['楼栋'])
        
        # 计算环比
        mom_change = 0
        months_sorted = sorted(df['年月'].unique())
        if len(months_sorted) >= 2:
            current_month = df[df['年月'] == months_sorted[-1]]
            prev_month = df[df['年月'] == months_sorted[-2]]
            if len(prev_month) > 0:
                mom_change = (len(current_month) - len(prev_month)) / len(prev_month) * 100
        
        with col1:
            st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
            st.metric("📋 总工单数", f"{total_orders:,}", delta=f"{mom_change:.1f}%" if mom_change != 0 else None)
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col2:
            st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
            st.metric("⏱️ 平均维修耗时", f"{avg_duration:.1f} 小时" if avg_duration > 0 else "暂无数据")
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col3:
            st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
            st.metric("🔧 最高频故障", str(top_type))
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col4:
            st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
            st.metric("🏢 问题最多楼栋", str(top_building))
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col5:
            st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
            days_span = (df['报修时间'].max() - df['报修时间'].min()).days
            st.metric("📅 数据跨度", f"{days_span} 天")
            st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown("---")
        
        # ==================== 数据筛选 ====================
        st.markdown("### 🔍 数据筛选")
        
        col_f1, col_f2 = st.columns(2)
        
        df_filtered = df.copy()
        
        with col_f1:
            type_options = df['报修类型'].unique().tolist()
            selected_types = st.multiselect("报修类型", options=type_options, default=type_options)
            if selected_types:
                df_filtered = df_filtered[df_filtered['报修类型'].isin(selected_types)]
        
        with col_f2:
            building_options = df['楼栋'].unique().tolist()
            selected_buildings = st.multiselect("楼栋", options=building_options, default=building_options)
            if selected_buildings:
                df_filtered = df_filtered[df_filtered['楼栋'].isin(selected_buildings)]
        
        st.caption(f"当前显示：{len(df_filtered)} 条工单")
        
        # ==================== 可视化 ====================
        st.markdown("---")
        st.markdown("### 📊 可视化分析")
        
        if df_filtered.empty:
            st.warning("⚠️ 当前筛选条件下无数据，请调整筛选条件")
        else:
            # 第一行：饼图 + 柱状图
            col_ch1, col_ch2 = st.columns(2)
            
            with col_ch1:
                st.markdown("#### 🥧 工单类型分布")
                type_counts = df_filtered['报修类型'].value_counts()
                if not type_counts.empty:
                    fig_pie = px.pie(
                        values=type_counts.values, 
                        names=type_counts.index,
                        title=f'总工单：{len(df_filtered)} 条',
                        hole=0.3
                    )
                    fig_pie.update_traces(textposition='inside', textinfo='percent+label')
                    st.plotly_chart(fig_pie, use_container_width=True)
                else:
                    st.info("暂无数据")
            
            with col_ch2:
                st.markdown("#### 📊 楼栋工单排行")
                building_counts = df_filtered['楼栋'].value_counts().head(10)
                if not building_counts.empty:
                    fig_bar = px.bar(
                        x=building_counts.values, 
                        y=building_counts.index,
                        orientation='h',
                        title='报修数量 Top 10',
                        labels={'x': '报修数量', 'y': '楼栋'},
                        color=building_counts.values,
                        color_continuous_scale='Blues'
                    )
                    st.plotly_chart(fig_bar, use_container_width=True)
                else:
                    st.info("暂无数据")
            
            # 第二行：趋势图 + 星期分布
            col_ch3, col_ch4 = st.columns(2)
            
            with col_ch3:
                st.markdown("#### 📈 工单趋势")
                daily_counts = df_filtered.groupby('日期').size().reset_index()
                daily_counts.columns = ['日期', '数量']
                daily_counts = daily_counts.sort_values('日期')
                if len(daily_counts) >= 2:
                    fig_trend = px.line(
                        daily_counts, 
                        x='日期', 
                        y='数量',
                        title='每日工单数量变化',
                        labels={'数量': '工单数', '日期': '日期'},
                        markers=True
                    )
                    fig_trend.update_traces(line=dict(width=2, color='#667eea'), marker=dict(size=4))
                    st.plotly_chart(fig_trend, use_container_width=True)
                else:
                    st.info("需要至少2天数据")
            
            with col_ch4:
                st.markdown("#### 📅 星期分布")
                weekday_counts = df_filtered['星期名称'].value_counts()
                weekday_order = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
                weekday_counts = weekday_counts.reindex([w for w in weekday_order if w in weekday_counts.index])
                if not weekday_counts.empty:
                    fig_week = px.bar(
                        x=weekday_counts.index, 
                        y=weekday_counts.values,
                        title='各星期工单量',
                        labels={'x': '星期', 'y': '工单数量'},
                        color=weekday_counts.values,
                        color_continuous_scale='Reds'
                    )
                    st.plotly_chart(fig_week, use_container_width=True)
                else:
                    st.info("暂无数据")
            
            # 维修耗时分析
            if '维修耗时' in df_filtered.columns and df_filtered['维修耗时'].notna().any():
                st.markdown("#### ⏱️ 维修耗时分析")
                col_time1, col_time2 = st.columns(2)
                
                with col_time1:
                    if df_filtered['报修类型'].nunique() >= 2:
                        fig_box = px.box(
                            df_filtered, 
                            x='报修类型', 
                            y='维修耗时',
                            title='各类故障维修耗时分布',
                            color='报修类型'
                        )
                        st.plotly_chart(fig_box, use_container_width=True)
                    else:
                        st.info("需要至少2种故障类型")
                
                with col_time2:
                    time_stats = df_filtered.groupby('报修类型')['维修耗时'].mean().sort_values(ascending=False).head(5)
                    if not time_stats.empty:
                        fig_slow = px.bar(
                            x=time_stats.values,
                            y=time_stats.index,
                            orientation='h',
                            title='平均耗时最长的故障',
                            labels={'x': '平均耗时(小时)', 'y': '故障类型'},
                            color=time_stats.values,
                            color_continuous_scale='Oranges'
                        )
                        st.plotly_chart(fig_slow, use_container_width=True)
                    else:
                        st.info("暂无数据")
            
            # 异常值检测
            if show_outliers and '维修耗时' in df_filtered.columns:
                st.markdown("#### 🚨 异常值检测")
                Q1 = df_filtered['维修耗时'].quantile(0.25)
                Q3 = df_filtered['维修耗时'].quantile(0.75)
                IQR = Q3 - Q1
                outliers = df_filtered[(df_filtered['维修耗时'] < Q1 - 1.5*IQR) | (df_filtered['维修耗时'] > Q3 + 1.5*IQR)]
                
                if len(outliers) > 0:
                    st.warning(f"⚠️ 发现 {len(outliers)} 条异常工单（维修耗时异常）")
                    with st.expander("查看异常工单"):
                        st.dataframe(outliers[['报修类型', '楼栋', '报修时间', '维修耗时']].head(10))
                else:
                    st.success("✅ 未发现明显异常值")
            
            # 月度统计
            st.markdown("#### 📊 月度统计")
            monthly_stats = df_filtered.groupby('年月').size().reset_index()
            monthly_stats.columns = ['月份', '工单数']
            if not monthly_stats.empty:
                st.dataframe(monthly_stats, use_container_width=True)
            
            # 简单报告
            st.markdown("---")
            st.markdown("### 📋 分析报告")
            
            total = len(df_filtered)
            top_type_val = safe_get_mode(df_filtered['报修类型'])
            top_building_val = safe_get_mode(df_filtered['楼栋'])
            avg_time = df_filtered['维修耗时'].mean() if '维修耗时' in df_filtered else 0
            
            report = f"""
            📋 **物业工单分析报告**
            
            **一、总体概况**
            本周期共收到工单 **{total}** 条，平均维修耗时 **{avg_time:.1f}** 小时。
            
            **二、问题焦点**
            - 🔧 主要故障类型：**{top_type_val}**
            - 🏢 问题集中楼栋：**{top_building_val}**
            
            **三、改进建议**
            1. 建议对 {top_building_val} 进行专项排查
            2. {top_type_val} 类故障建议储备备件
            3. 建立预防性巡检机制，降低突发故障
            """
            
            st.markdown(report)
            
    except Exception as e:
        st.error(f"数据读取失败：{str(e)}")
        import traceback
        st.code(traceback.format_exc())

else:
    # 未上传文件
    st.info("👈 请先在左侧上传工单数据文件")
    
    with st.expander("📖 查看数据格式示例"):
        sample_data = pd.DataFrame({
            '报修类型': ['水电', '电梯', '门禁', '保洁', '水电', '电梯'],
            '楼栋': ['A栋', 'B栋', 'A栋', 'C栋', 'A栋', 'B栋'],
            '报修时间': ['2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04', '2024-02-01', '2024-02-02'],
            '维修耗时': [2, 4, 1, 0.5, 3, 5]
        })
        st.dataframe(sample_data)

# 页脚
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: gray;'>🏢 物业智析 · 专业版</div>",
    unsafe_allow_html=True
)
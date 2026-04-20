"""
app.py - Northwind 电商销售分析系统

使用 Streamlit 渲染网页界面，Plotly 绑定交互式图表，
MySQL 数据库提供数据，支持 5 大分析模块。
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from db import query


# =============================================================================
# 页面初始化
# =============================================================================
st.set_page_config(page_title="Northwind 销售分析", layout="wide")
st.title("Northwind 电商销售分析系统")

# 创建 5 个标签页，分别对应不同的分析模块
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "销售概览", "客户分析", "商品分析", "员工绩效", "高级查询"
])


# =============================================================================
# Tab1 - 销售概览
# =============================================================================
with tab1:
    # ----- KPI 卡片 -----
    # 查询月度汇总数据：月份、订单数、客户数、销售额
    monthly = query("""
        SELECT
            DATE_FORMAT(o.OrderDate, '%Y-%m') AS month,
            ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS sales,
            COUNT(DISTINCT o.OrderID) AS order_cnt,
            COUNT(DISTINCT o.CustomerID) AS customer_cnt
        FROM Orders o
        JOIN OrderDetails od ON o.OrderID = od.OrderID
        GROUP BY DATE_FORMAT(o.OrderDate, '%Y-%m')
        ORDER BY month
    """)

    # 把总销售额、总订单数、月均销售额、数据跨度渲染为 4 个大数字 KPI 卡片
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("总销售额", f"¥{monthly['sales'].sum():,.0f}")
    col2.metric("总订单数", f"{monthly['order_cnt'].sum():,}")
    col3.metric("月均销售额", f"¥{monthly['sales'].mean():,.0f}")
    col4.metric("数据时间跨度", f"{len(monthly)} 个月")

    # ----- 月度销售趋势折线图 -----
    fig_line = px.line(
        monthly,
        x='month',
        y='sales',
        title='月度销售趋势',
        markers=True
    )
    fig_line.update_layout(hovermode="x unified")
    st.plotly_chart(fig_line, use_container_width=True)

    with st.expander("查看月度明细数据"):
        st.dataframe(monthly)
        st.code("""
SELECT
    DATE_FORMAT(o.OrderDate, '%Y-%m') AS month,
    ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS sales,
    COUNT(DISTINCT o.OrderID) AS order_cnt,
    COUNT(DISTINCT o.CustomerID) AS customer_cnt
FROM Orders o
JOIN OrderDetails od ON o.OrderID = od.OrderID
GROUP BY DATE_FORMAT(o.OrderDate, '%Y-%m')
ORDER BY month
        """, language="sql")

    # ----- 月环比增长率 -----
    # LAG 窗口函数：取上个月销售额，两个月相减算增长率
    growth = query("""
        SELECT
            month,
            sales,
            prev_sales,
            ROUND((sales - prev_sales) / prev_sales * 100, 2) AS growth
        FROM (
            SELECT
                DATE_FORMAT(o.OrderDate, '%Y-%m') AS month,
                ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS sales,
                LAG(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 1)
                    OVER (ORDER BY DATE_FORMAT(o.OrderDate, '%Y-%m')) AS prev_sales
            FROM Orders o
            JOIN OrderDetails od ON o.OrderID = od.OrderID
            GROUP BY DATE_FORMAT(o.OrderDate, '%Y-%m')
        ) t
        ORDER BY month
    """)

    fig_bar = px.bar(
        growth,
        x='month',
        y='growth',
        title='月环比增长率 (%)',
        color=growth['growth'] >= 0,
        color_discrete_sequence=['#e74c3c', '#27ae60'],
        labels={'growth': '增长率 (%)', 'month': '月份'}
    )
    fig_bar.add_hline(y=0, line_dash='dash')
    st.plotly_chart(fig_bar, use_container_width=True)

    with st.expander("查看月环比明细"):
        st.dataframe(growth[['month', 'sales', 'prev_sales', 'growth']])


# =============================================================================
# Tab2 - 客户分析
# =============================================================================
with tab2:
    # ----- Top10 客户消费排名 -----
    top_customers = query("""
        SELECT
            c.CompanyName AS company_name,
            c.City AS city,
            COUNT(o.OrderID) AS order_cnt,
            ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS total_sales
        FROM Customers c
        JOIN Orders o ON c.CustomerID = o.CustomerID
        JOIN OrderDetails od ON o.OrderID = od.OrderID
        GROUP BY c.CustomerID, c.CompanyName, c.City
        ORDER BY total_sales DESC
        LIMIT 10
    """)

    st.subheader("Top10 客户消费排名")
    fig_customer = px.bar(
        top_customers,
        x='company_name',
        y='total_sales',
        color='total_sales',
        color_continuous_scale='Blues',
        title='Top10 客户消费排名',
        labels={
            'company_name': '公司名称',
            'total_sales': '消费总额 (元)',
            'city': '城市'
        }
    )
    fig_customer.update_layout(xaxis_tickangle=45)
    st.plotly_chart(fig_customer, use_container_width=True)

    with st.expander("查看完整客户排名"):
        st.dataframe(top_customers)
        st.code("""
SELECT
    c.CompanyName AS company_name,
    c.City AS city,
    COUNT(o.OrderID) AS order_cnt,
    ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS total_sales
FROM Customers c
JOIN Orders o ON c.CustomerID = o.CustomerID
JOIN OrderDetails od ON o.OrderID = od.OrderID
GROUP BY c.CustomerID, c.CompanyName, c.City
ORDER BY total_sales DESC
LIMIT 10
        """, language="sql")

    # ----- 客户分层（按购买频次划分） -----
    # 统计每个客户 2015 年以来的订单数，再在 Python 层划分层级
    customer_freq = query("""
        SELECT CustomerID, COUNT(OrderID) AS order_cnt
        FROM Orders
        WHERE OrderDate >= '2015-01-01'
        GROUP BY CustomerID
    """)

    # 根据订单数量将客户划分为四个层级
    def assign_segment(cnt):
        if cnt < 20:
            return 'one_time'
        elif cnt < 30:
            return 'low_freq'
        elif cnt < 40:
            return 'mid_freq'
        else:
            return 'high_freq'

    customer_freq['segment'] = customer_freq['order_cnt'].apply(assign_segment)
    segments = customer_freq.groupby('segment').size().reset_index(name='customer_cnt')

    # 将英文标签映射为中文（字典 + map 操作）
    seg_labels = {
        'one_time': '一次性客户',
        'low_freq': '低频复购',
        'mid_freq': '中频复购',
        'high_freq': '高频复购'
    }
    segments['label'] = segments['segment'].map(seg_labels)

    st.subheader("客户分层（按近 18 个月订单频次）")
    fig_pie = px.pie(
        segments,
        values='customer_cnt',
        names='label',
        title='客户分层分布',
        hole=0.4
    )
    st.plotly_chart(fig_pie, use_container_width=True)

    with st.expander("查看 SQL 语句"):
        st.code("""
SELECT CustomerID, COUNT(OrderID) AS order_cnt
FROM Orders WHERE OrderDate >= '2015-01-01'
GROUP BY CustomerID
-- 频次划分逻辑在 Python 层（assign_segment 函数）
        """, language="sql")

    # ----- 城市客户分布 -----
    # 注意：城市字段在 Orders 表里叫 ShipCity（收货城市），不是 City
    city_data = query("""
        SELECT
            o.ShipCity AS city,
            COUNT(DISTINCT o.CustomerID) AS customer_cnt,
            ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS total_sales
        FROM Orders o
        JOIN OrderDetails od ON o.OrderID = od.OrderID
        GROUP BY o.ShipCity
        ORDER BY total_sales DESC
        LIMIT 15
    """)

    fig_city = px.bar(
        city_data,
        x='city',
        y='customer_cnt',
        color='total_sales',
        color_continuous_scale='Viridis',
        title='城市客户数量 TOP15（颜色深浅代表销售总额）',
        labels={'city': '城市', 'customer_cnt': '客户数'}
    )
    fig_city.update_layout(xaxis_tickangle=45)
    st.plotly_chart(fig_city, use_container_width=True)


# =============================================================================
# Tab3 - 商品分析
# =============================================================================
with tab3:
    # ----- 品类销售额饼图 -----
    cat_sales = query("""
        SELECT
            cat.CategoryName AS category_name,
            ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS sales,
            ROUND(
                SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)) * 100.0 /
                SUM(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)))
                OVER (), 2
            ) AS pct
        FROM Categories cat
        JOIN Products p ON cat.CategoryID = p.CategoryID
        JOIN OrderDetails od ON p.ProductID = od.ProductID
        GROUP BY cat.CategoryName
        ORDER BY sales DESC
    """)

    fig_cat = px.pie(
        cat_sales,
        names='category_name',
        values='sales',
        title='各类别销售额占比',
        hole=0.4
    )
    st.plotly_chart(fig_cat, use_container_width=True)

    with st.expander("查看 SQL 语句"):
        st.code("""
SELECT
    cat.CategoryName AS category_name,
    ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS sales,
    ROUND(
        SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)) * 100.0 /
        SUM(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount))) OVER (), 2
    ) AS pct
FROM Categories cat
JOIN Products p ON cat.CategoryID = p.CategoryID
JOIN OrderDetails od ON p.ProductID = od.ProductID
GROUP BY cat.CategoryName
ORDER BY sales DESC
        """, language="sql")

    # ----- Top10 商品 -----
    top_products = query("""
        SELECT
            p.ProductName AS product_name,
            cat.CategoryName AS category_name,
            ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS total_sales,
            SUM(od.Quantity) AS total_qty
        FROM Products p
        JOIN OrderDetails od ON p.ProductID = od.ProductID
        JOIN Categories cat ON p.CategoryID = cat.CategoryID
        GROUP BY p.ProductID, p.ProductName, cat.CategoryName
        ORDER BY total_sales DESC
        LIMIT 10
    """)

    fig_prod = px.bar(
        top_products,
        x='product_name',
        y='total_sales',
        color='category_name',
        title='商品销售额 TOP10（按品类着色）',
        labels={
            'product_name': '商品名称',
            'total_sales': '销售额 (元)',
            'category_name': '品类'
        }
    )
    fig_prod.update_layout(xaxis_tickangle=45)
    st.plotly_chart(fig_prod, use_container_width=True)

    # ----- 月度品类销售趋势 -----
    cat_trend = query("""
        SELECT
            DATE_FORMAT(o.OrderDate, '%Y-%m') AS month,
            cat.CategoryName AS category_name,
            ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS sales
        FROM Categories cat
        JOIN Products p ON cat.CategoryID = p.CategoryID
        JOIN OrderDetails od ON p.ProductID = od.ProductID
        JOIN Orders o ON od.OrderID = o.OrderID
        GROUP BY month, cat.CategoryName
        ORDER BY month
    """)

    fig_trend = px.line(
        cat_trend,
        x='month',
        y='sales',
        color='category_name',
        title='各类别月度销售趋势',
        labels={'sales': '销售额 (元)', 'month': '月份', 'category_name': '品类'}
    )
    st.plotly_chart(fig_trend, use_container_width=True)

    # ----- 滞销商品 -----
    # 条件：停产商品（Discontinued=1）、库存>50、近3月零订单
    stale = query("""
        SELECT
            p.ProductName AS product_name,
            p.UnitsInStock AS stock,
            p.UnitPrice AS price,
            IFNULL(od_s.recent_cnt, 0) AS recent_orders,
            IFNULL(od_s.recent_sales, 0) AS recent_sales
        FROM Products p
        LEFT JOIN (
            SELECT
                od.ProductID,
                COUNT(DISTINCT o.OrderID) AS recent_cnt,
                ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS recent_sales
            FROM Orders o
            JOIN OrderDetails od ON o.OrderID = od.OrderID
            WHERE o.OrderDate >= '2016-04-01'
            GROUP BY od.ProductID
        ) od_s ON p.ProductID = od_s.ProductID
        WHERE p.Discontinued = 1
          AND p.UnitsInStock > 50
          AND IFNULL(od_s.recent_cnt, 0) = 0
        ORDER BY p.UnitsInStock DESC
    """)

    if stale.empty:
        st.info("近 3 个月无滞销商品（停产商品仍有新订单）")
    else:
        st.subheader("滞销商品（停产、库存>50、近3月零订单）")
        st.dataframe(stale)


# =============================================================================
# Tab4 - 员工绩效
# =============================================================================
with tab4:
    # ----- 员工销售排名 -----
    emp_perf = query("""
        SELECT
            CONCAT(e.FirstName, e.LastName) AS full_name,
            e.Title AS title,
            COUNT(DISTINCT o.OrderID) AS order_cnt,
            ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS total_sales
        FROM Employees e
        JOIN Orders o ON e.EmployeeID = o.EmployeeID
        JOIN OrderDetails od ON o.OrderID = od.OrderID
        GROUP BY e.EmployeeID, e.FirstName, e.LastName, e.Title
        ORDER BY total_sales DESC
    """)

    fig_emp = px.bar(
        emp_perf,
        x='full_name',
        y='total_sales',
        color='order_cnt',
        color_continuous_scale='Oranges',
        title='员工销售排名（颜色深浅代表订单数量）',
        labels={'full_name': '员工', 'total_sales': '销售额 (元)'}
    )
    fig_emp.update_layout(xaxis_tickangle=45)
    st.plotly_chart(fig_emp, use_container_width=True)

    with st.expander("查看员工销售明细"):
        st.dataframe(emp_perf)
        st.code("""
SELECT
    CONCAT(e.FirstName, e.LastName) AS full_name,
    e.Title AS title,
    COUNT(DISTINCT o.OrderID) AS order_cnt,
    ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS total_sales
FROM Employees e
JOIN Orders o ON e.EmployeeID = o.EmployeeID
JOIN OrderDetails od ON o.OrderID = od.OrderID
GROUP BY e.EmployeeID, e.FirstName, e.LastName, e.Title
ORDER BY total_sales DESC
        """, language="sql")

    # ----- 员工月度销售趋势 -----
    emp_trend = query("""
        SELECT
            DATE_FORMAT(o.OrderDate, '%Y-%m') AS month,
            CONCAT(e.FirstName, e.LastName) AS full_name,
            ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS sales
        FROM Employees e
        JOIN Orders o ON e.EmployeeID = o.EmployeeID
        JOIN OrderDetails od ON o.OrderID = od.OrderID
        GROUP BY month, e.EmployeeID, e.FirstName, e.LastName
        ORDER BY month
    """)

    fig_emp_trend = px.line(
        emp_trend,
        x='month',
        y='sales',
        color='full_name',
        title='员工月度销售趋势',
        labels={'month': '月份', 'full_name': '员工', 'sales': '销售额 (元)'}
    )
    st.plotly_chart(fig_emp_trend, use_container_width=True)

    # ----- 经理 vs 代表 -----
    # CASE WHEN 用 Title 字段中文内容区分经理（包含"经理"）和代表（包含"代表"）
    role_compare = query("""
        SELECT
            CASE
                WHEN Title LIKE '%经理%' THEN 'manager'
                ELSE 'rep'
            END AS role_type,
            COUNT(*) AS headcount,
            ROUND(AVG(sales_sum), 2) AS avg_sales
        FROM (
            SELECT
                e.EmployeeID,
                e.Title,
                SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)) AS sales_sum
            FROM Employees e
            JOIN Orders o ON e.EmployeeID = o.EmployeeID
            JOIN OrderDetails od ON o.OrderID = od.OrderID
            GROUP BY e.EmployeeID, e.Title
        ) emp_sales
        GROUP BY CASE WHEN Title LIKE '%经理%' THEN 'manager' ELSE 'rep' END
    """)
    # 把英文 key 映射为中文标签（manager -> 销售经理，rep -> 销售代表）
    role_labels = {'manager': '销售经理', 'rep': '销售代表'}
    role_compare['label'] = role_compare['role_type'].map(role_labels)

    fig_role = px.bar(
        role_compare,
        x='label',
        y='avg_sales',
        color='label',
        title='经理 vs 代表 平均销售额对比',
        labels={'label': '职位', 'avg_sales': '平均销售额 (元)'}
    )
    fig_role.update_layout(showlegend=False)
    st.plotly_chart(fig_role, use_container_width=True)

    with st.expander("查看职位对比数据"):
        st.dataframe(role_compare[['role_type', 'label', 'headcount', 'avg_sales']])


# =============================================================================
# Tab5 - 高级查询（展示 SQL 窗口函数）
# =============================================================================
with tab5:
    st.subheader("窗口函数示例（Window Functions）")
    st.caption("以下查询展示 RANK / ROW_NUMBER / LAG / SUM OVER 等高级 SQL 技巧")

    # ----- 客户全国排名 + 城市内排名 -----
    # RANK() OVER (ORDER BY ...)      -> 全国排名（降序）
    # RANK() OVER (PARTITION BY City ORDER BY ...) -> 城市内排名
    rank_query = """
        SELECT * FROM (
            SELECT
                c.CompanyName,
                c.City,
                ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS total_sales,
                RANK() OVER (ORDER BY SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)) DESC) AS sales_rank,
                RANK() OVER (PARTITION BY c.City ORDER BY SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)) DESC) AS rank_in_city
            FROM Customers c
            JOIN Orders o ON c.CustomerID = o.CustomerID
            JOIN OrderDetails od ON o.OrderID = od.OrderID
            GROUP BY c.CustomerID, c.CompanyName, c.City
        ) ranked
        ORDER BY sales_rank
        LIMIT 20
    """
    customer_rank = query(rank_query)

    st.markdown("**客户消费排名（含全国排名 + 城市内排名）**")
    st.dataframe(customer_rank)
    with st.expander("查看 SQL"):
        st.code(rank_query, language="sql")

    # ----- 品类内 Top3 商品 -----
    # ROW_NUMBER() OVER (PARTITION BY CategoryID ORDER BY ...) -> 品类内排名，取前3
    top3_query = """
        SELECT * FROM (
            SELECT
                cat.CategoryName AS category,
                p.ProductName AS product,
                ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS sales,
                ROW_NUMBER() OVER (
                    PARTITION BY cat.CategoryID
                    ORDER BY SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)) DESC
                ) AS rank_cat
            FROM Categories cat
            JOIN Products p ON cat.CategoryID = p.CategoryID
            JOIN OrderDetails od ON p.ProductID = od.ProductID
            GROUP BY cat.CategoryID, cat.CategoryName, p.ProductID, p.ProductName
        ) ranked
        WHERE rank_cat <= 3
        ORDER BY category, rank_cat
    """
    cat_top3 = query(top3_query)

    st.markdown("**各类别 Top3 商品**")
    st.dataframe(cat_top3)
    with st.expander("查看 SQL"):
        st.code(top3_query, language="sql")

    # ----- 累计销售额 -----
    # SUM(sales) OVER (ORDER BY month) -> 从第一个月到当前月的累计总额
    cum_query = """
        SELECT
            month,
            sales,
            SUM(sales) OVER (ORDER BY month) AS cumulative_sales
        FROM (
            SELECT
                DATE_FORMAT(o.OrderDate, '%Y-%m') AS month,
                ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS sales
            FROM Orders o
            JOIN OrderDetails od ON o.OrderID = od.OrderID
            GROUP BY DATE_FORMAT(o.OrderDate, '%Y-%m')
        ) monthly
        ORDER BY month
    """
    cum_data = query(cum_query)

    # 双轴图：左边柱子=月度销售额，右边折线=累计销售额
    fig_cum = go.Figure()
    fig_cum.add_trace(go.Bar(
        x=cum_data['month'], y=cum_data['sales'],
        name='月度销售额', marker_color='lightblue'
    ))
    fig_cum.add_trace(go.Scatter(
        x=cum_data['month'], y=cum_data['cumulative_sales'],
        name='累计销售额', yaxis='y2',
        line=dict(color='crimson', width=2)
    ))
    fig_cum.update_layout(
        title='月度销售额与累计销售额趋势',
        xaxis_title='月份',
        yaxis=dict(title='月度销售额 (元)', side='left'),
        yaxis2=dict(title='累计销售额 (元)', side='right', overlaying='y', showgrid=False),
    )
    st.plotly_chart(fig_cum, use_container_width=True)

    with st.expander("查看 SQL"):
        st.code(cum_query, language="sql")

    # ----- 月环比（用 LAG 窗口函数） -----
    lag_query = """
        SELECT
            month,
            sales,
            prev_month,
            ROUND((sales - prev_month) / prev_month * 100, 2) AS growth
        FROM (
            SELECT
                DATE_FORMAT(o.OrderDate, '%Y-%m') AS month,
                ROUND(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 2) AS sales,
                LAG(SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)), 1)
                    OVER (ORDER BY DATE_FORMAT(o.OrderDate, '%Y-%m')) AS prev_month
            FROM Orders o
            JOIN OrderDetails od ON o.OrderID = od.OrderID
            GROUP BY DATE_FORMAT(o.OrderDate, '%Y-%m')
        ) t
        ORDER BY month
    """
    lag_data = query(lag_query)

    st.markdown("**月环比（LAG 窗口函数计算上期销售额）**")
    st.dataframe(lag_data)
    with st.expander("查看 SQL"):
        st.code(lag_query, language="sql")

    st.divider()
    st.caption("以上窗口函数可在 MySQL Workbench 中执行，加深理解。")

# Northwind 销售数据分析项目

基于经典 Northwind 数据集的销售数据分析系统，使用 MySQL + Python + Streamlit 构建交互式数据看板。

## 项目简介

本项目对 Northwind 贸易公司的销售数据进行全面分析，涵盖销售概览、客户分析、商品分析、员工绩效四大模块，使用 SQL 进行数据查询，Streamlit 构建可视化界面。

## 技术栈

- **数据库**: MySQL 8.0
- **后端**: Python 3.x, SQLAlchemy, pandas
- **可视化**: Streamlit, Plotly
- **数据分析**: SQL (JOIN, GROUP BY, 窗口函数等)

## 数据规模

- 客户: 50 家
- 员工: 9 人（3 经理 + 6 销售代表）
- 商品: 30 种（8 个类别）
- 订单: 约 1,460 条
- 订单明细: 约 4,530 条
- 数据周期: 2014-07 至 2016-06

## 项目结构

```
northwind_analysis/
├── app.py              # Streamlit 主程序（数据可视化）
├── db.py               # 数据库连接封装
├── create_db.py        # 数据库初始化脚本（建表+生成数据）
├── requirements.txt    # 依赖列表
└── sql/                # SQL 参考文件
    ├── 01_sales_overview.sql
    ├── 02_customer_analysis.sql
    ├── 03_product_analysis.sql
    ├── 04_employee_performance.sql
    └── 05_advanced_queries.sql
```

## 核心功能模块

### 1. 销售概览
- 年度/月度销售额趋势
- 季度销售对比
- 各国销售分布

### 2. 客户分析
- 客户消费排名 Top10
- 客户分层（按订单频次）
- 高频/中频/低频客户占比

### 3. 商品分析
- 商品销售排名 Top10
- 类别销售占比
- 滞销商品识别（近3月零订单+高库存）

### 4. 员工绩效
- 员工销售额排名
- 经理 vs 销售代表对比
- 员工客户覆盖数

## SQL 技术应用

本项目展示了多种 SQL 技术：

- **基础查询**: SELECT, WHERE, ORDER BY, LIMIT
- **聚合分析**: GROUP BY, COUNT, SUM, AVG, ROUND
- **多表关联**: INNER JOIN, LEFT JOIN
- **子查询**: 标量子查询、派生表
- **窗口函数**: RANK, ROW_NUMBER, LAG, SUM OVER
- **日期函数**: DATE_FORMAT, QUARTER, DATEDIFF
- **条件判断**: CASE WHEN

## 快速开始

### 1. 环境准备

确保已安装 MySQL 8.0+，并创建数据库：

```sql
CREATE DATABASE northwind CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 初始化数据库

```bash
python create_db.py
```

此脚本会：
- 创建 7 张数据表（Customers, Employees, Categories, Products, Orders, OrderDetails, Suppliers）
- 插入基础数据（客户、员工、商品等）
- 生成约 1,460 条订单数据

### 4. 启动可视化界面

```bash
streamlit run app.py
```

访问 http://localhost:8501 查看数据看板。

## 数据库表结构

| 表名 | 说明 | 主要字段 |
|------|------|----------|
| Customers | 客户信息 | CustomerID, CompanyName, Country, City |
| Employees | 员工信息 | EmployeeID, LastName, FirstName, Title |
| Categories | 商品类别 | CategoryID, CategoryName |
| Products | 商品信息 | ProductID, ProductName, CategoryID, UnitPrice, UnitsInStock, Discontinued |
| Orders | 订单主表 | OrderID, CustomerID, EmployeeID, OrderDate, ShipCity |
| OrderDetails | 订单明细 | OrderID, ProductID, UnitPrice, Quantity, Discount |
| Suppliers | 供应商信息 | SupplierID, CompanyName |

## 表关系

```
Customers (1) ←── (N) Orders (1) ←── (N) OrderDetails (N) ──→ (1) Products (N) ──→ (1) Categories
                      ↑
                      │
                Employees (1)
```

## 关键指标计算

**1. 销售额（核心公式）**
```sql
UnitPrice * Quantity * (1 - Discount)
```
> 订单明细中的实际收入，考虑了数量和折扣

**2. 月度汇总**
```sql
SUM(UnitPrice * Quantity * (1 - Discount))  -- 销售额
COUNT(DISTINCT o.OrderID)                     -- 订单数
COUNT(DISTINCT o.CustomerID)                  -- 客户数
```

**3. 月环比增长率**
```sql
LAG(sales, 1) OVER (ORDER BY month)  -- 取上月销售额
(sales - prev_sales) / prev_sales    -- 增长率（保留2位小数）
```

**4. 品类销售占比**
```sql
SUM(sales) * 100.0 / SUM(SUM(sales)) OVER () AS sales_pct
```

**5. 滞销商品识别**
```sql
Discontinued = 1           -- 已停产
AND UnitsInStock > 50      -- 库存充足
AND IFNULL(recent_cnt, 0) = 0  -- 近3月无订单
```

**6. 客户分层（Python 层按约18个月订单数划分）**
```python
if cnt < 20:   return 'one_time'   # 一次性客户
elif cnt < 30: return 'low_freq'   # 低频复购
elif cnt < 40: return 'mid_freq'    # 中频复购
else:           return 'high_freq'  # 高频复购
```

**7. 员工绩效**
```sql
SUM(UnitPrice * Quantity * (1 - Discount))  -- 个人总销售额
COUNT(DISTINCT o.OrderID)                     -- 订单数
COUNT(DISTINCT o.CustomerID)                  -- 覆盖客户数
AVG(sales_sum)                                -- 经理/代表平均销售额
```

**8. 客户排名（窗口函数）**
```sql
RANK() OVER (ORDER BY sales DESC)              -- 全国排名
RANK() OVER (PARTITION BY City ORDER BY ...)   -- 城市内排名
```

**9. 品类内排名**
```sql
ROW_NUMBER() OVER (PARTITION BY CategoryID ORDER BY sales DESC)
```

**10. 累计销售额**
```sql
SUM(sales) OVER (ORDER BY month)  -- 从第一个月累加到当前月
```



"""
create_db.py - 创建 Northwind MySQL 数据库

运行方式（只需运行一次，后续用 app.py 查看分析结果）：
    python create_db.py

功能：
    1. 在 MySQL 中创建 northwind 数据库和 7 张表
    2. 插入基础数据（分类、商品、客户、员工、供应商）
    3. 随机生成约 1475 个订单和 4570 条订单明细

数据说明：
    - 数据由 random.seed(42) 生成，每次运行结果完全一致
    - 商品 13/17/26/29 在 2016-04 后停止接受新订单，制造"滞销"场景
    - 表结构和数据均为随机生成，与真实 Northwind 无关
"""

import mysql.connector
import random
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# 数据库连接配置
# ---------------------------------------------------------------------------
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '123456',
    'database': 'northwind',
    'charset': 'utf8mb4',
    'collation': 'utf8mb4_unicode_ci',
}


def create_database():
    # ---------------------------------------------------------------------------
    # Step 1: 创建数据库（连接到 MySQL 服务器，不指定具体数据库）
    # ---------------------------------------------------------------------------
    conn = mysql.connector.connect(
        host='localhost', user='root', password='123456',
        charset='utf8mb4', collation='utf8mb4_unicode_ci',
        init_command="SET NAMES utf8mb4"   # 确保客户端与服务器编码一致
    )
    cur = conn.cursor()
    cur.execute(
        "CREATE DATABASE IF NOT EXISTS northwind "
        "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    conn.close()

    # ---------------------------------------------------------------------------
    # Step 2: 连接到 northwind 数据库，开始建表
    # ---------------------------------------------------------------------------
    conn = mysql.connector.connect(
        host='localhost', user='root', password='123456',
        database='northwind',
        charset='utf8mb4', collation='utf8mb4_unicode_ci',
        init_command="SET NAMES utf8mb4"
    )
    cur = conn.cursor()

    # 按依赖顺序删除旧表（子表先删，父表后删，避免外键约束报错）
    for table in ['OrderDetails', 'Orders', 'Products', 'Categories',
                  'Customers', 'Employees', 'Suppliers']:
        cur.execute(f"DROP TABLE IF EXISTS {table}")

    # ---------------------------------------------------------------------------
    # Step 3: 建表（7 张表，定义字段和外键约束）
    # ---------------------------------------------------------------------------
    # 客户表
    cur.execute("""
        CREATE TABLE Customers (
            CustomerID  VARCHAR(10) PRIMARY KEY,   -- 主键，客户编号
            CompanyName VARCHAR(100) NOT NULL,       -- 公司名称
            ContactName VARCHAR(50),                 -- 联系人姓名
            City        VARCHAR(50),                 -- 所在城市
            Country     VARCHAR(50)                  -- 所在国家
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)

    # 员工表
    cur.execute("""
        CREATE TABLE Employees (
            EmployeeID  INT PRIMARY KEY AUTO_INCREMENT,  -- 主键，自动递增
            FirstName   VARCHAR(50) NOT NULL,            -- 名
            LastName    VARCHAR(50) NOT NULL,            -- 姓
            Title       VARCHAR(50),                      -- 职位（销售经理 / 销售代表）
            City        VARCHAR(50),                     -- 所在城市
            Country     VARCHAR(50)                      -- 所在国家
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)

    # 分类表
    cur.execute("""
        CREATE TABLE Categories (
            CategoryID    INT PRIMARY KEY,         -- 主键，分类编号
            CategoryName VARCHAR(50) NOT NULL,     -- 分类名称
            Description   TEXT                    -- 分类描述
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)

    # 商品表
    cur.execute("""
        CREATE TABLE Products (
            ProductID    INT PRIMARY KEY,          -- 主键，商品编号
            ProductName VARCHAR(100) NOT NULL,     -- 商品名称
            CategoryID  INT,                        -- 所属分类（外键）
            UnitPrice   DECIMAL(10,2),             -- 单价
            UnitsInStock INT,                       -- 库存数量
            Discontinued TINYINT DEFAULT 0,         -- 是否停产（1=停产）
            FOREIGN KEY (CategoryID) REFERENCES Categories(CategoryID)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)

    # 订单表
    cur.execute("""
        CREATE TABLE Orders (
            OrderID     INT PRIMARY KEY,           -- 主键，订单编号
            CustomerID  VARCHAR(10),               -- 客户编号（外键）
            EmployeeID  INT,                        -- 员工编号（外键）
            OrderDate   DATE,                      -- 订单日期
            ShipCity    VARCHAR(50),               -- 收货城市
            ShipCountry VARCHAR(50),               -- 收货国家
            FOREIGN KEY (CustomerID) REFERENCES Customers(CustomerID),
            FOREIGN KEY (EmployeeID) REFERENCES Employees(EmployeeID)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)

    # 订单明细表（订单 × 商品，一对多）
    cur.execute("""
        CREATE TABLE OrderDetails (
            OrderID   INT,                          -- 订单编号（外键）
            ProductID INT,                          -- 商品编号（外键）
            UnitPrice DECIMAL(10,2),                -- 成交单价（可能与商品原价不同）
            Quantity  INT,                          -- 购买数量
            Discount  DECIMAL(5,2) DEFAULT 0,       -- 折扣率（如 0.1 = 9折）
            PRIMARY KEY (OrderID, ProductID),      -- 联合主键
            FOREIGN KEY (OrderID) REFERENCES Orders(OrderID),
            FOREIGN KEY (ProductID) REFERENCES Products(ProductID)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)

    # 供应商表
    cur.execute("""
        CREATE TABLE Suppliers (
            SupplierID  INT PRIMARY KEY,          -- 主键，供应商编号
            CompanyName VARCHAR(100) NOT NULL,    -- 供应商名称
            City        VARCHAR(50),             -- 所在城市
            Country     VARCHAR(50)              -- 所在国家
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """)

    # ---------------------------------------------------------------------------
    # Step 4: 插入基础数据（分类、商品、客户、员工、供应商）
    # ---------------------------------------------------------------------------
    categories = [
        (1, '饮料', '软饮料、咖啡、茶、啤酒'),
        (2, '调味品', '甜味酱、调味料、涂抹酱'),
        (3, '甜点', '糖果、甜味剂'),
        (4, '乳制品', '奶酪'),
        (5, '谷物', '面包、饼干、意大利面'),
        (6, '肉禽', '肉制品'),
        (7, '海鲜', '海藻和鱼类'),
        (8, '特产', '干果和豆类'),
    ]
    cur.executemany("INSERT INTO Categories VALUES(%s,%s,%s)", categories)

    products = [
        (1, '可乐', 1, 18.0, 39, 0),
        (2, '辣椒酱', 2, 19.0, 13, 0),
        (3, '茴香糖', 3, 10.0, 53, 0),
        (4, '奶酪片', 4, 22.0, 23, 0),
        (5, '燕麦饼干', 5, 38.0, 66, 0),
        (6, '火腿肠', 6, 25.0, 42, 0),
        (7, '三文鱼', 7, 30.0, 11, 0),
        (8, '核桃仁', 8, 40.0, 29, 0),
        (9, '绿茶', 1, 15.0, 67, 0),
        (10, '番茄酱', 2, 12.0, 45, 0),
        (11, '巧克力', 3, 28.0, 36, 0),
        (12, '牛奶', 4, 8.0, 82, 0),
        (13, '全麦面包', 5, 20.0, 55, 0),
        (14, '鸡胸肉', 6, 35.0, 38, 0),
        (15, '鳕鱼片', 7, 42.0, 17, 0),
        (16, '腰果', 8, 32.0, 44, 0),
        (17, '橙汁', 1, 22.0, 51, 0),
        (18, '芥末酱', 2, 16.0, 28, 0),
        (19, '棉花糖', 3, 9.0, 63, 0),
        (20, '酸奶', 4, 12.0, 71, 0),
        (21, '意面', 5, 14.0, 48, 0),
        (22, '牛肉干', 6, 48.0, 22, 0),
        (23, '虾仁', 7, 55.0, 9, 0),
        (24, '杏仁', 8, 36.0, 33, 0),
        (25, '啤酒', 1, 28.0, 41, 0),
        (26, '酱油', 2, 11.0, 56, 0),
        (27, '蜂蜜', 3, 18.0, 47, 0),
        (28, '奶油', 4, 15.0, 62, 0),
        (29, '玉米片', 5, 9.0, 74, 0),
        (30, '腊肉', 6, 42.0, 19, 0),
    ]
    cur.executemany("INSERT INTO Products VALUES(%s,%s,%s,%s,%s,%s)", products)

    # 将 4 个商品标记为停产（Discontinued=1），用于制造"滞销商品"场景
    for pid in {13, 17, 26, 29}:
        cur.execute("UPDATE Products SET Discontinued=1 WHERE ProductID=%s", (pid,))

    # 50 个客户（均为中国城市，数据随机生成）
    customers = [
        ('ALFKI', '三川实业', '张三', '北京', '中国'),
        ('ANATR', '东南贸易', '李四', '上海', '中国'),
        ('ANTON', '安东牧场', '王五', '广州', '中国'),
        ('AROUT', '围绕贸易', '赵六', '深圳', '中国'),
        ('BERGS', '伯格食品', '陈七', '南京', '中国'),
        ('BLAUS', '蓝天科技', '刘八', '杭州', '中国'),
        ('BLONP', '金发美食', '黄九', '成都', '中国'),
        ('BOLID', '博利食品', '周十', '武汉', '中国'),
        ('BONAP', '博纳配送', '吴一', '重庆', '中国'),
        ('BOTTM', '底特律贸易', '郑二', '天津', '中国'),
        ('BSBEV', '比萨饮料', '孙三', '苏州', '中国'),
        ('CACTU', '仙人掌供应', '马四', '西安', '中国'),
        ('CENTC', '中心市场', '朱五', '长沙', '中国'),
        ('CHOPS', '精选肉类', '胡六', '青岛', '中国'),
        ('COMMI', '委托商业', '林七', '大连', '中国'),
        ('CONSH', '康寿市场', '何八', '厦门', '中国'),
        ('DRACD', '龙德贸易', '高九', '昆明', '中国'),
        ('DUMON', '杜蒙贸易', '罗十', '郑州', '中国'),
        ('EASTC', '东方商贸', '谢一', '合肥', '中国'),
        ('ERNSH', '恩斯特贸易', '韩二', '福州', '中国'),
        ('FAMIA', '家庭市场', '唐三', '哈尔滨', '中国'),
        ('FISSA', '菲萨服务', '冯四', '沈阳', '中国'),
        ('FOLIG', '福利格', '曹五', '济南', '中国'),
        ('FOLKO', '福克贸易', '彭六', '石家庄', '中国'),
        ('FRANK', '弗兰克食品', '蒋七', '太原', '中国'),
        ('FRANR', '法兰西餐厅', '邓八', '贵阳', '中国'),
        ('GREAL', '大良贸易', '萧九', '南宁', '中国'),
        ('HUNGO', '饥饿美食', '许十', '兰州', '中国'),
        ('ISLAT', '岛国贸易', '傅一', '海口', '中国'),
        ('LAMAI', '拉迈特产', '苏二', '银川', '中国'),
        ('LILAS', '莉拉斯', '潘三', '呼和浩特', '中国'),
        ('LINOD', '林诺德', '范四', '乌鲁木齐', '中国'),
        ('MEREP', '美丽花', '叶五', '拉萨', '中国'),
        ('NORTS', '北方贸易', '陆六', '长春', '中国'),
        ('OLDWO', '老木贸易', '任七', '南昌', '中国'),
        ('OTTIK', '奥蒂克', '卢八', '珠海', '中国'),
        ('PARIS', '巴黎特产', '姚九', '深圳', '中国'),
        ('PERIC', '佩里克莱', '崔十', '东莞', '中国'),
        ('PICCO', '皮科', '谭一', '佛山', '中国'),
        ('PRINI', '普林西', '廖二', '无锡', '中国'),
        ('QUEDE', '昆德贸易', '邹三', '宁波', '中国'),
        ('QUICK', '快捷贸易', '熊四', '温州', '中国'),
        ('RANCH', '牧场供应', '金五', '常州', '中国'),
        ('RATTC', '鼠城贸易', '陆六', '徐州', '中国'),
        ('REGGC', '雷焦卡', '侯七', '扬州', '中国'),
        ('RICAR', '里卡多', '龙八', '绍兴', '中国'),
        ('SAVEA', '海洋特产', '段九', '嘉兴', '中国'),
        ('SEVES', '七海贸易', '雷十', '惠州', '中国'),
        ('SIMOB', '西蒙', '贺一', '中山', '中国'),
        ('SPECD', '特供食品', '龚二', '汕头', '中国'),
    ]
    cur.executemany("INSERT INTO Customers VALUES(%s,%s,%s,%s,%s)", customers)

    # 9 个员工：3 个经理（Title 含"经理"）+ 6 个代表（Title 含"代表"）
    # 注意：Tab4 里 LIKE '%经理%' 用来区分经理和代表，名称必须包含"经理"/"代表"
    employees = [
        (1, '王', '明', '销售代表', '北京', '中国'),
        (2, '李', '华', '销售代表', '上海', '中国'),
        (3, '张', '伟', '销售经理', '广州', '中国'),
        (4, '赵', '丽', '销售代表', '深圳', '中国'),
        (5, '陈', '强', '销售代表', '南京', '中国'),
        (6, '刘', '洋', '销售经理', '杭州', '中国'),
        (7, '黄', '磊', '销售代表', '成都', '中国'),
        (8, '周', '静', '销售代表', '武汉', '中国'),
        (9, '吴', '刚', '销售经理', '重庆', '中国'),
    ]
    cur.executemany("INSERT INTO Employees VALUES(%s,%s,%s,%s,%s,%s)", employees)

    suppliers = [
        (1, '佳佳食品', '北京', '中国'),
        (2, '新鲜供应', '上海', '中国'),
        (3, '海味之家', '广州', '中国'),
        (4, '绿源农场', '成都', '中国'),
        (5, '美味加工', '武汉', '中国'),
    ]
    cur.executemany("INSERT INTO Suppliers VALUES(%s,%s,%s,%s)", suppliers)

    # ---------------------------------------------------------------------------
    # Step 5: 生成订单数据
    # ---------------------------------------------------------------------------
    # 设置随机种子，确保每次运行生成完全相同的订单数据
    random.seed(42)

    # 提取客户ID、城市、国家列表，供后面随机选择
    customer_ids = [c[0] for c in customers]   # ['ALFKI', 'ANATR', ...]
    cities       = [c[3] for c in customers]  # ['北京', '上海', ...]
    countries    = [c[4] for c in customers]  # ['中国', '中国', ...]

    # 滞销商品（2016-04-01 起不再接受新订单）
    discontinued_products = {13, 17, 26, 29}   # 全麦面包、橙汁、酱油、玉米片

    orders = []         # 订单列表
    order_details = []   # 订单明细列表
    order_id = 10000    # 订单编号从 10000 开始

    start_date = datetime(2014, 7, 1)   # 数据起始日期
    end_date   = datetime(2016, 6, 30)   # 数据结束日期

    current_date = start_date

    # 遍历每一天，生成订单数据（共 730 天）
    while current_date <= end_date:
        daily_orders = random.randint(1, 3)  # 每天随机 1~3 个订单

        for _ in range(daily_orders):
            # 随机选择客户和员工
            cust_idx = random.randint(0, len(customer_ids) - 1)
            emp_id = random.randint(1, 9)

            # 生成一条订单记录
            orders.append((
                order_id,                             # 订单编号
                customer_ids[cust_idx],               # 客户编号
                emp_id,                               # 员工编号
                current_date.strftime('%Y-%m-%d'),    # 订单日期（字符串）
                cities[cust_idx],                     # 收货城市
                countries[cust_idx]                   # 收货国家
            ))

            # 为这个订单生成 1~5 条订单明细（购买哪些商品）
            num_products = random.randint(1, 5)
            all_product_ids = list(range(1, 31))

            # 2016-04 之后停产商品不允许下单（用于制造滞销场景）
            if current_date >= datetime(2016, 4, 1):
                available = [p for p in all_product_ids if p not in discontinued_products]
            else:
                available = all_product_ids

            # 随机抽取商品（不重复）
            product_ids = random.sample(available, min(num_products, len(available)))

            for pid in product_ids:
                qty      = random.randint(1, 30)                            # 随机购买数量
                discount = random.choice([0, 0, 0, 0.05, 0.1, 0.15, 0.2, 0.25])  # 折扣（大概率不打折）
                # 从 products 列表里查对应商品的单价
                unit_price = next(p[3] for p in products if p[0] == pid)

                order_details.append((
                    order_id, pid, unit_price, qty, discount
                ))

            order_id += 1

        # 日期 +1 天，进入下一天
        current_date += timedelta(days=1)

    # ---------------------------------------------------------------------------
    # Step 6: 批量写入数据库并提交
    # ---------------------------------------------------------------------------
    cur.executemany("INSERT INTO Orders VALUES(%s,%s,%s,%s,%s,%s)", orders)
    cur.executemany("INSERT INTO OrderDetails VALUES(%s,%s,%s,%s,%s)", order_details)
    conn.commit()   # 提交事务（不提交的话断电数据全丢）
    conn.close()    # 关闭连接

    # 打印建库结果
    print("Northwind MySQL 数据库创建完成！")
    print(f"  客户：{len(customers)} 个")
    print(f"  员工：{len(employees)} 个（经理={sum(1 for e in employees if '经理' in e[3])}, 代表={sum(1 for e in employees if '代表' in e[3])}）")
    print(f"  商品：{len(products)} 种（含 4 种停产商品）")
    print(f"  订单：{len(orders)} 条")
    print(f"  订单明细：{len(order_details)} 条")


if __name__ == '__main__':
    create_database()
# 栖物集 · 基于 Django 的可视化电商商城

栖物集是一个桌面与居家好物演示商城。用户可以浏览商品、筛选分类、加入购物车并提交模拟订单。销售数据看板直接读取订单数据，支持查看最近 7 天或 30 天的订单金额、订单量、销售件数、每日趋势、分类销售额和商品销量排行。

## 本地运行

需要 Python 3.10 或以上版本和 Git。

```bash
git clone <你的 GitHub 仓库地址>
cd django-visual-shop
python -m venv .venv
```

Windows PowerShell 使用 `.\.venv\Scripts\Activate.ps1` 激活环境。macOS 或 Linux 使用 `source .venv/bin/activate`。

```bash
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

也可以下载并解压源码，再从创建虚拟环境开始。演示命令生成 4 件商品及 62 笔虚构订单。重复运行会保留现有数据。

| 页面 | 本地入口 | 可以演示什么 |
| --- | --- | --- |
| 商城 | http://127.0.0.1:8000/ | 搜索、分类、价格排序、库存、购物车与模拟结算 |
| 数据看板 | http://127.0.0.1:8000/insights/ | 切换统计周期，查看趋势、分类销售额和销量排行 |
| 我的订单 | http://127.0.0.1:8000/orders/ | 查看当前浏览器会话的订单和明细 |
| Django Admin | http://127.0.0.1:8000/admin/ | 管理商品、分类和订单状态 |

进入 Django Admin 前，在本地执行 `python manage.py createsuperuser` 创建管理员。仓库不包含数据库文件或管理员账号。

## 实现要点

- **前端**使用 Django Templates、响应式 CSS 和原生 JavaScript。每日趋势用 Canvas 绘制，同时提供表格供查阅。分类及商品排行用带数值的进度条展示。
- **后端**使用 Django 5.2、Django ORM、SQLite 与 Session。购物车和访客订单归属保存在浏览器会话中，表单写操作使用 CSRF 保护。
- **下单**在同一个数据库事务里复核在售商品、写入订单、条件更新库存并保留下单时的商品名、分类名和成交价。结算提交标识用于防止同一份表单重复创建订单。
- **看板**使用 `GET /insights/data/?days=7` 或 `?days=30` 获取聚合数据。统计范围按上海时区计算，包含起止日期，缺失日期补零。金额来自全部模拟订单，商品件数来自订单行，接口只返回汇总数据。

演示采用虚构商品和模拟订单，不连接支付或配送。看板对访客开放。默认配置面向本地演示。

## 图片来源

- [封面 · Puscas Adryan](https://unsplash.com/photos/desk-with-open-book-plant-and-lamp-w6VGEybp5wc)
- [桌灯 · Cats coming](https://unsplash.com/photos/white-study-lamp-inside-room-M8ehc8QGypo)
- [陶瓷杯 · Ruth Georgiev](https://unsplash.com/photos/white-ceramic-mug-with-coffee-on-table-h72WjHbFvbs)
- [笔记本 · Sasun Bughdaryan](https://unsplash.com/photos/a-white-pen-rests-on-a-closed-notebook-qvscqcd2t7c)
- [盆栽 · Art and Soil Bangalore](https://unsplash.com/photos/green-succulent-plant-in-brown-ceramic-pot-on-brown-wooden-table-zHsWYooD42k)

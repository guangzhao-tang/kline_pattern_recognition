
import baostock as bs
import pandas as pd
import os
import datetime

# 1. 设置保存路径
OUTPUT_DIR = r'c:\code\day_to_scv\data\stock_data_qfq'
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

def download_qfq_data():
    # 2. 登录系统
    lg = bs.login()
    print('login respond error_code:' + lg.error_code)
    print('login respond  error_msg:' + lg.error_msg)

    # 3. 获取所有股票列表
    # 使用最近的一个交易日，或者直接用今天，baostock会自动处理
    today = datetime.datetime.now().strftime('%Y-%m-%d')
    print(f"正在获取股票列表 (Date: {today})...")
    
    rs = bs.query_all_stock(day=today)
    print('query_all_stock respond error_code:' + rs.error_code)
    print('query_all_stock respond  error_msg:' + rs.error_msg)

    data_list = []
    while (rs.error_code == '0') & rs.next():
        data_list.append(rs.get_row_data())
    
    if not data_list:
        # 如果今天是周末或节假日，可能获取不到列表，尝试使用一个近期确定的交易日
        recent_trading_day = "2026-01-16" 
        print(f"今日可能无数据，尝试使用 {recent_trading_day} 作为基准日期获取股票列表...")
        rs = bs.query_all_stock(day=recent_trading_day) 
        data_list = []
        while (rs.error_code == '0') & rs.next():
            data_list.append(rs.get_row_data())

    stocks_df = pd.DataFrame(data_list, columns=rs.fields)
    
    # 过滤出股票（剔除指数等，baostock code如 sh.600000）
    # baostock返回的code包含 sh. 或 sz.
    # tradeStatus: 1 正常交易
    
    print(f"共获取到 {len(stocks_df)} 条证券记录")

    # 4. 循环下载数据
    total_stocks = len(stocks_df)
    
    for i, row in stocks_df.iterrows():
        code = row['code']
        code_name = row['code_name']
        
        # 简单判断：必须以 sh. 或 sz. 开头
        if not (code.startswith('sh.') or code.startswith('sz.')):
            continue
            
        # 提取纯数字代码用于文件名
        file_code = code.split('.')[1]
        
        # 简单的进度打印
        if i % 100 == 0:
            print(f"进度: {i}/{total_stocks} - 正在下载 {code} {code_name}...")

        # 下载前复权数据
        # adjustflag: 复权类型，默认不复权：3；1：后复权；2：前复权。
        rs = bs.query_history_k_data_plus(code,
            "date,open,high,low,close,volume,amount",
            start_date='2000-01-01', 
            end_date=today,
            frequency="d", 
            adjustflag="2")

        if rs.error_code != '0':
            print(f"下载 {code} 失败: {rs.error_msg}")
            continue

        data_list = []
        while (rs.error_code == '0') & rs.next():
            data_list.append(rs.get_row_data())
            
        if not data_list:
            continue
            
        df = pd.DataFrame(data_list, columns=rs.fields)
        
        # 重命名列以匹配之前的格式
        # baostock: date,open,high,low,close,volume,amount
        # 目标: Date,Open,High,Low,Close,Volume,Amount
        df = df.rename(columns={
            'date': 'Date',
            'open': 'Open',
            'high': 'High',
            'low': 'Low',
            'close': 'Close',
            'volume': 'Volume',
            'amount': 'Amount'
        })
        
        # 保存文件
        file_path = os.path.join(OUTPUT_DIR, f"{file_code}.csv")
        # index=False, 保持 csv 格式整洁
        df.to_csv(file_path, index=False)

    # 5. 登出系统
    bs.logout()
    print("所有前复权数据下载完成。")

if __name__ == '__main__':
    download_qfq_data()

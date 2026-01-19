import pandas as pd
import os
import sys
from plot_kline import plot_candlestick
from pytdx.hq import TdxHq_API

# 设置列名映射 (如果CSV使用中文列名)
RENAME_MAP = {
    '日期': 'Date',
    '开盘价': 'Open',
    '最高价': 'High',
    '最低价': 'Low',
    '收盘价': 'Close'
}

# 最佳行情服务器IP (根据测试结果)
BEST_IP = '60.191.117.167' 
BEST_PORT = 7709

def fetch_data_from_tdx(code, start_date_str):
    """
    使用 pytdx 获取历史日线数据
    """
    api = TdxHq_API(auto_retry=True, raise_exception=False)
    
    # 常用行情服务器列表 (优先使用测试过的)
    hosts = [
        (BEST_IP, BEST_PORT),
        ('119.147.212.81', 7709),
        ('106.14.95.63', 7709),
        ('119.29.51.30', 7709),
        ('121.14.110.200', 7709),
        ('218.108.146.98', 7709),
    ]
    
    connected = False
    for ip, port in hosts:
        try:
            if api.connect(ip, port, time_out=2):
                print(f"[{code}] 已连接 TDX 服务器: {ip}")
                connected = True
                break
        except Exception:
            pass
            
    if not connected:
        print(f"[{code}] 无法连接到 TDX 服务器")
        return None

    # 市场代码: 0 - 深圳, 1 - 上海
    market = 1 if code.startswith('6') else 0
    
    # 获取数据策略：
    # 每次获取 800 条，向前获取 10 次 (约 8000 天, >30年)，足够覆盖
    all_data = []
    
    try:
        for i in range(10):
            # start: 0, 800, 1600...
            data = api.get_security_bars(9, market, code, i * 800, 800)
            if not data:
                break
            all_data.extend(data)
            
            # 简单的提前终止检查：如果取到的数据日期已经远早于 start_date
            # 注意 data 是 list of dict，通常是按时间倒序或者正序？
            # pytdx 返回的数据通常是正序的吗？不，get_security_bars 的 start 是从当前往前的 offset
            # 实际上 pytdx get_security_bars(category, market, code, start, count)
            # 这里的 start 是指从最新的一条记录开始往前数的索引。
            # 比如 start=0, count=100，就是获取最新的 100 条。
            # start=100, count=100，就是获取倒数第 101 到 200 条。
            # 返回的数据本身是按时间正序排列的 list。
            
            # 检查这一批最早的日期
            first_date = data[0]['datetime'] # 格式 '2023-01-01 15:00'
            if first_date[:10] < start_date_str:
                # 已经获取到了足够早的数据
                break
                
    except Exception as e:
        print(f"[{code}] 获取数据中断: {e}")
    finally:
        api.disconnect()
        
    if not all_data:
        return None
        
    # 转 DataFrame
    df = pd.DataFrame(all_data)
    
    # pytdx 返回列名: open, close, high, low, vol, amount, datetime ...
    # 重命名
    df = df.rename(columns={
        'datetime': 'Date',
        'open': 'Open',
        'high': 'High',
        'low': 'Low',
        'close': 'Close'
    })
    
    # 处理日期列
    # pytdx 的 datetime 可能是 string，也可能是 datetime 对象？通常是 string
    # 格式通常是 '2023-01-01 15:00'
    df['Date'] = pd.to_datetime(df['Date']).dt.normalize() # 去掉时间部分
    
    # 去重并排序
    df = df.drop_duplicates(subset=['Date']).sort_values('Date')
    
    return df

def parse_box_file(file_path):
    """解析 real_box.txt 文件"""
    tasks = []
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    # 跳过标题行 (假设第一行是标题)
    start_idx = 1 if lines[0].strip().startswith('code') else 0
    
    for i in range(start_idx, len(lines)):
        line = lines[i].strip()
        if not line:
            continue
            
        parts = line.split(',')
        if len(parts) < 5:
            # 尝试修复类似 2.59.2.21 的错误 (如果是最后两个字段连在一起)
            # 但更稳健的方法是尝试分割并清理
            # 观察到 user 提供的例子: 000010,20090410,20090814,2.59.2.21
            # 这种情况下 split(',') 只有 4 个部分: ['000010', '20090410', '20090814', '2.59.2.21']
            if len(parts) == 4 and '.' in parts[3]:
                # 尝试修复 '2.59.2.21' -> '2.59', '2.21'
                # 寻找中间的点
                p3 = parts[3]
                # 简单的启发式：找第二个点，或者看长度
                # 假设小数点后保留2位，则可能是 x.xx.y.yy
                # 让我们尝试把最后一个点前的部分作为 high，最后一个点后的部分作为 low? 不对
                # 应该是把中间那个点换成逗号
                # 让我们尝试从字符串中解析出两个浮点数
                import re
                matches = re.findall(r"(\d+\.\d+)", p3)
                if len(matches) == 2:
                    parts = parts[:3] + matches
        
        if len(parts) >= 5:
            try:
                code = parts[0].strip()
                start_date = parts[1].strip()
                end_date = parts[2].strip()
                box_high = float(parts[3])
                box_low = float(parts[4])
                
                tasks.append({
                    'code': code,
                    'start': start_date,
                    'end': end_date,
                    'high': box_high,
                    'low': box_low
                })
            except ValueError as e:
                print(f"行 {i+1} 解析错误: {line} - {e}")
                
    return tasks

def get_csv_path(code, stock_data_dir):
    """根据代码查找对应的CSV文件路径"""
    filename = f"{code}.csv"
    return os.path.join(stock_data_dir, filename)

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    real_box_path = os.path.join(base_dir, "data", "real", "real_box.txt")
    output_dir = os.path.join(base_dir, "data", "real")
    
    stock_data_dir = os.path.join(base_dir, "data", "stock_data")
    
    if not os.path.exists(real_box_path):
        print(f"错误: 找不到文件 {real_box_path}")
        return

    print(f"正在读取任务列表: {real_box_path}")
    tasks = parse_box_file(real_box_path)
    print(f"找到 {len(tasks)} 个任务")
    
    success_count = 0
    
    for task in tasks:
        code = task['code']
        start_str = task['start']
        end_str = task['end']
        
        # 1. 尝试从本地 CSV 读取
        csv_path = get_csv_path(code, stock_data_dir)
        df = None
        
        if csv_path and os.path.exists(csv_path):
            try:
                # 读取 CSV
                try:
                    df_local = pd.read_csv(csv_path, encoding='utf-8')
                except UnicodeDecodeError:
                    df_local = pd.read_csv(csv_path, encoding='gbk')
                    
                # 列名映射
                if 'Open' not in df_local.columns:
                    df_local = df_local.rename(columns=RENAME_MAP)
                
                # 检查日期列
                if 'Date' in df_local.columns and 'Open' in df_local.columns:
                    df_local['Date'] = pd.to_datetime(df_local['Date'])
                    
                    # 检查是否包含所需日期
                    # 简单检查：CSV 最早日期是否早于 start_date
                    start_date_dt = pd.to_datetime(start_str, format='%Y%m%d')
                    if df_local['Date'].min() <= start_date_dt:
                        df = df_local
                    else:
                        print(f"[{code}] 本地 CSV 日期范围不足 (最早: {df_local['Date'].min().date()}, 需要: {start_date_dt.date()})，将尝试从 TDX 获取...")
                
            except Exception as e:
                print(f"[{code}] 本地 CSV 读取失败: {e}")
        
        # 2. 如果本地读取失败或范围不足，尝试从 TDX 获取
        if df is None:
            print(f"[{code}] 正在从通达信获取历史数据...")
            # 转换 start 日期格式 YYYYMMDD -> YYYY-MM-DD
            start_dash = f"{start_str[:4]}-{start_str[4:6]}-{start_str[6:]}"
            df_tdx = fetch_data_from_tdx(code, start_dash)
            if df_tdx is not None:
                df = df_tdx
                print(f"[{code}] TDX 数据获取成功 ({len(df)} 条)")
            else:
                print(f"[{code}] TDX 数据获取失败")
        
        if df is None:
            print(f"[{code}] 无法获取有效数据，跳过")
            continue
            
        try:
            # 筛选日期范围
            start_date = pd.to_datetime(start_str, format='%Y%m%d')
            end_date = pd.to_datetime(end_str, format='%Y%m%d')
            
            # 筛选
            mask = (df['Date'] >= start_date) & (df['Date'] <= end_date)
            df_subset = df.loc[mask].copy()
            
            if df_subset.empty:
                print(f"[{code}] 指定日期范围内无数据 ({start_str} - {end_str})")
                continue
                
            # 添加箱体边界列
            df_subset['BoxHigh'] = task['high']
            df_subset['BoxLow'] = task['low']
            
            # 生成图片
            output_filename = f"{code}_{start_str}_{end_str}.png"
            output_path = os.path.join(output_dir, output_filename)
            
            title = f"{code} ({start_str}-{end_str}) Box: [{task['low']}, {task['high']}]"
            
            plot_candlestick(df_subset, output_path, title=title, show_box_bounds=True)
            print(f"[{code}] 生成成功: {output_filename}")
            success_count += 1
            
        except Exception as e:
            print(f"[{code}] 处理出错: {e}")
            import traceback
            traceback.print_exc()

    print(f"\n全部完成. 成功生成 {success_count} 张图片.")

if __name__ == "__main__":
    main()

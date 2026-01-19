import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta

def plot_candlestick(data, output_path, title="K-Line Chart", show_box_bounds=False):
    """
    绘制K线图并保存到文件
    
    参数:
    data: pandas.DataFrame, 必须包含 'Open', 'High', 'Low', 'Close' 列
          如果 show_box_bounds=True, 则必须包含 'BoxHigh' 和 'BoxLow' 列
    output_path: 保存图片的路径
    title: 图表标题
    show_box_bounds: 是否显示箱体上下沿 (黄色线)
    """
    # 确保 Date 列是 datetime 类型 (如果存在)
    if 'Date' in data.columns and not pd.api.types.is_datetime64_any_dtype(data['Date']):
        data['Date'] = pd.to_datetime(data['Date'])
        
    # 过滤掉无效交易日：
    # 1. 与前一天 OHLC 完全相同的行
    # 2. 当天 OHLC 相同 (一字板/无波动) 且 Close 与前一天 Close 一致
    cols_to_check = ['Open', 'High', 'Low', 'Close']
    if all(col in data.columns for col in cols_to_check):
        # 1. 完全重复
        is_duplicate = (data[cols_to_check] == data[cols_to_check].shift(1)).all(axis=1)
        
        # 2. 当天无波动 (O=H=L=C) 且收盘价未变
        is_flat_candle = (data['Open'] == data['Close']) & \
                         (data['High'] == data['Low']) & \
                         (data['Open'] == data['High'])
        
        is_close_unchanged = (data['Close'] == data['Close'].shift(1))
        
        is_no_trading = is_flat_candle & is_close_unchanged
        
        # 综合过滤条件
        should_filter = is_duplicate | is_no_trading
        
        # 保留有效行
        if should_filter.any():
            # print(f"过滤掉 {should_filter.sum()} 行无效数据")
            data = data[~should_filter].copy()
            # 重置索引，以免 x_indices 出现空洞
            data = data.reset_index(drop=True)

    # 创建图形和坐标轴
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # 设置背景网格
    ax.grid(True, linestyle='--', alpha=0.5)
    
    # 获取数据
    opens = data['Open'].values
    highs = data['High'].values
    lows = data['Low'].values
    closes = data['Close'].values
    
    # 计算每个柱子的宽度（这里稍微复杂一点，因为需要处理非连续交易日，但简单起见我们用索引）
    # 为了处理非连续日期（如周末），我们通常使用 range(len(data)) 作为 x 轴
    x_indices = np.arange(len(data))
    
    # 绘制K线
    # 涨：收盘 >= 开盘，红色
    # 跌：收盘 < 开盘，绿色
    # 中国股市惯例：红涨绿跌
    
    up = closes >= opens
    down = closes < opens
    
    # 颜色设置
    col_up = 'red'
    col_down = 'green'
    
    # 绘制影线 (High - Low)
    # 涨的影线
    ax.vlines(x_indices[up], lows[up], highs[up], color=col_up, linewidth=1)
    # 跌的影线
    ax.vlines(x_indices[down], lows[down], highs[down], color=col_down, linewidth=1)
    
    # 绘制实体 (Open - Close)
    # 涨的实体 (Close - Open)
    ax.bar(x_indices[up], closes[up] - opens[up], bottom=opens[up], color='white', edgecolor=col_up, width=0.6, linewidth=1)
    # 也可以填满红色： color=col_up
    # ax.bar(x_indices[up], closes[up] - opens[up], bottom=opens[up], color=col_up, edgecolor=col_up, width=0.6)
    
    # 跌的实体 (Open - Close)
    ax.bar(x_indices[down], closes[down] - opens[down], bottom=opens[down], color=col_down, edgecolor=col_down, width=0.6)
    
    # 绘制箱体上下沿
    if show_box_bounds and 'BoxHigh' in data.columns and 'BoxLow' in data.columns:
        ax.plot(x_indices, data['BoxHigh'], color='yellow', linestyle='-', linewidth=1.5, alpha=0.7, label='Box Top')
        ax.plot(x_indices, data['BoxLow'], color='yellow', linestyle='-', linewidth=1.5, alpha=0.7, label='Box Bottom')
        # ax.legend() # 如果不想显示图例可以注释掉
    
    # 不显示 X 轴时间标签
    ax.set_xticks([])
    
    # 设置标题和标签
    ax.set_title(title)
    ax.set_ylabel("Price")
    
    # 自动调整布局
    plt.tight_layout()
    
    # 确保输出目录存在
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    
    # 保存图片
    plt.savefig(output_path)
    plt.close()
    # print(f"K线图已保存至: {output_path}")

def generate_sample_data(days=30):
    """生成示例 OHLC 数据"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    dates = pd.date_range(start=start_date, end=end_date, freq='B') # 工作日
    n = len(dates)
    
    # 随机漫步生成价格
    base_price = 100
    prices = base_price + np.cumsum(np.random.randn(n))
    
    data = []
    for i in range(n):
        close_price = prices[i]
        # 随机生成开盘、最高、最低
        open_price = close_price + np.random.randn() * 0.5
        high_price = max(open_price, close_price) + abs(np.random.randn() * 0.5)
        low_price = min(open_price, close_price) - abs(np.random.randn() * 0.5)
        
        data.append({
            'Date': dates[i],
            'Open': open_price,
            'High': high_price,
            'Low': low_price,
            'Close': close_price
        })
        
    return pd.DataFrame(data)

if __name__ == "__main__":
    # 1. 生成数据
    print("生成示例数据...")
    df = generate_sample_data(50)
    print(df.head())
    
    # 2. 定义保存路径
    output_folder = "kline_charts"
    output_filename = "sample_kline.png"
    output_path = os.path.join(output_folder, output_filename)
    
    # 3. 绘制并保存
    plot_candlestick(df, output_path, title="Sample Stock K-Line")
    
    # 4. 测试不带 Date 列的情况
    print("测试不带 Date 列的数据...")
    df_no_date = df.drop(columns=['Date'])
    output_path_no_date = os.path.join(output_folder, "sample_kline_no_date.png")
    plot_candlestick(df_no_date, output_path_no_date, title="Sample Stock K-Line (No Date)")

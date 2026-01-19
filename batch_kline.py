import os
import glob
import pandas as pd
from plot_kline import plot_candlestick
from tqdm import tqdm
from concurrent.futures import ProcessPoolExecutor

# 全局变量，用于 worker 进程
RENAME_MAP = {
    '日期': 'Date',
    '开盘价': 'Open',
    '最高价': 'High',
    '最低价': 'Low',
    '收盘价': 'Close'
}

def process_single_file(args):
    """
    Worker function to process a single file.
    args: (csv_file, output_folder)
    返回: (bool, msg)
    """
    csv_file, output_folder = args
    try:
        # 读取CSV
        df = pd.read_csv(csv_file)
        
        # Check columns
        current_cols = df.columns
        mapped = False
        
        if all(col in current_cols for col in ['Open', 'High', 'Low', 'Close']):
            mapped = True
        else:
            df = df.rename(columns=RENAME_MAP)
            if all(col in df.columns for col in ['Open', 'High', 'Low', 'Close']):
                mapped = True
        
        if mapped:
            file_name = os.path.basename(csv_file)
            stock_code = os.path.splitext(file_name)[0]
            output_path = os.path.join(output_folder, f"{stock_code}.png")
            
            # 如果数据量太大，只取最近的200天
            if len(df) > 200:
                df_plot = df.tail(200).copy()
            else:
                df_plot = df.copy()
                
            plot_candlestick(df_plot, output_path, title=f"K-Line: {stock_code}")
            return True, None
        else:
            return False, f"列名不匹配: {current_cols}"
            
    except Exception as e:
        return False, f"文件 {os.path.basename(csv_file)} 错误: {str(e)}"

def process_folder(input_folder, output_folder):
    """
    处理指定文件夹中的所有CSV文件，生成K线图（多进程并行版）
    """
    # 确保输出文件夹存在
    os.makedirs(output_folder, exist_ok=True)
    
    # 获取所有csv文件
    csv_files = glob.glob(os.path.join(input_folder, "*.csv"))
    
    print(f"开始处理 {input_folder}，共 {len(csv_files)} 个文件 (多进程加速)...")
    
    # 准备任务参数
    tasks = [(f, output_folder) for f in csv_files]
    
    success_count = 0
    fail_count = 0
    
    # 使用 ProcessPoolExecutor 进行并行处理
    # max_workers 默认是 CPU 核心数，这对绘图这种 CPU 密集型任务通常是最佳的
    with ProcessPoolExecutor() as executor:
        # 使用 tqdm 显示进度条
        results = list(tqdm(executor.map(process_single_file, tasks), total=len(tasks), unit="img"))
    
    # 统计结果
    for success, msg in results:
        if success:
            success_count += 1
        else:
            fail_count += 1
            # 可以选择打印错误信息，但为了不刷屏，这里暂时注释掉
            # if msg: print(msg)
            
    print(f"处理完成: {input_folder}")
    print(f"成功: {success_count}, 失败: {fail_count}")

if __name__ == "__main__":
    # 定义输入和输出路径
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    
    sh_input = os.path.join(data_dir, "stock_data")
    # sz_input = os.path.join(data_dir, "sz_csv") # removed
    
    output_dir = os.path.join(base_dir, "kline_charts")
    # sz_output = os.path.join(base_dir, "kline_charts", "sz") # removed
    
    # 处理 Stock Data 数据
    if os.path.exists(sh_input):
        process_folder(sh_input, output_dir)
    else:
        print(f"文件夹不存在: {sh_input}")

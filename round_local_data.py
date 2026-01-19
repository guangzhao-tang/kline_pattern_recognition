
import pandas as pd
import os
import glob

def process_local_files():
    data_dir = r'c:\code\day_to_scv\data\stock_data'
    
    # 获取所有csv文件
    csv_files = glob.glob(os.path.join(data_dir, "*.csv"))
    total_files = len(csv_files)
    
    print(f"找到 {total_files} 个文件，开始处理...")
    
    for i, file_path in enumerate(csv_files):
        try:
            # 读取csv
            df = pd.read_csv(file_path)
            
            # 确保包含OHLC列
            ohlc_cols = ['Open', 'High', 'Low', 'Close']
            if not all(col in df.columns for col in ohlc_cols):
                print(f"跳过 {os.path.basename(file_path)}: 缺少OHLC列")
                continue
                
            # 四舍五入保留2位小数
            # 使用 round() 方法，它是标准的四舍五入（注意：numpy/pandas的round在.5时是偶数优先，但通常金融数据足够）
            # 如果需要严格的四舍五入（0.5向上），可能需要自定义函数，但通常 df.round(2) 足够满足需求
            df[ohlc_cols] = df[ohlc_cols].round(2)
            
            # 如果 Volume 和 Amount 也需要处理，视情况而定
            # 通常 Volume 是整数，Amount 是金额
            if 'Amount' in df.columns:
                 df['Amount'] = df['Amount'].round(2)
            
            # 覆盖保存
            df.to_csv(file_path, index=False)
            
            if i % 100 == 0:
                print(f"进度: {i}/{total_files}")
                
        except Exception as e:
            print(f"处理 {os.path.basename(file_path)} 失败: {e}")

    print("所有文件处理完成。")

if __name__ == "__main__":
    process_local_files()

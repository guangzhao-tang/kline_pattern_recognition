import os
import glob
from datetime import datetime

def get_latest_batch_dir(base_dir):
    """
    找到最新的 batch 文件夹
    """
    batch_dirs = glob.glob(os.path.join(base_dir, "batch_*"))
    if not batch_dirs:
        return None
    # 按创建时间排序，最新的在最后
    batch_dirs.sort(key=os.path.getmtime)
    return batch_dirs[-1]

def clean_dataset():
    # 1. 确定数据根目录
    base_dir = os.path.dirname(os.path.abspath(__file__))
    box_data_dir = os.path.join(base_dir, "data", "generate_data", "box")
    
    # 2. 获取最新的批次目录
    latest_batch_dir = get_latest_batch_dir(box_data_dir)
    if not latest_batch_dir:
        print("未找到任何生成的数据批次 (data/generate_data/box/batch_*)")
        return

    print(f"正在处理最新批次: {latest_batch_dir}")
    
    csv_dir = os.path.join(latest_batch_dir, "csv")
    img_dir = os.path.join(latest_batch_dir, "images")
    
    if not os.path.exists(csv_dir) or not os.path.exists(img_dir):
        print("目录结构不完整 (缺少 csv 或 images 文件夹)")
        return

    # 3. 获取所有 CSV 文件
    csv_files = [f for f in os.listdir(csv_dir) if f.endswith('.csv')]
    
    deleted_count = 0
    kept_count = 0
    
    print(f"开始同步... (以 images 文件夹为准)")
    
    for csv_file in csv_files:
        # 构造对应的图片文件名
        # CSV: 0001_box_xxx.csv -> IMG: 0001_box_xxx.png
        img_filename = csv_file.replace('.csv', '.png')
        img_path = os.path.join(img_dir, img_filename)
        csv_path = os.path.join(csv_dir, csv_file)
        
        # 4. 检查图片是否存在
        if not os.path.exists(img_path):
            # 图片不存在 (已被用户删除)，则删除对应的 CSV
            try:
                os.remove(csv_path)
                print(f"[删除] {csv_file} (因图片不存在)")
                deleted_count += 1
            except Exception as e:
                print(f"[错误] 删除 {csv_file} 失败: {e}")
        else:
            kept_count += 1
            
    print("-" * 30)
    print(f"清理完成!")
    print(f"保留样本: {kept_count}")
    print(f"删除样本: {deleted_count}")
    print("-" * 30)

if __name__ == "__main__":
    clean_dataset()

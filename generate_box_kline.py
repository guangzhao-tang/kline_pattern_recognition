import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import concurrent.futures
import multiprocessing
from plot_kline import plot_candlestick

# ================= 自定义参数区域 =================
# 随机范围设置
AMPLITUDE_RANGE = (0.10, 0.30)  # 振幅范围
DURATION_RANGE = (50, 150)      # 天数范围
BASE_PRICE = 100.0     # 基准价格
GENERATE_COUNT = 100     # 生成图片的数量
MAX_ATTEMPTS = 500     # 每个样本最大尝试生成次数
SHOW_BOX_BOUNDS = True # 是否在图中显示箱体上下沿 (黄色线)
# =================================================

def generate_box_data(
    start_price=10.0, 
    amplitude=0.15,     # 振幅 (例如 0.15 代表 15% 的波动范围)
    duration=60,        # 持续时间 (K线数量)
    volatility=0.02     # 波动率 (每日波动的剧烈程度)
):
    """
    生成箱体震荡的 K 线数据
    
    参数:
    start_price: 初始价格
    amplitude: 箱体振幅 (High_max - Low_min) / start_price
    duration: 生成的 K 线数量
    volatility: 每日价格变动的标准差比例
    """
    
    # 计算箱体的上下轨
    half_range = (start_price * amplitude) / 2
    upper_bound = start_price + half_range
    lower_bound = start_price - half_range
    
    # print(f"生成箱体数据: 价格区间 [{lower_bound:.2f}, {upper_bound:.2f}], 振幅 {amplitude:.1%}, 长度 {duration}")
    
    data = []
    
    # 初始状态
    # 强制初始价格在边界附近
    start_pos = np.random.choice(['top', 'bottom'])
    if start_pos == 'top':
        current_price = upper_bound * (1 - np.random.uniform(0, 0.01))
    else:
        current_price = lower_bound * (1 + np.random.uniform(0, 0.01))
        
    # 模拟从过去到现在的时间
    current_date = datetime.now() - timedelta(days=duration)
    
    # 动态波动率状态
    # current_vol_factor: 1.0 = 正常, <1.0 = 震荡/平静, >1.0 = 活跃/趋势
    current_vol_factor = 1.0
    
    # 记录在边界附近的连续天数
    boundary_stay_days = 0
    
    for i in range(duration):
        # 0. 动态波动率切换 (Regime Switching)
        # 有一定概率改变市场状态
        if np.random.random() < 0.05: # 5% 概率切换
            rand_val = np.random.random()
            if rand_val < 0.4:
                current_vol_factor = 0.5 # 平静期 (易于中部震荡)
            elif rand_val < 0.7:
                current_vol_factor = 1.0 # 正常期
            else:
                current_vol_factor = 1.5 # 活跃期 (易于冲击边界)
        
        # 应用波动率因子
        current_step_volatility = volatility * current_vol_factor
        
        # 兼容旧逻辑变量
        touch_threshold = 0.02 
        is_near_upper = current_price >= upper_bound * (1 - touch_threshold)
        is_near_lower = current_price <= lower_bound * (1 + touch_threshold)
        
        # 记录在边界附近的持续时间
        if is_near_upper or is_near_lower:
            boundary_stay_days += 1
        else:
            boundary_stay_days = 0
            
        # 计算基于停留时间的"排斥力"
        # 停留越久，排斥力越大 (mean_shift 偏离 0)，从而降低继续停留在边界的概率
        mean_shift = 0
        if boundary_stay_days > 0:
            # 排斥力度系数：每天增加 0.2 倍波动率的排斥倾向
            # 例如：波动率 0.02，第1天偏 0.004，第5天偏 0.02 (1个标准差)
            repulsion_strength = boundary_stay_days * volatility * 0.2
            if is_near_upper:
                mean_shift = -repulsion_strength
            elif is_near_lower:
                mean_shift = repulsion_strength
        
        # 1. 随机漫步生成收盘价
        # 使用正态分布生成每日涨跌幅，叠加排斥力
        change_pct = np.random.normal(mean_shift, current_step_volatility)
        next_price = current_price * (1 + change_pct)
        
        # 2. 边界处理 (新增概率分歧：直接回落 vs 软反弹)
        if next_price > upper_bound:
            # 突破上轨
            if np.random.random() < 0.5:
                # 50% 概率：直接回落 (Hard Rebound)
                # 强力反弹，幅度较大，均值为 2倍波动率，确保脱离边界区域
                rebound = abs(np.random.normal(start_price * current_step_volatility * 2.5, start_price * current_step_volatility * 0.5))
                # 设定最小回撤幅度，避免随机数过小
                rebound = max(rebound, start_price * current_step_volatility * 1.5)
            else:
                # 50% 概率：软反弹与震荡 (Soft Rebound)
                # 随机回撤一定幅度，可能粘在边上，也可能只是轻微回调
                # 幅度：0 到 0.5倍波动率
                rebound = abs(np.random.normal(0, start_price * current_step_volatility * 0.5))
            
            next_price = upper_bound - rebound
            
        elif next_price < lower_bound:
            # 跌破下轨
            if np.random.random() < 0.5:
                # 50% 概率：直接回升 (Hard Rebound)
                rebound = abs(np.random.normal(start_price * current_step_volatility * 2.5, start_price * current_step_volatility * 0.5))
                rebound = max(rebound, start_price * current_step_volatility * 1.5)
            else:
                # 50% 概率：软反弹与震荡
                rebound = abs(np.random.normal(0, start_price * current_step_volatility * 0.5))
                
            next_price = lower_bound + rebound
            
        close_price = next_price
        
        # 3. 生成 OHLC 其他价格
        # 开盘价
        open_price = current_price * (1 + np.random.normal(0, current_step_volatility * 0.2))
        
        # 确保 High 和 Low 包含 Open 和 Close
        body_max = max(open_price, close_price)
        body_min = min(open_price, close_price)
        
        # 生成影线
        # 生成基础影线
        high_price = body_max + abs(np.random.normal(0, start_price * current_step_volatility * 0.4))
        low_price = body_min - abs(np.random.normal(0, start_price * current_step_volatility * 0.4))
        
        # 接触点增强逻辑：如果收盘价在边界附近，强制让影线触碰边界
        if is_near_upper:
            # 有较大概率让 High 碰到甚至轻微突破 BoxHigh
            if np.random.random() < 0.7:
                 high_price = max(high_price, upper_bound * np.random.uniform(0.995, 1.005))
        
        if is_near_lower:
            # 有较大概率让 Low 碰到甚至轻微突破 BoxLow
            if np.random.random() < 0.7:
                low_price = min(low_price, lower_bound * np.random.uniform(0.995, 1.005))

        # 最终约束
        # 限制 High 不会突破太离谱
        if high_price > upper_bound * 1.02: 
             high_price = upper_bound * 1.02
        # 限制 Low 不会突破太离谱
        if low_price < lower_bound * 0.98:
             low_price = lower_bound * 0.98
             
        # 逻辑一致性修正
        if high_price < body_max: high_price = body_max
        if low_price > body_min: low_price = body_min
        
        item = {
            'Date': current_date,
            'Open': round(open_price, 2),
            'High': round(high_price, 2),
            'Low': round(low_price, 2),
            'Close': round(close_price, 2),
            'BoxHigh': round(upper_bound, 2),
            'BoxLow': round(lower_bound, 2)
        }
        data.append(item)
        
        # 更新状态
        current_price = close_price
        current_date += timedelta(days=1)
        
    return pd.DataFrame(data)

def validate_box_structure(df) -> (bool, str):
    """
    验证生成的K线是否符合箱体结构要求
    要求：
    1. 相离超过10天的最高点和次高点，差距不超过3%
    2. 相离超过10天的最低点和次低点，差距不超过3%
    - 接触箱体上下沿（2%范围内）的点位数是否足够多（例如至少3个）
    """
    # 获取箱体边界 (从第一行获取，假设固定)
    box_high = df.iloc[0]['BoxHigh']
    box_low = df.iloc[0]['BoxLow']
    
    # 统计接触点数量
    upper_touches = df[df['High'] >= box_high * 0.98]
    lower_touches = df[df['Low'] <= box_low * 1.02]
    
    touch_info = f"上轨接触: {len(upper_touches)}, 下轨接触: {len(lower_touches)}"
    
    # 简单的数量检查 (可选，根据用户'尽量多'的要求，如果不满足可以重试)
    if len(upper_touches) < 3 or len(lower_touches) < 3:
        return False, f"接触点不足 ({touch_info})"

    # 1. 验证高点结构
    sorted_high = df.sort_values('High', ascending=False)
    highest = sorted_high.iloc[0]
    
    second_highest = None
    for idx in range(1, len(sorted_high)):
        candidate = sorted_high.iloc[idx]
        # 检查时间间隔 (索引差的绝对值)
        idx_diff = abs(df.index.get_loc(highest.name) - df.index.get_loc(candidate.name))
        if idx_diff > 5:
            second_highest = candidate
            break
            
    if second_highest is None:
        return False, "未找到符合时间间隔要求的次高点"
        
    # 计算差距
    high_diff_pct = abs(highest['High'] - second_highest['High']) / highest['High']
    if high_diff_pct > 0.03:
        return False, f"高点差距过大: {high_diff_pct:.2%} (>3%)"

    # 2. 验证低点结构
    sorted_low = df.sort_values('Low', ascending=True)
    lowest = sorted_low.iloc[0]
    
    second_lowest = None
    for idx in range(1, len(sorted_low)):
        candidate = sorted_low.iloc[idx]
        idx_diff = abs(df.index.get_loc(lowest.name) - df.index.get_loc(candidate.name))
        if idx_diff > 10:
            second_lowest = candidate
            break
            
    if second_lowest is None:
        return False, "未找到符合时间间隔要求的次低点"
        
    low_diff_pct = abs(lowest['Low'] - second_lowest['Low']) / lowest['Low']
    if low_diff_pct > 0.03:
        return False, f"低点差距过大: {low_diff_pct:.2%} (>3%)"
        
    # 3. 验证结束价格 (必须在边界附近 5% 范围内)
    last_row = df.iloc[-1]
    last_close = last_row['Close']
    
    # 检查是否接近上轨
    dist_to_upper = abs(last_close - box_high) / box_high
    # 检查是否接近下轨
    dist_to_lower = abs(last_close - box_low) / box_low
    
    # 只要满足其中一个即可
    if dist_to_upper > 0.05 and dist_to_lower > 0.05:
        return False, f"结束价格未位于边界附近 (上距:{dist_to_upper:.1%}, 下距:{dist_to_lower:.1%})"
        
    return True, f"验证通过. {touch_info}"

def process_task(args):
    """
    单个生成任务的处理函数
    """
    csv_dir, img_dir, amp_range, dur_range, base_price, max_attempts, show_box, idx = args
    
    attempts = 0
    while attempts < max_attempts:
        attempts += 1
        
        # 随机参数
        current_amplitude = np.random.uniform(amp_range[0], amp_range[1])
        current_duration = np.random.randint(dur_range[0], dur_range[1] + 1)
        
        # 尝试生成
        df = generate_box_data(
            start_price=base_price, 
            amplitude=current_amplitude, 
            duration=current_duration,
            volatility=0.02
        )
        
        # 校验数据
        is_valid, reason = validate_box_structure(df)
        
        if is_valid:
            # 生成唯一ID (使用uuid确保多进程下不冲突)
            import uuid
            file_id = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}"
            
            # 保存 CSV (文件名增加序号前缀，方便排序)
            # 使用 idx+1 作为序号，保留4位数字 (例如 0001_box_...)
            prefix = f"{idx+1:04d}"
            csv_filename = os.path.join(csv_dir, f"{prefix}_box_{file_id}.csv")
            df.to_csv(csv_filename, index=False)
            
            # 保存图片
            img_filename = os.path.join(img_dir, f"{prefix}_box_{file_id}.png")
            title = f"Box: Amp={current_amplitude:.1%}, Len={current_duration} (Idx={idx+1})"
            
            try:
                plot_candlestick(df, img_filename, title=title, show_box_bounds=show_box)
                return True, f"[{prefix}] Amp={current_amplitude:.1%}, Len={current_duration} | ID: {file_id}"
            except Exception as e:
                # 绘图失败则重试
                continue
    
    return False, f"Max attempts reached for idx {idx}"

if __name__ == "__main__":
    
    # 确定输出根目录
    base_dir = os.path.dirname(os.path.abspath(__file__))
    root_output_dir = os.path.join(base_dir, "data", "generate_data", "box")
    
    # 为本次运行创建一个带时间戳的新文件夹
    batch_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    current_batch_dir = os.path.join(root_output_dir, f"batch_{batch_timestamp}")
    
    # 创建 CSV 和 Image 子目录
    csv_dir = os.path.join(current_batch_dir, "csv")
    img_dir = os.path.join(current_batch_dir, "images")
    
    os.makedirs(csv_dir, exist_ok=True)
    os.makedirs(img_dir, exist_ok=True)
    
    print(f"本次任务输出目录: {current_batch_dir}")
    print(f"准备生成 {GENERATE_COUNT} 张符合校验规则的箱体K线图...")
    
    # 使用多进程加速
    max_workers = min(os.cpu_count() or 4, GENERATE_COUNT)
    print(f"启动 {max_workers} 个进程进行并行生成...")
    
    success_count = 0
    
    # 准备任务列表
    # 我们一次性提交 GENERATE_COUNT 个任务
    # 如果部分任务失败 (返回 False)，我们在循环中补交任务，直到达到目标数量
    
    with concurrent.futures.ProcessPoolExecutor(max_workers=max_workers) as executor:
        # 使用字典映射 future 到对应的 index，以便失败时重试同一个 index
        future_to_idx = {}
        
        # 初始提交
        for i in range(GENERATE_COUNT):
            task_args = (csv_dir, img_dir, AMPLITUDE_RANGE, DURATION_RANGE, BASE_PRICE, MAX_ATTEMPTS, SHOW_BOX_BOUNDS, i)
            future = executor.submit(process_task, task_args)
            future_to_idx[future] = i
            
        # 监听结果
        while future_to_idx:
            # 获取所有未完成的 futures
            current_futures = list(future_to_idx.keys())
            done, _ = concurrent.futures.wait(current_futures, return_when=concurrent.futures.FIRST_COMPLETED)
            
            for future in done:
                idx = future_to_idx.pop(future) # 获取并移除该 future 的 index
                
                try:
                    success, msg = future.result()
                    if success:
                        success_count += 1
                        print(f"[成功 {success_count}/{GENERATE_COUNT}] {msg}")
                    else:
                        # 失败了，使用相同的 idx 重新提交
                        # print(f"任务失败 (Idx={idx}), 重新提交: {msg}")
                        task_args = (csv_dir, img_dir, AMPLITUDE_RANGE, DURATION_RANGE, BASE_PRICE, MAX_ATTEMPTS, SHOW_BOX_BOUNDS, idx)
                        new_future = executor.submit(process_task, task_args)
                        future_to_idx[new_future] = idx
                        
                except Exception as e:
                    print(f"进程异常 (Idx={idx}): {e}")
                    # 异常也补交
                    task_args = (csv_dir, img_dir, AMPLITUDE_RANGE, DURATION_RANGE, BASE_PRICE, MAX_ATTEMPTS, SHOW_BOX_BOUNDS, idx)
                    new_future = executor.submit(process_task, task_args)
                    future_to_idx[new_future] = idx
            
            # 理论上只要 future_to_idx 空了就完成了
            if not future_to_idx:
                break
                
    print(f"全部完成！已生成 {success_count} 组数据。")
    print(f"CSV 路径: {csv_dir}")
    print(f"图片路径: {img_dir}")

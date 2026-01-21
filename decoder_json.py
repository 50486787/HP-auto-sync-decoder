import sys
import os
import base64
import json
import re
from io import BytesIO
from PIL import Image  # 必须安装 Pillow 库 (pip install Pillow)
import glob

# --- 配置 ---
FRAME_EXTENSION = ".png"


# 已移除 DEFAULT_OUTPUT_DIR_NAME，确保不默认使用 ALL_DECODED_FRAMES
# ------------------

def get_base_name_prefix(file_path):
    """从文件名中提取第一个下划线 _ 之前的部分。"""
    file_name = os.path.basename(file_path)
    # 去掉扩展名
    base_name = os.path.splitext(file_name)[0]
    # 查找第一个下划线
    if '_' in base_name:
        # split('_', 1) 确保只在第一个下划线处分割，取第一部分
        return base_name.split('_', 1)[0]
    return base_name  # 如果没有下划线，返回完整文件名


def decode_json_to_frames_only(json_file_path, base_output_dir):
    """
    【JSON模式】主逻辑：读取 JSON，解码所有 Base64 图像，并保存到指定的总输出文件夹。

    参数:
        json_file_path (str): 单个 JSON 文件的路径。
        base_output_dir (str): 所有解码帧将被保存到的统一文件夹路径。
    """

    # 1. 检查 JSON 文件
    if not os.path.isfile(json_file_path):
        print(f"ERROR: JSON file not found: {json_file_path}")
        return 0

    # 2. 读取和解析 JSON
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError:
        print(f"ERROR: 无法解析 JSON 文件: {json_file_path}")
        return 0
    except Exception as e:
        print(f"读取文件时发生错误: {e}")
        return 0

    # 3. 确保总输出目录存在
    os.makedirs(base_output_dir, exist_ok=True)

    print(f"Processing JSON: {os.path.basename(json_file_path)}")

    # 4. 解码并保存图像
    decoded_count = 0

    # 排序逻辑：按键名中的数字排序
    try:
        # 使用正则表达式提取键名末尾的数字，进行排序
        sorted_keys = sorted(data.keys(),
                             key=lambda k: int(re.findall(r'(\d+)$', k)[0]) if re.findall(r'(\d+)$', k) else -1)
    except Exception:
        # 保险措施：按字母顺序排序
        sorted_keys = sorted(data.keys())

    for key in sorted_keys:
        item_data = data.get(key)

        if isinstance(item_data, dict) and 'base64' in item_data and 'format' in item_data:
            base64_string = item_data['base64']

            try:
                # 检查键名中的数字是否为负
                try:
                    if int(re.findall(r'-?\d+', key)[-1]) < 0:
                        # 匹配数字部分，判断是否是负数
                        print(f"WARNING: 跳过负数编号帧: {key}")
                        continue
                except Exception:
                    pass

                # 构造文件名 (例如 image_0000.png)
                output_filename = f"{key}{FRAME_EXTENSION}"
                output_path = os.path.join(base_output_dir, output_filename)

                # Base64 解码
                image_data = base64.b64decode(base64_string)
                image_stream = BytesIO(image_data)

                # Pillow 打开和保存
                img = Image.open(image_stream)
                img.save(output_path, format="PNG")
                decoded_count += 1

            except Exception as e:
                print(f"WARNING: Decoding or saving frame {key} failed: {e}")
                continue

    print(f"  -> Successfully decoded {decoded_count} frames.")

    return decoded_count


# ==================================================
# 主执行逻辑
# ==================================================
if __name__ == "__main__":

    # 检查 Pillow 库
    try:
        # 尝试导入，如果失败则会抛出 ImportError
        from PIL import Image
    except ImportError:
        print("FATAL ERROR: PIL (Pillow) library is required but not found. Please run: pip install Pillow")
        sys.exit(1)

    # **** 参数检查 ****
    if len(sys.argv) < 3:
        print("ERROR: Missing arguments.")
        print("Usage 1 (单个JSON): python decoder_json.py json [path/to/file.json] [optional/output/dir]")
        print("Usage 2 (多个JSON): python decoder_json.py json [path/to/json_folder] [optional/output/dir]")
        sys.exit(1)

    mode = sys.argv[1].lower()
    input_path = sys.argv[2]

    # 确定最终的总输出目录
    input_is_file = os.path.isfile(input_path)

    if len(sys.argv) >= 4:
        # 优先级 1: 用户指定了输出目录 (如果 Powershell 脚本传了第4个参数)
        final_output_dir = sys.argv[3]

    elif input_is_file:
        # 优先级 2: 处理单个文件且没有第4个参数时 (Powershell 脚本的调用方式)
        json_dir = os.path.dirname(input_path)

        # **** 核心修复逻辑：动态计算文件夹名 ****
        prefix = get_base_name_prefix(input_path)
        final_output_dir_name = f"{prefix}_DECODED_FRAMES"
        final_output_dir = os.path.join(json_dir, final_output_dir_name)

    elif os.path.isdir(input_path):
        # 优先级 3: 处理文件夹时
        final_output_dir_name = "BATCH_DECODED_FRAMES"
        final_output_dir = os.path.join(input_path, final_output_dir_name)
    else:
        # 最后的保险
        final_output_dir = "DECODED_FRAMES"

    if mode == 'json':

        json_files = []
        if input_is_file and input_path.lower().endswith('.json'):
            # 模式 1: 处理单个文件
            json_files = [input_path]
        elif os.path.isdir(input_path):
            # 模式 2: 处理文件夹
            json_files = sorted(glob.glob(os.path.join(input_path, "*.json")))
        else:
            print(
                f"ERROR: Invalid path for 'json' mode. Must be a JSON file or a folder containing JSON files: {input_path}")
            sys.exit(1)

        if not json_files:
            print(f"WARNING: No JSON files found to process in the specified path: {input_path}")
            sys.exit(0)

        total_frames_decoded = 0
        print(f"Target Output Directory: {final_output_dir}")
        print("--- Starting Batch Decode ---")

        # 批量处理所有 JSON 文件
        for json_file in json_files:
            decoded_count = decode_json_to_frames_only(json_file, final_output_dir)
            total_frames_decoded += decoded_count

        print("--- Batch Decode Complete ---")
        print(f"TOTAL FRAMES DECODED: {total_frames_decoded} frames saved to {final_output_dir}")

    else:
        print(f"ERROR: Invalid mode. Please use 'json' mode.")
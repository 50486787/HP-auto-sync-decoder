import sys
import os
import base64
import cv2
import glob
import numpy as np
import shutil 
import subprocess 

# --- 配置 ---
FRAME_EXTENSION = ".png"
OUTPUT_VIDEO_EXTENSION = ".mp4"
FRAME_RATE = 25

# FFmpeg 质量设置：CRF 18 是高质量，23 是默认质量。

FFMPEG_CRF = 18
# ------------------

def decode_base64_to_image(input_txt_path):
    """
    【文件模式】或【文件夹模式】下的通用解码函数。
    解码单个 TXT 文件为 PNG 图片。
    """
    try:
        with open(input_txt_path, 'r') as f:
            base64_string = f.read().strip()
            
        if not base64_string:
            print(f"Error: TXT file is empty or contains no data: {os.path.basename(input_txt_path)}")
            return False

        image_data = base64.b64decode(base64_string)
        
        base_name = os.path.splitext(input_txt_path)[0]
        output_path = base_name + FRAME_EXTENSION
        
        with open(output_path, 'wb') as f:
            f.write(image_data)
        
        print(f"SUCCESS: Decoded {os.path.basename(input_txt_path)} to {os.path.basename(output_path)}")
        return True
    
    except Exception as e:
        print(f"ERROR processing {os.path.basename(input_txt_path)}: {e}")
        return False

def get_start_frame_number(folder_path, extension):
    """
    查找文件夹中第一个帧的数字索引，用于 FFmpeg 的 -start_number。
    """
    all_frames = sorted(glob.glob(os.path.join(folder_path, f"*{extension}")))
    if not all_frames:
        return 0 # 如果没有找到帧，返回 0
        
    first_frame_name = os.path.basename(all_frames[0])
    # 假设文件名格式是 PREFIX_NNNN.EXT
    # 提取数字部分 (例如从 "ComfyUI_0008.png" 提取 "0008")
    try:
        # 使用正则表达式更精确，但我们依靠命名约定：最后4位数字
        number_part = first_frame_name[-len(extension)-4:-len(extension)]
        return int(number_part)
    except Exception:
        # 如果提取失败，保险起见返回 0
        print("Warning: Could not automatically determine start frame number. Starting at 0.")
        return 0


def combine_frames_to_video_ffmpeg(folder_path, output_video_path):
    """
    使用 FFmpeg 将文件夹内的所有 PNG 帧合并为高质量 H.264 视频。
    """
    video_name = os.path.basename(output_video_path)
    
    # 1. 动态获取 FFmpeg 起始编号
    start_number = get_start_frame_number(folder_path, FRAME_EXTENSION)

    # 2. 获取 FFmpeg 输入文件通配符
    first_frame = glob.glob(os.path.join(folder_path, f"*{FRAME_EXTENSION}"))
    if not first_frame:
        print("Error: No PNG frames found for FFmpeg processing.")
        return

    # 移除文件名末尾的 '_NNNN.EXT' 部分，得到 ComfyUI_
    base_prefix = os.path.splitext(os.path.basename(first_frame[0]))[0][:-4] 

    # FFmpeg 的输入格式是 'ComfyUI_%04d.png'
    input_pattern = f"{base_prefix}%04d{FRAME_EXTENSION}"

    print(f"Starting FFmpeg video merge for: {video_name} (CRF {FFMPEG_CRF}) from frame {start_number}")
    
    try:
        original_cwd = os.getcwd()
        os.chdir(folder_path) # 切换到帧所在的目录，简化路径问题
        
        # 核心修正：添加 '-start_number' 参数
        simple_command = [
            'ffmpeg',
            '-y', 
            '-framerate', str(FRAME_RATE),
            '-start_number', str(start_number), # <-- 关键修正
            '-i', input_pattern, 
            '-c:v', 'libx264',
            '-crf', str(FFMPEG_CRF),
            '-pix_fmt', 'yuv420p',
            output_video_path # 必须使用完整输出路径
        ]
        
        result = subprocess.run(simple_command, check=True, capture_output=True, text=True)
        os.chdir(original_cwd) 
        
        print(f"SUCCESS: Video saved to {output_video_path}")
        
    except subprocess.CalledProcessError as e:
        print(f"ERROR: FFmpeg failed to merge video: {e}")
        print("FFmpeg Error Output:\n", e.stderr)
        os.chdir(original_cwd) 
    except FileNotFoundError:
        print("ERROR: FFmpeg executable not found. Make sure it's installed and added to the system PATH.")
        os.chdir(original_cwd) 
        
def decode_and_combine_frames(folder_path):
    """【文件夹模式】主逻辑：解码 Base64 帧，合并为视频，并执行清理。"""
    txt_files_to_process = sorted(glob.glob(os.path.join(folder_path, "*.txt")))
    
    # 1. 解码所有 TXT 帧为 PNG
    for input_txt_path in txt_files_to_process:
        decode_base64_to_image(input_txt_path) 
        
    # 2. 合并视频
    video_name = os.path.basename(folder_path) + OUTPUT_VIDEO_EXTENSION
    output_video_path = os.path.join(os.path.dirname(folder_path), video_name)
    
    combine_frames_to_video_ffmpeg(folder_path, output_video_path)
    
    # 3. 清理：删除生成的 PNG 帧，保留 TXT 帧和父文件夹
    try:
        for item_path in glob.glob(os.path.join(folder_path, f"*{FRAME_EXTENSION}")):
            os.remove(item_path)
            
        print(f"Cleaned up intermediate PNG files in folder: {os.path.basename(folder_path)}")
    except Exception as e:
        print(f"Warning: Could not fully clean up files in folder {os.path.basename(folder_path)}: {e}")


# ==================================================
# 主执行逻辑：根据模式执行
# ==================================================
if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("ERROR: Missing arguments. Usage: python decoder.py [file|folder] [path]")
        sys.exit(1)

    mode = sys.argv[1].lower() 
    path = sys.argv[2]         

    if mode == 'file' and os.path.isfile(path):
        decode_base64_to_image(path)
        
    elif mode == 'folder' and os.path.isdir(path):
        decode_and_combine_frames(path)
        
    else:
        print(f"ERROR: Invalid mode ('{mode}') or path does not exist: {path}")
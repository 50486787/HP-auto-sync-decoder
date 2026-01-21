import os
import argparse
import numpy as np
from PIL import Image


# =================================================================================
# 核心解码逻辑 (Core Decoding Logic) - 无变化
# =================================================================================

def _extract_binary_from_lsb(image_array: np.ndarray) -> str:
    """从图片的LSB中高效地提取二进制字符串。"""
    try:
        height, width, channels = image_array.shape
        start_row, end_row = int(height * 0.20), height - int(height * 0.20)
        relevant_pixels = image_array[start_row:end_row, :, :].flatten()
        lsb_bits = relevant_pixels & 1

        if len(lsb_bits) < 32: return ""

        header_len_binary = "".join(lsb_bits[:32].astype(str))
        header_len = int(header_len_binary, 2)

        total_bits_needed = 32 + header_len * 8
        if len(lsb_bits) < total_bits_needed:
            print("警告：图像中包含的数据不完整或已损坏。")
            return ""

        return "".join(lsb_bits[:total_bits_needed].astype(str))
    except (ValueError, IndexError) as e:
        print(f"提取二进制数据时出错: {e}")
        return ""


def _binary_to_bytes(binary_string: str) -> bytes:
    """将二进制字符串转换为字节串。"""
    return int(binary_string, 2).to_bytes((len(binary_string) + 7) // 8, byteorder='big')


def decode_from_image_array(image_array: np.ndarray) -> tuple[bytes | None, str | None]:
    """从Numpy图像数组中解码隐藏的文件数据。"""
    try:
        if image_array.ndim != 3 or image_array.shape[2] not in [3, 4]:
            print("错误：输入图像必须是3通道(RGB)或4通道(RGBA)。")
            return None, None

        if image_array.shape[2] == 4:
            image_array = image_array[:, :, :3]

        binary_data = _extract_binary_from_lsb(image_array)
        if not binary_data:
            print("错误：未能从图像中提取有效的二进制数据。")
            return None, None

        header_len = int(binary_data[:32], 2)
        header_binary = binary_data[32: 32 + header_len * 8]
        header_bytes = _binary_to_bytes(header_binary)

        ext_len = header_bytes[0]
        ext_start = 1
        ext_end = ext_start + ext_len
        file_extension = header_bytes[ext_start:ext_end].decode('utf-8', errors='ignore')

        file_data = header_bytes[ext_end + 4:]

        return file_data, file_extension
    except Exception as e:
        print(f"核心解码过程中发生严重错误: {e}")
        return None, None


# =================================================================================
# 主程序入口 (Main Execution) - 路径和文件名处理逻辑已更新
# =================================================================================

def main():
    # 更新了描述信息，去掉了不再需要的 -o/--output 参数
    parser = argparse.ArgumentParser(
        description="从加密图片中解码隐藏文件。解码后的文件将与原图片同名，并保存在源图片目录下的 'decode' 文件夹中。")
    parser.add_argument("input_image", help="包含隐藏文件的输入图片路径。")

    args = parser.parse_args()

    if not os.path.exists(args.input_image):
        print(f"错误：找不到输入文件 '{args.input_image}'")
        return

    print(f"正在加载图片: {args.input_image}")
    try:
        image = Image.open(args.input_image)
        image_np = np.array(image)

        print("图片加载成功，开始解码...")
        file_data, file_extension = decode_from_image_array(image_np)

        if file_data and file_extension:
            # --- 这是新的路径和文件名处理逻辑 ---

            # 1. 获取输入图片的绝对路径
            input_image_full_path = os.path.abspath(args.input_image)

            # 2. 从完整路径中分离出目录、基础文件名和扩展名
            input_directory, input_filename_with_ext = os.path.split(input_image_full_path)
            input_filename_base, _ = os.path.splitext(input_filename_with_ext)

            # 3. 在源图片目录下，构建 'decode' 文件夹的路径
            output_directory = os.path.join(input_directory, "decode")

            # 4. 创建 'decode' 文件夹
            print(f"将在 '{output_directory}' 目录中保存文件...")
            os.makedirs(output_directory, exist_ok=True)

            # 5. 使用原始图片的基础文件名构建最终输出路径
            #    例如，输入是 "image1.png"，这里就是 "image1"
            output_filename = f"{input_filename_base}.{file_extension}"
            output_path = os.path.join(output_directory, output_filename)

            # --- 逻辑结束 ---

            print(f"解码成功！检测到文件类型: .{file_extension}")

            with open(output_path, "wb") as f:
                f.write(file_data)

            print(f"文件已成功保存到: {output_path}")
        else:
            print("解码失败。请确认图片是否包含隐藏数据，或者图片是否在传输过程中被压缩损坏。")

    except Exception as e:
        print(f"处理图片时发生错误: {e}")


if __name__ == "__main__":
    main()
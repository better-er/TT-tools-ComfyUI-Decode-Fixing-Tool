"""
LSB隐写提取器 - 从图片的最低有效位（LSB）提取隐藏数据
接口兼容invert_image：接收PIL Image对象，返回处理后的Image对象
"""
import io

import numpy as np
from PIL import Image

# 全局变量
last_output_path = None


def extract_all_binary_from_lsb(image_array: np.ndarray) -> str:
    """
    从图片的LSB中提取全部二进制数据，使用numpy向量化操作加速

    Args:
        image_array: 图片的RGB数组，形状为 (height, width, channels)

    Returns:
        str: 包含所有可提取LSB位的二进制字符串
    """
    # 使用numpy向量化操作提取LSB位
    lsb_bits = (image_array & 1).flatten()
    # 使用map(str)比astype(str)快54%
    return ''.join(map(str, lsb_bits))


def hex2binstr(hex_string: str) -> str:
    """
    将十六进制字符串转换为二进制字符串

    Args:
        hex_string: 十六进制字符串

    Returns:
        str: 二进制字符串
    """
    # 使用列表推导和join优化
    return ''.join(format(int(hex_string[i:i + 2], 16), '08b') for i in range(0, len(hex_string), 2))


def find_embedded_content_from_binary(binary_data: str, target: str) -> tuple:
    """
    从完整的二进制字符串中查找指定进制字符串，返回分割结果
    """
    pos = binary_data.find(target)
    if pos == -1:
        return "", ""
    before = binary_data[:pos]
    after = binary_data[pos:]
    return before, after


def _binary_to_bytes(binary_string: str) -> bytes:
    """
    将二进制字符串转换为字节
    
    Args:
        binary_string: 二进制字符串
    
    Returns:
        bytes: 字节数据
    """
    # 确保二进制字符串长度是8的倍数
    if len(binary_string) % 8 != 0:
        binary_string = binary_string[:-(len(binary_string) % 8)]

    # 使用生成器表达式和bytes()直接转换，避免逐个append
    return bytes(int(binary_string[i:i + 8], 2) for i in range(0, len(binary_string), 8))


def _extract_by_signature(image_array: np.ndarray) -> Image.Image | None:
    """签名扫描兜底：在LSB中直接查找常见文件头并返回第一个合法的图像对象"""
    global last_output_path

    binstr = extract_all_binary_from_lsb(image_array)
    signatures = [
        ("89504E47", ".png"),
        ("FFD8FF", ".jpg"),
    ]

    for sig_hex, suffix in signatures:
        target = hex2binstr(sig_hex)
        before, after = find_embedded_content_from_binary(binstr, target)
        if not after:
            continue

        file_data = _binary_to_bytes(after)

        # 尝试将二进制数据转换为Image对象
        try:
            extracted_img = Image.open(io.BytesIO(file_data))
            extracted_img.load()  # 确保图像数据有效
            print(f"签名扫描成功，提取到 {suffix} 格式图像: {extracted_img.size}")
            return extracted_img
        except Exception as e:
            print(f"尝试解析 {suffix} 格式失败: {e}")
            continue

    print("签名扫描未找到可识别内容")
    return None


def extract_file_from_image(img: Image.Image, output_filename: str = "lsb_dec_file") -> Image.Image | None:
    """
    从隐写图片中提取隐藏文件
    接口兼容invert_image：接收Image对象，返回Image对象
    
    Args:
        img: PIL Image对象
        output_filename: 输出文件名前缀（暂未使用，保留参数以兼容）
        
    Returns:
        Image | None: 返回提取到的第一个合法图像对象，如果未找到则返回None
    """
    global last_output_path
    last_output_path = None

    # 将PIL Image转换为numpy数组
    img_np = np.array(img).astype(np.uint8)

    # 确保是RGB或RGBA
    if len(img_np.shape) == 2:
        # 灰度图，复制为RGB
        img_np = np.stack([img_np] * 3, axis=-1)
    elif img_np.shape[2] == 4:
        # RGBA，取前三个通道
        img_np = img_np[:, :, :3]

    extracted_img = _extract_by_signature(img_np)

    return extracted_img


if __name__ == "__main__":
    print("LSB Extractor - 隐写提取器")
    print("主函数: extract_file_from_image(img, output_filename)")
    print("  - 接收: PIL Image对象")
    print("  - 返回: PIL Image对象（提取到的隐藏图像，如果失败则为None）")
    print("  - 无副作用: 无磁盘写入")

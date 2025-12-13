import time
from pathlib import Path

from PIL import Image, PngImagePlugin
from loguru import logger

from lsb_extractor import extract_file_from_image


def invert_image(img: Image.Image) -> Image.Image:
    """
    对图片进行反色处理，保留Alpha通道
    
    Args:
        img: 原始图片对象
        
    Returns:
        反色处理后的图片对象
    """
    # 确保为RGB模式（处理带Alpha通道的PNG）
    if img.mode in ('RGBA', 'LA', 'PA'):
        # 保留Alpha通道，仅反色RGB
        r, g, b, a = img.split()
        # 反色：255 - 像素值
        r_inv = r.point(lambda x: 255 - x)
        g_inv = g.point(lambda x: 255 - x)
        b_inv = b.point(lambda x: 255 - x)
        # 合并回RGBA
        return Image.merge('RGBA', (r_inv, g_inv, b_inv, a))
    elif img.mode == 'P':  # 调色板模式
        # 转为RGBA再处理
        img = img.convert('RGBA')
        r, g, b, a = img.split()
        r_inv = r.point(lambda x: 255 - x)
        g_inv = g.point(lambda x: 255 - x)
        b_inv = b.point(lambda x: 255 - x)
        return Image.merge('RGBA', (r_inv, g_inv, b_inv, a))
    else:
        # 默认RGB模式
        img = img.convert('RGB')
        return Image.eval(img, lambda x: 255 - x)


def process_png_folder(source_dir: Path, target_dir: Path, used_folder: Path, check_interval: int = 1) -> None:
    """
    持续检测指定文件夹中的PNG图片，发现后进行反色处理并移至新文件夹
    
    Args:
        source_dir: 源文件夹路径，用于监控PNG文件
        target_dir: 目标文件夹路径，用于存放处理后的文件
        used_folder: 已处理文件夹路径，用于存放已处理的文件
        check_interval: 检查间隔（秒）
    """
    # 确保目标文件夹存在
    source_dir.mkdir(parents=True, exist_ok=True)
    target_dir.mkdir(parents=True, exist_ok=True)
    used_folder.mkdir(parents=True, exist_ok=True)

    # 记录已处理文件，避免重复处理

    logger.info(f"开始监控文件夹: {source_dir}")
    logger.info(f"处理后文件将移至: {target_dir}")

    while True:
        # 获取当前文件夹所有PNG文件
        current_png_files = {f for f in source_dir.glob("*.png") if f.is_file()}

        # 找出新出现的PNG文件

        for png_file in current_png_files:
            # 打开图片
            with Image.open(png_file) as img:
                # 保存原始图片的元信息
                original_info = img.info.copy()
                logger.info(f"原始图片信息: {png_file.name}")
                logger.info(f"  Mode: {img.mode}")
                logger.info(f"  Size: {img.size}")
                logger.info(f"  Metadata: {str(original_info)[:80]}")

                # 先尝试LSB解码
                logger.info(f"尝试LSB解码...")
                extracted_img = extract_file_from_image(img)

                if extracted_img is not None:
                    logger.success(f"LSB解码成功，使用解码结果")
                    inverted_img = extracted_img
                else:
                    # LSB解码失败，回落为反色处理
                    logger.info(f"LSB解码失败，回落为反色处理")
                    inverted_img = invert_image(img)

                # 复制原始元信息到新图片
                inverted_img.info.update(original_info)

                # 构建目标文件路径
                target_path = target_dir / png_file.name

                # 使用PngInfo来正确保存PNG元信息
                pnginfo = PngImagePlugin.PngInfo()
                for key, value in original_info.items():
                    # PNG元信息只支持字符串和字节
                    if isinstance(value, (str, bytes)):
                        pnginfo.add_text(str(key), str(value))

                # 保存图片（正确保存PNG的元信息）
                inverted_img.save(target_path, format='PNG', optimize=True, pnginfo=pnginfo)

                # 验证保存后的图片信息
                with Image.open(target_path) as saved_img:
                    logger.info(f"保存后图片信息: {target_path.name}")
                    logger.info(f"  Mode: {saved_img.mode}")
                    logger.info(f"  Size: {saved_img.size}")
                    logger.info(f"  Metadata: {str(saved_img.info)[:80]}")

                logger.success(f"已处理: {png_file.name} -> {target_path.name}")

                # 移动已处理的文件到USED_FOLDER
                (used_folder / png_file.name).unlink(missing_ok=True)  # 先删除目标文件以防冲突
                png_file.rename(used_folder / png_file.name)

        # 等待下一次检查
        time.sleep(check_interval)


if __name__ == "__main__":
    # 配置路径（请根据实际需求修改）
    SOURCE_FOLDER = Path("./source_png")
    TARGET_FOLDER = Path("./processed_png")
    USED_FOLDER = Path("./used_png")

    # 启动监控
    process_png_folder(SOURCE_FOLDER, TARGET_FOLDER, USED_FOLDER)

# Image Similarity Detection System

这是一个用于检测图片相似度的系统，专门用于追踪可能泄露的游戏图片。系统使用深度学习模型（ResNet50）提取图像特征，并使用FAISS进行高效的相似度搜索。

## 功能特点

- 使用预训练的ResNet50模型提取图像特征
- 使用FAISS进行快速相似度搜索
- 支持多种图片格式（PNG, JPG, JPEG, GIF, BMP）
- 可配置返回的相似图片数量

## 系统要求

- Python 3.6+
- 所需Python包已列在requirements.txt中

## 安装

1. 克隆此仓库到本地
2. 安装所需依赖：
```bash
pip install -r requirements.txt
```

## 使用方法

1. 准备参考图片库
   - 创建一个文件夹，将所有需要作为参考的图片放入其中
   - 支持子文件夹结构

2. 运行程序
```bash
python main.py --database /path/to/reference/images --query /path/to/query/image --top-k 5
```

参数说明：
- `--database`: 参考图片库的路径（必需）
- `--query`: 要查询的图片路径（必需）
- `--top-k`: 返回最相似的图片数量（可选，默认为5）

## 工作原理

1. 系统首先会遍历数据库文件夹中的所有图片，使用ResNet50模型提取每张图片的特征向量
2. 使用FAISS建立特征索引，以支持快速搜索
3. 对于输入的查询图片，同样提取其特征向量
4. 使用FAISS在特征空间中搜索最相似的图片
5. 返回相似度最高的K张图片及其相似度分数

## 注意事项

- 首次运行时会下载ResNet50预训练模型，需要保持网络连接
- 处理大量图片时可能需要较长时间，请耐心等待
- 建议使用GPU来加速特征提取过程（如果可用）

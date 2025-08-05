import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import os
import time
from image_finder import ImageFinder
import threading

class ImageFinderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("游戏图片相似度检测系统")
        self.root.geometry("1200x800")
        
        # 初始化图片查找器
        self.image_finder = None
        self.database_path = None
        
        self.setup_ui()
        
    def setup_ui(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 数据库选择区域
        ttk.Label(main_frame, text="第一步：选择参考图片库文件夹").grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0,5))
        self.db_path_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.db_path_var, width=60).grid(row=1, column=0, sticky=tk.W)
        ttk.Button(main_frame, text="选择文件夹", command=self.select_database).grid(row=1, column=1, padx=5)
        ttk.Button(main_frame, text="加载图片库", command=self.load_database).grid(row=1, column=2, padx=5)
        
        # 查询图片选择区域
        ttk.Label(main_frame, text="第二步：选择要查询的图片").grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(20,5))
        self.query_path_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.query_path_var, width=60).grid(row=3, column=0, sticky=tk.W)
        ttk.Button(main_frame, text="选择图片", command=self.select_query_image).grid(row=3, column=1, padx=5)
        ttk.Button(main_frame, text="开始查找", command=self.start_search).grid(row=3, column=2, padx=5)
        
        # 进度条
        self.progress_var = tk.StringVar(value="准备就绪")
        ttk.Label(main_frame, textvariable=self.progress_var).grid(row=4, column=0, columnspan=3, pady=10)
        
        # 结果显示区域
        results_frame = ttk.LabelFrame(main_frame, text="查询结果", padding="10")
        results_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        
        # 创建画布和滚动条
        self.canvas = tk.Canvas(results_frame)
        scrollbar = ttk.Scrollbar(results_frame, orient="horizontal", command=self.canvas.xview)
        self.scrollable_frame = ttk.Frame(self.canvas)
        
        # 配置画布
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(xscrollcommand=scrollbar.set)
        
        # 放置查询图片和结果区域
        self.query_image_label = ttk.Label(self.scrollable_frame, text="查询图片")
        self.query_image_label.grid(row=0, column=0, padx=10, pady=5)
        
        # 相似图片显示
        self.similar_images_frame = ttk.Frame(self.scrollable_frame)
        self.similar_images_frame.grid(row=0, column=1, padx=10, pady=5)
        
        # 布局画布和滚动条
        self.canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # 配置grid权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(5, weight=1)  # 让结果区域可以扩展
        
        
    def select_database(self):
        path = filedialog.askdirectory(title="选择参考图片库文件夹")
        if path:
            self.database_path = path
            self.db_path_var.set(path)
            
    def load_database(self):
        if not self.database_path:
            messagebox.showerror("错误", "请先选择参考图片库文件夹")
            return
            
        def load():
            try:
                start_time = time.time()
                self.progress_var.set("正在加载图片库...")
                self.image_finder = ImageFinder(self.database_path)
                def progress_callback(processed, total):
                    self.progress_var.set(f"正在加载图片库... ({processed}/{total} 张图片)")
                    
                self.image_finder.build_database(progress_callback=progress_callback)
                load_time = time.time() - start_time
                self.progress_var.set(f"图片库加载完成，共加载 {len(self.image_finder.image_paths)} 张图片，用时 {load_time:.2f} 秒")
            except Exception as e:
                self.progress_var.set("图片库加载失败")
                messagebox.showerror("错误", str(e))
        
        threading.Thread(target=load).start()
    
    def select_query_image(self):
        path = filedialog.askopenfilename(
            title="选择要查询的图片",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.gif *.bmp")]
        )
        if path:
            self.query_path_var.set(path)
            
    def start_search(self):
        if not self.image_finder:
            messagebox.showerror("错误", "请先加载图片库")
            return
            
        query_path = self.query_path_var.get()
        if not query_path:
            messagebox.showerror("错误", "请选择要查询的图片")
            return
            
        def search():
            try:
                start_time = time.time()
                self.progress_var.set("正在搜索相似图片...")
                # 使用更严格的相似度阈值
                results = self.image_finder.find_similar_images(
                    query_path, 
                    top_k=5,
                    min_similarity=0.6  # 增加相似度阈值
                )
                
                # 按相似度排序
                results.sort(key=lambda x: x['similarity_score'], reverse=True)
                
                search_time = time.time() - start_time
                self.display_results(query_path, results)
                
                if not results:
                    self.progress_var.set(f"未找到相似图片 (搜索用时 {search_time:.3f} 秒)")
                else:
                    self.progress_var.set(
                        f"找到 {len(results)} 张相似图片，搜索库大小：{len(self.image_finder.image_paths)} 张，"
                        f"用时 {search_time:.3f} 秒"
                    )
            except Exception as e:
                self.progress_var.set("搜索失败")
                messagebox.showerror("错误", str(e))
        
        threading.Thread(target=search).start()
        
    def display_results(self, query_path, results):
        # 清除之前的结果
        for widget in self.query_image_label.winfo_children():
            widget.destroy()
        for widget in self.similar_images_frame.winfo_children():
            widget.destroy()
            
        # 显示查询图片
        query_img = self.load_and_resize_image(query_path, (200, 200))
        query_label = ttk.Label(self.query_image_label, image=query_img)
        query_label.image = query_img  # 保持引用
        query_label.pack(pady=5)
        ttk.Label(self.query_image_label, text="查询图片").pack()
        
        # 显示相似图片
        for i, result in enumerate(results):
            try:
                img = self.load_and_resize_image(result['image_path'], (200, 200))
                frame = ttk.Frame(self.similar_images_frame)
                frame.grid(row=0, column=i, padx=5)
                
                label = ttk.Label(frame, image=img)
                label.image = img  # 保持引用
                label.grid(row=0, column=0, padx=5, pady=5)
                
                ttk.Label(frame, text=f"相似度: {result['similarity_score']:.2%}").grid(row=1, column=0)
                name_label = ttk.Label(frame, text=os.path.basename(result['image_path']))
                name_label.grid(row=2, column=0)
                
                # 添加提示框显示完整路径
                name_label.bind('<Enter>', lambda e, path=result['image_path']: self.show_path_tooltip(e, path))
                name_label.bind('<Leave>', lambda e: self.hide_path_tooltip(e))
            except Exception as e:
                print(f"Error displaying result {i}: {str(e)}")
                
        # 更新画布滚动区域
        self.scrollable_frame.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            
    def load_and_resize_image(self, path, size):
        img = Image.open(path)
        img.thumbnail(size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(img)
    
    def show_path_tooltip(self, event, path):
        """显示文件路径提示框"""
        x, y, _, _ = event.widget.bbox("insert")
        x += event.widget.winfo_rootx()
        y += event.widget.winfo_rooty() + 20
        
        self.tooltip = tk.Toplevel(self.root)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x}+{y}")
        
        label = ttk.Label(self.tooltip, text=path, background="#ffffe0", relief="solid", borderwidth=1)
        label.pack()
    
    def hide_path_tooltip(self, event):
        """隐藏文件路径提示框"""
        if hasattr(self, 'tooltip'):
            self.tooltip.destroy()
            self.tooltip = None

def main():
    root = tk.Tk()
    app = ImageFinderGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()

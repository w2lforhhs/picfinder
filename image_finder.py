import os
import numpy as np
import cv2
from PIL import Image
from collections import defaultdict

class ImageFinder:
    def __init__(self, database_path):
        """
        Initialize the ImageFinder with a path to the database of reference images
        """
        self.database_path = database_path
        # 创建ORB检测器
        self.orb = cv2.ORB_create(
            nfeatures=500,  # 增加特征点数量以提高匹配成功率
            scaleFactor=1.2,
            nlevels=8,  # 增加金字塔层数以处理不同尺度
            edgeThreshold=31,
            firstLevel=0,
            WTA_K=2,
            patchSize=31,
            fastThreshold=20
        )
        # 创建暴力匹配器，使用Hamming距离（适用于二进制描述符如ORB）
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
        self.features_db = {}  # 存储图像特征
        self.image_paths = []
        
    def extract_features(self, image_path):
        """
        Extract ORB features from an image
        """
        try:
            # First check image size with PIL
            with Image.open(image_path) as img_pil:
                if img_pil.mode != 'RGB':
                    img_pil = img_pil.convert('RGB')
                # Convert PIL image to OpenCV format
                img = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
        except Exception as e:
            raise ValueError(f"Error loading image {image_path}: {str(e)}")

        if img is None:
            raise ValueError(f"Could not load image: {image_path}")
        
        # Convert to grayscale and resize if too large
        max_dimension = 800  # 限制最大尺寸以提高性能
        height, width = img.shape[:2]
        if max(height, width) > max_dimension:
            scale = max_dimension / max(height, width)
            img = cv2.resize(img, None, fx=scale, fy=scale)
            
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 使用CLAHE增强对比度
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        
        # 检测关键点和计算描述符
        keypoints, descriptors = self.orb.detectAndCompute(enhanced, None)
        
        if descriptors is None or len(descriptors) == 0:
            raise ValueError(f"No features found in image: {image_path}")
            
        # 将特征点按响应值排序
        responses = np.array([kp.response for kp in keypoints])
        sorted_indices = np.argsort(responses)[::-1]  # 降序排序
        
        # 选择最强的特征点
        keypoints = [keypoints[i] for i in sorted_indices]
        descriptors = descriptors[sorted_indices]

        # 限制特征点数量
        max_features = 500
        if len(keypoints) > max_features:
            keypoints = keypoints[:max_features]
            descriptors = descriptors[:max_features]
            
        # 返回特征点和描述符
        return keypoints, descriptors
        
        # Return both local features and their locations
        return final_descriptors.astype('float32')

    def build_database(self, progress_callback=None):
        """
        Build image database by extracting ORB features from all images
        
        Args:
            progress_callback: Optional function to report progress and total image count
        """
        self.features_db = {}
        self.image_paths = []
        
        # First scan to count total images
        total_images = 0
        for root, _, files in os.walk(self.database_path):
            for file in files:
                if file.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')):
                    total_images += 1
                    
        if progress_callback:
            progress_callback(0, total_images)  # Initialize progress
            
        processed = 0
        for root, _, files in os.walk(self.database_path):
            for file in files:
                if file.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')):
                    image_path = os.path.join(root, file)
                    try:
                        keypoints, descriptors = self.extract_features(image_path)
                        self.features_db[image_path] = (keypoints, descriptors)
                        self.image_paths.append(image_path)
                        processed += 1
                        if progress_callback:
                            progress_callback(processed, total_images)
                    except Exception as e:
                        print(f"Error processing {image_path}: {str(e)}")
                    
        if not self.features_db:
            raise ValueError("No valid images found in the database")

    def find_similar_images(self, query_image_path, top_k=5, min_similarity=0.6):
        """
        Find similar images using ORB features with ratio test and RANSAC verification
        Args:
            query_image_path: Path to the query image
            top_k: Maximum number of similar images to return
            min_similarity: Minimum similarity threshold (0 to 1)
        """
        if not self.features_db:
            raise ValueError("Database not built. Call build_database() first.")

        # Extract features from query image
        try:
            query_keypoints, query_descriptors = self.extract_features(query_image_path)
        except Exception as e:
            print(f"Error extracting features from query image: {str(e)}")
            return []
            
        results = []
        
        # 对每个数据库图像进行匹配
        for db_path, (db_keypoints, db_descriptors) in self.features_db.items():
            # 使用KNN匹配
            matches = self.matcher.knnMatch(query_descriptors, db_descriptors, k=2)
            
            # 应用比率测试
            good_matches = []
            for m, n in matches:
                if m.distance < 0.75 * n.distance:  # Lowe's ratio test
                    good_matches.append(m)
                    
            # 如果匹配点太少，跳过这张图片
            if len(good_matches) < 3:
                continue
                
            # 获取匹配点的坐标
            src_pts = np.float32([query_keypoints[m.queryIdx].pt for m in good_matches])
            dst_pts = np.float32([db_keypoints[m.trainIdx].pt for m in good_matches])
            
            # 使用RANSAC进行几何验证
            try:
                H, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
                matches_mask = mask.ravel().tolist()
                
                # 计算内点数量
                inliers = sum(matches_mask)
                
                if inliers >= 3:  # 至少需要3个内点
                    # 计算相似度分数
                    match_quality = inliers / len(good_matches)  # 内点比例
                    score = match_quality * min(1.0, len(good_matches) / 30)  # 考虑匹配点数量
                    
                    if score >= min_similarity:
                        results.append({
                            'image_path': db_path,
                            'similarity_score': score,
                            'num_matches': len(good_matches),
                            'num_inliers': inliers
                        })
            except Exception:
                continue
        
        if not results:
            return []
            
        # 按相似度分数排序
        results = sorted(results, key=lambda x: x['similarity_score'], reverse=True)
        
        # 返回前top_k个结果
        return results[:top_k]
                
        return results  # 返回匹配结果
                
    def _check_spatial_consistency(self, matches):
        """
        Check if matched features maintain consistent spatial relationships
        """
        if len(matches) < 3:
            return 0.0
            
        # Extract relative positions of matched features
        positions = np.array([(m[0], m[1]) for m in matches])
        
        # Calculate pairwise distances within query and database features
        query_dist = self._compute_pairwise_distances(positions[:, 0])
        db_dist = self._compute_pairwise_distances(positions[:, 1])
        
        # Compare distance ratios
        ratios = []
        for i in range(len(query_dist)):
            if query_dist[i] > 0 and db_dist[i] > 0:
                ratio = min(query_dist[i] / db_dist[i], db_dist[i] / query_dist[i])
                ratios.append(ratio)
                
        if not ratios:
            return 0.0
            
        # Return spatial consistency score
        return np.mean(ratios)
        
    def _compute_pairwise_distances(self, points):
        """
        Compute pairwise distances between points
        """
        distances = []
        n = len(points)
        for i in range(n):
            for j in range(i + 1, n):
                dist = abs(points[i] - points[j])
                distances.append(dist)
        return np.array(distances) if distances else np.array([])
        
    def _get_cumulative_feature_count(self, img_idx):
        """
        Get the cumulative feature count up to a given image index
        """
        return sum(self.feature_counts[:img_idx])

<script setup>
import { ref, onMounted } from 'vue';

const userUrl = ref('https://www.douyin.com/user/MS4wLjABAAAAzxeIprDjUBO-Jf7EgsP2eJGGjgytyCMRp1BE3q5zZKM?from_tab_name=main');
const videoUrl = ref('');
const downloadType = ref('user'); // 'user' 或 'single'
const isDownloading = ref(false);
const output = ref('');
const videos = ref([]);

// 获取已下载视频列表
const getVideos = async () => {
  try {
    const response = await fetch('http://localhost:5000/api/videos');
    const data = await response.json();
    if (data.success) {
      videos.value = data.videos;
    }
  } catch (error) {
    console.error('获取视频列表失败:', error);
  }
};

// 下载视频
const downloadVideos = async () => {
  let urlToUse = '';
  let requestData = {};
  
  if (downloadType.value === 'user') {
    if (!userUrl.value) {
      alert('请输入抖音用户URL');
      return;
    }
    urlToUse = userUrl.value;
    requestData = { user_url: userUrl.value };
  } else {
    if (!videoUrl.value) {
      alert('请输入抖音视频URL');
      return;
    }
    urlToUse = videoUrl.value;
    requestData = { video_url: videoUrl.value };
  }
  
  isDownloading.value = true;
  output.value = `开始下载...\n目标URL: ${urlToUse}\n`;
  
  try {
    const response = await fetch('http://localhost:5000/api/download', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(requestData)
    });
    
    const data = await response.json();
    output.value += data.output;
    
    if (data.success) {
      alert('下载完成！');
      // 刷新视频列表
      await getVideos();
    } else {
      alert(`下载失败: ${data.message}`);
    }
  } catch (error) {
    output.value += `\n下载失败: ${error.message}`;
    alert('下载失败，请检查后端服务是否运行');
  } finally {
    isDownloading.value = false;
  }
};

// 删除视频
const deleteVideo = async (filename) => {
  if (confirm(`确定要删除视频 ${filename} 吗？`)) {
    try {
      const encodedFilename = encodeURIComponent(filename);
      const response = await fetch(`http://localhost:5000/api/delete/${encodedFilename}`, {
        method: 'DELETE'
      });
      
      const data = await response.json();
      if (data.success) {
        // 刷新视频列表
        await getVideos();
        alert('视频已删除');
      } else {
        alert(`删除失败: ${data.message}`);
      }
    } catch (error) {
      console.error('删除视频失败:', error);
      alert('删除失败');
    }
  }
};

// 组件挂载时获取视频列表
onMounted(() => {
  getVideos();
});
</script>

<template>
  <div class="container">
    <h1>抖音视频下载器</h1>
    
    <!-- 下载表单 -->
    <div class="form-section">
      <h2>下载设置</h2>
      
      <div class="download-tabs">
        <div 
          class="tab" 
          :class="{ active: downloadType === 'user' }" 
          @click="downloadType = 'user'"
        >
          用户主页下载
        </div>
        <div 
          class="tab" 
          :class="{ active: downloadType === 'single' }" 
          @click="downloadType = 'single'"
        >
          单个视频下载
        </div>
      </div>
      
      <div class="form-group" v-if="downloadType === 'user'">
        <label for="userUrl">抖音用户URL:</label>
        <input 
          type="text" 
          id="userUrl" 
          v-model="userUrl" 
          placeholder="请输入抖音用户主页URL，例如：https://www.douyin.com/user/MS4wLjABAAAAzxeIprDjUBO-Jf7EgsP2eJGGjgytyCMRp1BE3q5zZKM"
          :disabled="isDownloading"
        />
      </div>
      
      <div class="form-group" v-if="downloadType === 'single'">
        <label for="videoUrl">抖音视频URL:</label>
        <input 
          type="text" 
          id="videoUrl" 
          v-model="videoUrl" 
          placeholder="请输入单个抖音视频URL或分享链接，例如：https://v.douyin.com/nn615ITSuMA/"
          :disabled="isDownloading"
        />
      </div>
      
      <button 
        class="download-btn" 
        @click="downloadVideos" 
        :disabled="isDownloading"
      >
        {{ isDownloading ? '下载中...' : '开始下载' }}
      </button>
    </div>
    
    <!-- 输出日志 -->
    <div class="output-section" v-if="output">
      <h2>下载日志</h2>
      <pre class="output">{{ output }}</pre>
    </div>
    
    <!-- 已下载视频 -->
    <div class="videos-section">
      <h2>已下载视频 ({{ videos.length }})</h2>
      <div class="videos-grid">
        <div 
          class="video-card" 
          v-for="video in videos" 
          :key="video.name"
        >
          <div class="video-info">
            <h3>{{ video.name }}</h3>
            <p class="video-size">{{ video.size }} MB</p>
          </div>
          <button class="delete-btn" @click="deleteVideo(video.name)">
            删除
          </button>
        </div>
        <div class="no-videos" v-if="videos.length === 0">
          暂无下载的视频
        </div>
      </div>
    </div>
  </div>
</template>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background-color: #f5f5f5;
}

.container {
  max-width: 800px;
  margin: 0 auto;
  padding: 20px;
  background-color: white;
  min-height: 100vh;
  box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);
}

h1 {
  color: #333;
  text-align: center;
  margin-bottom: 30px;
  font-size: 28px;
}

h2 {
  color: #555;
  margin-top: 20px;
  margin-bottom: 15px;
  font-size: 18px;
  border-bottom: 1px solid #eee;
  padding-bottom: 5px;
}

.form-section,
.output-section,
.videos-section {
  background: #f9f9f9;
  padding: 20px;
  margin-bottom: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.download-tabs {
  display: flex;
  margin-bottom: 20px;
  border-radius: 4px;
  overflow: hidden;
  background-color: #f0f0f0;
}

.tab {
  flex: 1;
  padding: 10px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
  background-color: #f0f0f0;
  color: #666;
  font-weight: 500;
}

.tab:hover {
  background-color: #e0e0e0;
}

.tab.active {
  background-color: #007bff;
  color: white;
}

.form-group {
  margin-bottom: 15px;
}

label {
  display: block;
  margin-bottom: 5px;
  font-weight: bold;
  color: #666;
}

input {
  width: 100%;
  padding: 10px;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 14px;
  box-sizing: border-box;
}

input:disabled {
  background: #f0f0f0;
  cursor: not-allowed;
}

.download-btn {
  background: #007bff;
  color: white;
  border: none;
  padding: 10px 20px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 16px;
  transition: background 0.3s;
}

.download-btn:hover:not(:disabled) {
  background: #0056b3;
}

.download-btn:disabled {
  background: #6c757d;
  cursor: not-allowed;
}

.output {
  background: #000;
  color: #00ff00;
  padding: 15px;
  border-radius: 4px;
  font-family: 'Courier New', Courier, monospace;
  font-size: 12px;
  line-height: 1.5;
  max-height: 300px;
  overflow-y: auto;
  white-space: pre-wrap;
  word-break: break-all;
}

.videos-grid {
  display: grid;
  gap: 15px;
}

.video-card {
  background: white;
  padding: 15px;
  border-radius: 4px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.video-info h3 {
  margin: 0 0 5px 0;
  font-size: 14px;
  color: #333;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 500px;
}

.video-size {
  margin: 0;
  font-size: 12px;
  color: #999;
}

.delete-btn {
  background: #dc3545;
  color: white;
  border: none;
  padding: 6px 12px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  transition: background 0.3s;
}

.delete-btn:hover {
  background: #c82333;
}

.no-videos {
  text-align: center;
  padding: 20px;
  color: #999;
  background: white;
  border-radius: 4px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}
</style>

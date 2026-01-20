#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音视频下载器
功能：支持从抖音用户主页或单个视频链接下载视频
作者：AI助手
日期：2026-01-04
版本：1.3

使用说明：
    python douyin_downloader.py <URL> [--user|--single]
    
参数说明：
    <URL>          : 抖音用户主页URL或单个视频URL
    --user         : 强制使用用户主页下载模式
    --single       : 强制使用单个视频下载模式
    
示例：
    1. 用户主页下载：python douyin_downloader.py https://www.douyin.com/user/xxx
    2. 单个视频下载：python douyin_downloader.py https://v.douyin.com/xxx
    3. 强制模式：python douyin_downloader.py https://www.douyin.com/user/xxx --user
"""

import requests          # 用于发送HTTP请求下载视频和解析短链接
from DrissionPage import ChromiumPage, ChromiumOptions  # 浏览器自动化和数据包捕获
import re                # 正则表达式处理
import os               # 文件和目录操作
import sys              # 系统操作和命令行参数
import time             # 延迟操作
import argparse         # 命令行参数解析

# ===================================================
# 初始化设置
# ===================================================

# 创建视频保存文件夹
try:
    os.makedirs("video", exist_ok=True)  # exist_ok=True 表示如果文件夹已存在则不报错
    print("[OK] 视频保存文件夹已创建或已存在")
except Exception as e:
    print(f"[ERROR] 创建文件夹失败: {e}")
    sys.exit(1)  # 退出程序

# ===================================================
# 请求头配置
# ===================================================
headers = {
    "cookie": "bd_ticket_guard_client_web_domain=2; passport_csrf_token=21b80659ba5bda4969c5678f50eacf20; passport_csrf_token_default=21b80659ba5bda4969c5678f50eacf20; enter_pc_once=1; UIFID_TEMP=29a1f63ec682dc0a0df227dd163e2b46e3a6390e403335fa4c2c6d1dc0ec5ffa1d49d02459a12e8ad619df9e777568894abc3d9f0da1c4686ea7ab5b561f7ea2b328c8ab15ed8a7ffa8fafdc55092d774f54d5650e0e355f56b11ec86a8064d725a04530729aa61d82e41480d5632a97; x-web-secsdk-uid=2972cd30-1245-401c-9ee8-4b23b223b4e6; s_v_web_id=verify_mjwl6059_d2eR2Y1x_xfAz_4sPK_99ef_yErPRmbgXiCl; device_web_cpu_core=8; device_web_memory_size=8; architecture=amd64; hevc_supported=true; dy_swidth=1536; dy_sheight=864; strategyABtestKey=%221767340947.41%22; fpk1=U2FsdGVkX19jwOzGq24fB5y528TAmDV4LqM3iIw00LZEyB2zf3zjnGWxrv12GJROOkFG7kEckOeg/VRBgBKa4g==; fpk2=800cce95768a9a4605cb3f6b181e9057; odin_tt=f7e9687450b51dcf2a2cb24c84b8d5f78bb3549a55ab756e8f616bbb2cb2406ecfd094911ee4f867bbdb1bbc38c72238e338ac1b21d6e2784c14657607f3c8e10f587d0fae798dc942dfddf322c559e6; __security_mc_1_s_sdk_crypt_sdk=011e2004-426a-abf5; sdk_source_info=7e276470716a68645a606960273f276364697660272927676c715a6d6069756077273f276364697660272927666d776a68605a607d71606b766c6a6b5a7666776c7571273f275e58272927666a6b766a69605a696c6061273f27636469766027292762696a6764695a7364776c6467696076273f275e582729277672715a646971273f2763646976602729277f6b5a666475273f2763646976602729276d6a6e5a6b6a716c273f2763646976602729276c6b6f5a7f6367273f27636469766027292771273f273d333535303c35313632333234272927676c715a75776a716a666a69273f2763646976602778",
    "referer": "https://www.douyin.com/",  # 来源页面
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0"  # 浏览器标识
}

# ===================================================
# 辅助函数：解析抖音短链接
# ===================================================
def resolve_douyin_short_url(short_url):
    """解析抖音短链接，获取实际URL"""
    try:
        print(f"[INFO] 正在解析抖音短链接: {short_url}")
        
        # 发送HEAD请求，不下载内容，只获取重定向后的URL
        session = requests.Session()
        response = session.head(short_url, allow_redirects=True, timeout=10)
        session.close()
        
        actual_url = response.url
        print(f"[OK] 短链接解析成功: {actual_url}")
        return actual_url
    except Exception as e:
        print(f"[WARNING] 短链接解析失败: {e}，将使用原始链接")
        return short_url

# ===================================================
# 命令行参数解析
# ===================================================

# 创建参数解析器
parser = argparse.ArgumentParser(description='抖音视频下载器 - 支持用户主页和单个视频下载')

# 添加位置参数
parser.add_argument('url', help='抖音用户主页URL或单个视频URL')

# 添加可选参数
parser.add_argument('--user', action='store_true', help='强制使用用户主页下载模式')
parser.add_argument('--single', action='store_true', help='强制使用单个视频下载模式')

# 解析参数
args = parser.parse_args()

# ===================================================
# URL处理和下载模式确定
# ===================================================

# 获取目标URL
url = args.url

# 从输入文本中提取抖音链接（处理用户直接复制完整分享文案的情况）
import re
# 匹配抖音分享链接，如 https://v.douyin.com/xxx/
url_pattern = r'https://v\.douyin\.com/[a-zA-Z0-9]+/'
matched_urls = re.findall(url_pattern, url)
if matched_urls:
    # 如果找到匹配的链接，使用第一个匹配项
    original_url = url
    url = matched_urls[0]
    print(f"[INFO] 从输入文本中提取到抖音链接: {url}")
    print(f"[INFO] 原始输入: {original_url}")

# 处理抖音短链接（如 https://v.douyin.com/xxx）
if '/v.douyin.com/' in url:
    url = resolve_douyin_short_url(url)

# 根据参数确定下载类型
if args.user:
    download_type = 'user'  # 强制用户主页模式
elif args.single:
    download_type = 'single'  # 强制单个视频模式
else:
    # 自动判断模式
    if '/video/' in url or '/douyin.com/video/' in url:
        download_type = 'single'  # 单个视频下载
    else:
        download_type = 'user'  # 默认用户主页下载

print(f"\n[INFO] 下载模式: {download_type}")
print(f"[INFO] 目标URL: {url}")

# ===================================================
# 浏览器实例初始化
# ===================================================
Google = None  # 定义浏览器实例变量，初始化为None

# ===================================================
# 主程序逻辑
# ===================================================
try:
    print("\n[INFO] 启动浏览器，准备访问目标页面...")
    
    # 配置浏览器选项，优化启动参数
    co = ChromiumOptions()
    co.set_argument('--remote-debugging-port=0')  # 使用随机可用端口，避免端口占用问题
    co.set_argument('--no-first-run')             # 跳过首次运行设置
    co.set_argument('--no-default-browser-check')  # 跳过默认浏览器检查
    co.set_argument('--disable-extensions')        # 禁用浏览器扩展，提高稳定性
    co.set_argument('--disable-gpu')              # 禁用GPU加速，减少资源占用
    co.set_argument('--disable-software-rasterizer')  # 禁用软件光栅化器
    co.set_argument('--disable-dev-shm-usage')     # 禁用/dev/shm使用，避免共享内存问题
    co.set_argument('--disable-browser-side-navigation')  # 禁用浏览器端导航
    co.set_argument('--disable-features=site-per-process')  # 禁用站点隔离
    co.set_argument('--process-per-tab')          # 每个标签页一个进程
    co.set_argument('--memory-pressure-threshold=high')  # 调整内存压力阈值
    co.set_argument('--enable-features=NetworkServiceInProcess')  # 启用网络服务进程
    
    # 增加浏览器启动重试机制
    max_browser_retries = 3
    browser_retry_count = 0
    browser_started = False
    
    while browser_retry_count < max_browser_retries and not browser_started:
        browser_retry_count += 1
        try:
            print(f"   尝试启动浏览器 ({browser_retry_count}/{max_browser_retries})...")
            # 初始化浏览器页面
            Google = ChromiumPage(co)
            print("[OK] 浏览器初始化成功")
            browser_started = True
        except Exception as e:
            print(f"   [ERROR] 浏览器启动失败: {e}")
            if browser_retry_count < max_browser_retries:
                print(f"   等待5秒后重试...")
                time.sleep(5)
            else:
                print(f"   [ERROR] 多次尝试后浏览器仍无法启动")
                raise
    
    # ===================================================
    # 用户主页下载模式
    # ===================================================
    if download_type == 'user':
        print("\n[INFO] 用户主页模式：")
        print("1. 启动网络数据包监听...")
        
        # 增加更多监听端点，提高数据包捕获成功率
        listen_endpoints = [
            "aweme/post", 
            "aweme/v1/feed/", 
            "aweme/v1/user/following/", 
            "aweme/v1/user/aweme/post/", 
            "aweme/v1/aweme/favorite/list/",
            "aweme/v1/aweme/info/",
            "aweme/v1/aweme/detail/",
            "aweme/v1/aweme/stats/",
            "aweme/v1/aweme/comment/list/",
            "aweme/v1/aweme/share/",
            "aweme/v1/aweme/like/",
            "aweme/v1/aweme/collect/",
            "aweme/v1/aweme/del/",
            "aweme/v1/aweme/pin/",
            "aweme/v1/aweme/text/translate/",
            "aweme/v1/aweme/geofencing/",
            "aweme/v1/aweme/related/",
            "aweme/v1/aweme/operation/log/",
            "aweme/v1/aweme/music/detail/",
            "aweme/v1/aweme/video/play/"
        ]
        
        # 启动数据包监听，监听抖音视频相关请求
        Google.listen.start(listen_endpoints)
        print(f"   [INFO] 已启动数据包监听，监听端点数量: {len(listen_endpoints)}")
        
        print(f"2. 访问用户主页: {url}")
        # 访问抖音作者主页，增加重试机制
        page_access_success = False
        page_retry_count = 0
        max_page_retries = 3
        
        while page_retry_count < max_page_retries and not page_access_success:
            page_retry_count += 1
            try:
                Google.get(url)
                print(f"   [OK] 成功访问用户主页")
                page_access_success = True
                # 等待页面加载完成
                time.sleep(5)
            except Exception as e:
                print(f"   [ERROR] 访问用户主页失败: {e}")
                if page_retry_count < max_page_retries:
                    print(f"   等待3秒后重试...")
                    time.sleep(3)
                else:
                    print(f"[ERROR] 多次尝试后仍无法访问用户主页")
                    sys.exit(1)
        
        print("3. 等待网络数据包... (超时90秒)")
        # 等待数据包，设置更长的超时时间
        success = False
        retry_count = 0
        max_retries = 5
        
        while retry_count < max_retries and not success:
            retry_count += 1
            print(f"   尝试 {retry_count}/{max_retries}")
            
            # 尝试多种页面交互，触发更多网络请求
            try:
                # 向下滚动页面
                Google.scroll.down(1000)
                print(f"   向下滚动页面，尝试触发更多网络请求...")
                time.sleep(2)
                
                # 向上滚动页面
                Google.scroll.up(500)
                print(f"   向上滚动页面，尝试触发更多网络请求...")
                time.sleep(2)
                
                # 再次向下滚动页面
                Google.scroll.down(1500)
                print(f"   再次向下滚动页面，尝试触发更多网络请求...")
                time.sleep(3)
                
            except Exception as e:
                print(f"   [ERROR] 滚动页面失败: {e}")
            
            # 等待数据包，增加超时时间到90秒
            sjb = Google.listen.wait(timeout=90)
            
            if not sjb:
                print("   [ERROR] 超时: 未捕获到网络请求")
                # 刷新页面，可能会触发新的网络请求
                try:
                    Google.refresh()
                    print("   刷新页面，重新等待数据包...")
                    # 等待页面加载
                    time.sleep(5)
                    # 再次滚动页面
                    Google.scroll.down(1000)
                    print("   刷新后向下滚动页面，尝试触发更多网络请求...")
                    time.sleep(3)
                except Exception as e:
                    print(f"   [ERROR] 刷新页面失败: {e}")
                continue
            
            # 解析数据包
            print("   捕获到数据包，正在解析...")
            JSON = sjb.response.body
            
            if not JSON:
                print("   [ERROR] 数据包为空，继续等待...")
                continue
            
            # 检查是否是我们需要的视频数据
            if isinstance(JSON, dict):
                # 检查多种可能的视频数据格式
                if "aweme_list" in JSON and isinstance(JSON["aweme_list"], list) and JSON["aweme_list"]:
                    print("   [OK] 找到视频数据！")
                    success = True
                    break
                elif "data" in JSON and isinstance(JSON["data"], list) and JSON["data"]:
                    print("   [OK] 找到视频数据！(data字段)")
                    success = True
                    break
                elif "aweme_list" in JSON and isinstance(JSON["aweme_list"], list) and len(JSON["aweme_list"]) == 0:
                    print("   [WARNING] 视频列表为空，继续等待...")
                    continue
                elif "aweme_detail" in JSON:
                    print("   [OK] 找到单个视频详情！")
                    success = True
                    break
                elif "items" in JSON and isinstance(JSON["items"], list) and JSON["items"]:
                    print("   [OK] 找到视频数据！(items字段)")
                    success = True
                    break
                else:
                    print("   数据包不包含视频列表，继续等待...")
            else:
                print(f"   数据包格式不符合预期，继续等待...")
        
        if not success:
            print("[ERROR] 多次尝试后仍未找到有效的视频数据")
            # 停止监听
            try:
                Google.listen.stop()
            except Exception as e:
                print(f"   [ERROR] 停止监听失败: {e}")
            sys.exit(1)
        
        print(f"5. 数据包解析成功，类型: {type(JSON)}")
        
        # 提取视频列表，支持多种数据格式
        data = None
        if isinstance(JSON, dict):
            # 支持多种视频数据格式
            if "aweme_list" in JSON and isinstance(JSON["aweme_list"], list):
                data = JSON["aweme_list"]
            elif "data" in JSON and isinstance(JSON["data"], list):
                data = JSON["data"]
            elif "items" in JSON and isinstance(JSON["items"], list):
                data = JSON["items"]
            elif "aweme_detail" in JSON:
                data = [JSON["aweme_detail"]]
        
        if data and isinstance(data, list):
            print(f"6. 找到 {len(data)} 个视频")
            print("\n[INFO] 开始下载视频：")
            
            # 循环下载每个视频
            for i, item in enumerate(data):
                try:
                    # 处理不同格式的视频数据
                    video_data = item
                    if "video" not in video_data:
                        # 检查是否嵌套了aweme_detail或aweme
                        if "aweme_detail" in video_data:
                            video_data = video_data["aweme_detail"]
                        elif "aweme" in video_data:
                            video_data = video_data["aweme"]
                    
                    # 获取视频下载链接
                    video_url = video_data["video"]["play_addr"]["url_list"][0]
                    # 获取视频标题
                    title = video_data.get("desc", "")
                    # 清理标题，移除所有无效文件名字符
                    title_re = re.sub(r'[<>:"\\|?*]', "", title) or f"视频_{i+1}"
                    
                    print(f"\n[{i+1}/{len(data)}] 正在下载: {title_re}")
                    print(f"   下载链接: {video_url}")
                    
                    # 保存路径
                    save_path = f"video\{title_re}.mp4"
                    
                    # 创建会话对象，优化连接池
                    session = requests.Session()
                    retry_count = 0
                    max_retries = 3
                    success = False
                    
                    while retry_count < max_retries and not success:
                        retry_count += 1
                        try:
                            print(f"   尝试下载 ({retry_count}/{max_retries})...")
                            
                            # 使用流式下载，减少内存占用
                            res = session.get(
                                url=video_url, 
                                headers=headers, 
                                timeout=60,
                                stream=True  # 流式下载，避免内存溢出
                            )
                            res.raise_for_status()  # 检查HTTP错误
                            
                            # 获取文件总大小
                            total_size = int(res.headers.get('content-length', 0))
                            downloaded_size = 0
                            total_size_mb = total_size / (1024 * 1024) if total_size > 0 else 0
                            
                            # 保存视频
                            with open(save_path, "wb") as f:
                                for chunk in res.iter_content(chunk_size=8192):
                                    if chunk:
                                        f.write(chunk)
                                        downloaded_size += len(chunk)
                                        
                                        # 计算下载进度
                                        if total_size > 0:
                                            percent = (downloaded_size / total_size) * 100
                                            downloaded_mb = downloaded_size / (1024 * 1024)
                                            # 显示下载进度，使用\r覆盖当前行
                                            print(f"   [PROGRESS] 下载进度: {percent:.1f}% ({downloaded_mb:.2f} MB / {total_size_mb:.2f} MB)\r", end="")
                            
                            # 确保进度显示完整
                            print("   [PROGRESS] 下载进度: 100.0% (完成)      ")
                            
                            # 计算文件大小
                            file_size = os.path.getsize(save_path) / (1024*1024)
                            print(f"   [OK] 下载完成: {save_path}")
                            print(f"   文件大小: {file_size:.2f} MB")
                            success = True
                            
                            # 下载间隔，避免请求过快
                            time.sleep(2)
                            
                        except requests.exceptions.RequestException as e:
                            print(f"   [ERROR] 下载失败: {e}")
                            if retry_count < max_retries:
                                print(f"   等待5秒后重试...")
                                time.sleep(5)
                            else:
                                print(f"   [ERROR] 多次尝试后仍失败，跳过此视频")
                                continue
                        except Exception as e:
                            print(f"   [ERROR] 保存视频失败: {e}")
                            if retry_count < max_retries:
                                print(f"   等待5秒后重试...")
                                time.sleep(5)
                            else:
                                print(f"   [ERROR] 多次尝试后仍失败，跳过此视频")
                                continue
                        
                    # 关闭会话
                    session.close()
                except Exception as e:
                    print(f"   [ERROR] 处理视频失败: {e}")
                    continue
        else:
            print("[ERROR] 未找到视频列表或数据包格式错误")
    
    # ===================================================
    # 单个视频下载模式
    # ===================================================
    elif download_type == 'single':
        print("\n[INFO] 单个视频模式：")
        print("1. 启动网络数据包监听...")
        # 扩展监听端点，增加更多可能包含视频数据的API
        Google.listen.start([
            "aweme/detail", 
            "aweme/post",
            "aweme/v1/aweme/info/",
            "aweme/v1/aweme/favorite/list/",
            "aweme/v1/feed/",
            "aweme/v1/aweme/related/",
            "aweme/v1/aweme/stats/",
            "aweme/v1/aweme/comment/list/"
        ])
        
        print(f"2. 访问视频页面: {url}")
        # 访问单个视频页面，增加重试机制
        page_access_success = False
        page_retry_count = 0
        max_page_retries = 3
        
        while page_retry_count < max_page_retries and not page_access_success:
            page_retry_count += 1
            try:
                Google.get(url)
                print(f"   [OK] 成功访问视频页面")
                page_access_success = True
                # 等待页面加载完成
                time.sleep(5)
                
                # 尝试多种交互方式触发视频数据加载
                for _ in range(2):
                    # 向下滚动
                    Google.scroll.down(1000)
                    print("   [INFO] 向下滚动页面，触发数据加载...")
                    time.sleep(2)
                    # 向上滚动
                    Google.scroll.up(500)
                    print("   [INFO] 向上滚动页面，触发数据加载...")
                    time.sleep(2)
                
            except Exception as e:
                print(f"   [ERROR] 访问视频页面失败: {e}")
                if page_retry_count < max_page_retries:
                    print(f"   等待3秒后重试...")
                    time.sleep(3)
                else:
                    print(f"[ERROR] 多次尝试后仍无法访问视频页面")
                    sys.exit(1)
        
        print("3. 等待网络数据包... (超时120秒)")
        # 等待数据包，设置更长的超时时间
        success = False
        retry_count = 0
        max_retries = 8  # 增加重试次数
        
        while retry_count < max_retries and not success:
            retry_count += 1
            print(f"   尝试 {retry_count}/{max_retries}")
            
            # 等待数据包，增加超时时间到120秒
            sjb = Google.listen.wait(timeout=120)
            
            if not sjb:
                print("   [ERROR] 超时: 未捕获到网络请求")
                # 刷新页面，可能会触发新的网络请求
                try:
                    Google.refresh()
                    print("   [INFO] 刷新页面，重新等待数据包...")
                    # 等待页面加载
                    time.sleep(5)
                    # 再次滚动
                    Google.scroll.down(1000)
                    time.sleep(3)
                except Exception as e:
                    print(f"   [ERROR] 刷新页面失败: {e}")
                continue
            
            # 解析数据包
            print("   捕获到数据包，正在解析...")
            JSON = sjb.response.body
            
            if not JSON:
                print("   [ERROR] 数据包为空，继续等待...")
                continue
            
            # 检查是否包含视频数据
            if isinstance(JSON, dict):
                # 检查多种可能的视频数据格式
                if "aweme_detail" in JSON:
                    # 单个视频详情（最理想的情况）
                    print("   [OK] 找到单个视频详情！")
                    success = True
                    break
                elif "aweme_list" in JSON and isinstance(JSON["aweme_list"], list):
                    if JSON["aweme_list"]:
                        print(f"   [OK] 找到视频列表，共 {len(JSON['aweme_list'])} 个视频！")
                        success = True
                        break
                    else:
                        print("   [WARNING] 视频列表为空，继续等待...")
                        continue
                elif "data" in JSON:
                    if isinstance(JSON["data"], list) and JSON["data"]:
                        print(f"   [OK] 找到数据列表，共 {len(JSON['data'])} 个项目！")
                        success = True
                        break
                    elif isinstance(JSON["data"], dict) and "aweme_list" in JSON["data"] and JSON["data"]["aweme_list"]:
                        print(f"   [OK] 找到嵌套视频列表，共 {len(JSON['data']['aweme_list'])} 个视频！")
                        success = True
                        break
                elif "items" in JSON and isinstance(JSON["items"], list) and JSON["items"]:
                    print(f"   [OK] 找到items数据，共 {len(JSON['items'])} 个项目！")
                    success = True
                    break
                elif "video" in JSON and "play_addr" in JSON["video"]:
                    print("   [OK] 直接找到视频数据！")
                    success = True
                    break
                else:
                    print(f"   [DEBUG] 数据包键: {list(JSON.keys())}")
                    print("   数据包不包含视频数据，继续等待...")
                    continue
            else:
                print(f"   [DEBUG] 数据包格式不符合预期，类型: {type(JSON)}")
                continue
        
        if not success:
            print("[ERROR] 多次尝试后仍未找到有效的视频数据")
            # 停止监听
            try:
                Google.listen.stop()
            except Exception as e:
                print(f"   [ERROR] 停止监听失败: {e}")
            sys.exit(1)
        
        print(f"5. 数据包解析成功，类型: {type(JSON)}")
        
        # 提取视频信息，支持多种数据格式
        data = None
        if isinstance(JSON, dict):
            # 支持多种视频数据格式
            if "aweme_detail" in JSON:
                # 单个视频详情，包装成列表处理
                data = [JSON["aweme_detail"]]
            elif "aweme_list" in JSON and isinstance(JSON["aweme_list"], list):
                data = JSON["aweme_list"]
            elif "data" in JSON:
                if isinstance(JSON["data"], list):
                    data = JSON["data"]
                elif isinstance(JSON["data"], dict) and "aweme_list" in JSON["data"]:
                    data = JSON["data"]["aweme_list"]
            elif "items" in JSON and isinstance(JSON["items"], list):
                data = JSON["items"]
            elif "video" in JSON and "play_addr" in JSON["video"]:
                # 直接视频数据，包装成列表处理
                data = [JSON]
        
        if data and isinstance(data, list):
            print(f"6. 找到 {len(data)} 个视频，单个视频模式下仅下载第一个")
            print("\n[INFO] 开始下载视频：")
            
            # 仅下载第一个视频
            item = data[0]
            try:
                # 处理不同格式的视频数据
                video_data = item
                if "video" not in video_data:
                    # 检查是否嵌套了aweme_detail或aweme
                    if "aweme_detail" in video_data:
                        video_data = video_data["aweme_detail"]
                    elif "aweme" in video_data:
                        video_data = video_data["aweme"]
                
                # 获取视频下载链接
                video_url = video_data["video"]["play_addr"]["url_list"][0]
                # 获取视频标题
                title = video_data.get("desc", "")
                # 清理标题，移除所有无效文件名字符
                title_re = re.sub(r'[<>:"\\|?*]', "", title) or "单个视频"
                
                print(f"\n[1/1] 正在下载: {title_re}")
                print(f"   下载链接: {video_url}")
                
                # 保存路径
                save_path = f"video\{title_re}.mp4"
                
                # 创建会话对象，优化连接池
                session = requests.Session()
                retry_count = 0
                max_retries = 3
                success = False
                
                while retry_count < max_retries and not success:
                    retry_count += 1
                    try:
                        print(f"   尝试下载 ({retry_count}/{max_retries})...")
                        
                        # 使用流式下载，减少内存占用
                        res = session.get(
                            url=video_url, 
                            headers=headers, 
                            timeout=60,
                            stream=True  # 流式下载，避免内存溢出
                        )
                        res.raise_for_status()  # 检查HTTP错误
                        
                        # 获取文件总大小
                        total_size = int(res.headers.get('content-length', 0))
                        downloaded_size = 0
                        total_size_mb = total_size / (1024 * 1024) if total_size > 0 else 0
                        
                        # 保存视频
                        with open(save_path, "wb") as f:
                            for chunk in res.iter_content(chunk_size=8192):
                                if chunk:
                                    f.write(chunk)
                                    downloaded_size += len(chunk)
                                    
                                    # 计算下载进度
                                    if total_size > 0:
                                        percent = (downloaded_size / total_size) * 100
                                        downloaded_mb = downloaded_size / (1024 * 1024)
                                        # 显示下载进度，使用\r覆盖当前行
                                        print(f"   [PROGRESS] 下载进度: {percent:.1f}% ({downloaded_mb:.2f} MB / {total_size_mb:.2f} MB)\r", end="")
                        
                        # 确保进度显示完整
                        print("   [PROGRESS] 下载进度: 100.0% (完成)      ")
                        
                        # 计算文件大小
                        file_size = os.path.getsize(save_path) / (1024*1024)
                        print(f"   [OK] 下载完成: {save_path}")
                        print(f"   文件大小: {file_size:.2f} MB")
                        success = True
                        
                        # 下载间隔
                        time.sleep(2)
                        
                    except requests.exceptions.RequestException as e:
                        print(f"   [ERROR] 下载失败: {e}")
                        if retry_count < max_retries:
                            print(f"   等待5秒后重试...")
                            time.sleep(5)
                        else:
                            print(f"   [ERROR] 多次尝试后仍失败")
                            raise  # 抛出异常，因为单个视频模式下失败需要退出
                    except Exception as e:
                        print(f"   [ERROR] 保存视频失败: {e}")
                        if retry_count < max_retries:
                            print(f"   等待5秒后重试...")
                            time.sleep(5)
                        else:
                            print(f"   [ERROR] 多次尝试后仍失败")
                            raise  # 抛出异常，因为单个视频模式下失败需要退出
                
                # 关闭会话
                session.close()
            except Exception as e:
                print(f"   [ERROR] 处理视频失败: {e}")
                sys.exit(1)

# ===================================================
# 异常处理
# ===================================================
except Exception as e:
    print(f"\n[ERROR] 程序出错: {e}")
    print("\n[INFO] 详细错误信息：")
    import traceback
    traceback.print_exc()
    sys.exit(1)
except KeyboardInterrupt:
    print("\n[INFO] 程序被用户中断")
finally:
    # ===================================================
    # 资源清理
    # ===================================================
    print("\n[INFO] 清理资源...")
    # 关闭浏览器，确保Google已定义
    if Google:
        try:
            Google.quit()
            print("[OK] 浏览器已关闭")
        except Exception as e:
            print(f"[WARNING] 关闭浏览器失败: {e}")
    # 给浏览器关闭一些时间，避免资源占用
    time.sleep(2)

# ===================================================
# 程序结束
# ===================================================
print("\n[INFO] 程序执行完成！")
print(f"\n[INFO] 视频保存位置: {os.path.abspath('video')}")
print("\n感谢使用抖音视频下载器！")

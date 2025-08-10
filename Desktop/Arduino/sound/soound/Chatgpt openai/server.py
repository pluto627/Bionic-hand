#!/usr/bin/env python3
"""
GPT-OSS 20B Web服务器
提供Web界面和API接口
"""

from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import subprocess
import json
import requests
import os
import base64
from datetime import datetime
import threading
import time
import socket
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('server.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 导入股票分析模块
try:
    from stock_analyzer import analyze_stock_image_api
    STOCK_ANALYSIS_AVAILABLE = True
except ImportError:
    STOCK_ANALYSIS_AVAILABLE = False

# 导入高级股票分析模块
try:
    from advanced_stock_analyzer import analyze_stock_advanced
    ADVANCED_ANALYSIS_AVAILABLE = True
except ImportError:
    ADVANCED_ANALYSIS_AVAILABLE = False

# 导入智能提示词增强器
try:
    from smart_prompt_enhancer import enhance_stock_prompt
    PROMPT_ENHANCER_AVAILABLE = True
except ImportError:
    PROMPT_ENHANCER_AVAILABLE = False

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# 配置
OLLAMA_HOST = "http://localhost:11434"
SEARCH_API_KEY = "your_search_api_key"  # 需要替换为实际的API密钥

class OllamaClient:
    """Ollama客户端"""
    
    def __init__(self, host="http://localhost:11434"):
        self.host = host
        self.model = "gpt-oss:20b"
    
    def generate(self, prompt, system_prompt=None):
        """生成回复"""
        try:
            # 构建请求数据
            data = {
                "model": self.model,
                "prompt": prompt,
                "stream": False
            }
            
            if system_prompt:
                data["system"] = system_prompt
            
            # 调用Ollama API
            response = requests.post(f"{self.host}/api/generate", json=data, timeout=300)
            
            if response.status_code == 200:
                result = response.json()
                return result.get("response", "抱歉，我无法生成回复。")
            else:
                return f"API调用失败: {response.status_code}"
                
        except Exception as e:
            return f"发生错误: {str(e)}"
    
    def chat(self, messages):
        """聊天模式"""
        try:
            # 构建聊天请求
            data = {
                "model": self.model,
                "messages": messages,
                "stream": False
            }
            
            response = requests.post(f"{self.host}/api/chat", json=data, timeout=300)
            
            if response.status_code == 200:
                result = response.json()
                return result.get("message", {}).get("content", "抱歉，我无法生成回复。")
            else:
                return f"API调用失败: {response.status_code}"
                
        except Exception as e:
            return f"发生错误: {str(e)}"

class WebSearch:
    """网络搜索功能"""
    
    def __init__(self):
        self.api_key = SEARCH_API_KEY
    
    def search_google(self, query, num_results=5):
        """Google搜索（需要API密钥）"""
        try:
            # 这里使用Google Custom Search API
            # 你需要设置Google Custom Search并获取API密钥
            url = "https://www.googleapis.com/customsearch/v1"
            params = {
                "key": self.api_key,
                "cx": "your_search_engine_id",  # 需要替换
                "q": query,
                "num": num_results
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                results = []
                
                for item in data.get("items", []):
                    results.append({
                        "title": item.get("title", ""),
                        "snippet": item.get("snippet", ""),
                        "link": item.get("link", "")
                    })
                
                return results
            else:
                return []
                
        except Exception as e:
            print(f"搜索错误: {e}")
            return []
    
    def search_bing(self, query, num_results=5):
        """Bing搜索（需要API密钥）"""
        try:
            # 这里使用Bing Search API
            url = "https://api.bing.microsoft.com/v7.0/search"
            headers = {
                "Ocp-Apim-Subscription-Key": self.api_key
            }
            params = {
                "q": query,
                "count": num_results
            }
            
            response = requests.get(url, headers=headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                results = []
                
                for item in data.get("webPages", {}).get("value", []):
                    results.append({
                        "title": item.get("name", ""),
                        "snippet": item.get("snippet", ""),
                        "link": item.get("url", "")
                    })
                
                return results
            else:
                return []
                
        except Exception as e:
            print(f"搜索错误: {e}")
            return []
    
    def mock_search(self, query, num_results=5):
        """模拟搜索（用于演示）"""
        # 更真实的模拟搜索结果
        mock_results = [
            {
                "title": f"Wikipedia - {query}",
                "snippet": f"Wikipedia上关于'{query}'的详细信息和历史背景。包含权威的定义、相关概念和发展历程。",
                "link": f"https://en.wikipedia.org/wiki/{query.replace(' ', '_')}"
            },
            {
                "title": f"Stack Overflow - {query} 相关问题", 
                "snippet": f"Stack Overflow上关于'{query}'的技术问题和解决方案。包含代码示例和最佳实践。",
                "link": f"https://stackoverflow.com/search?q={query.replace(' ', '+')}"
            },
            {
                "title": f"GitHub - {query} 相关项目",
                "snippet": f"GitHub上关于'{query}'的开源项目和代码库。包含最新的技术实现和社区贡献。",
                "link": f"https://github.com/search?q={query.replace(' ', '+')}"
            },
            {
                "title": f"Medium - {query} 技术文章",
                "snippet": f"Medium上关于'{query}'的技术文章和教程。包含深度分析和实践经验分享。",
                "link": f"https://medium.com/search?q={query.replace(' ', '%20')}"
            },
            {
                "title": f"Reddit - {query} 讨论",
                "snippet": f"Reddit上关于'{query}'的社区讨论和用户分享。包含真实的使用体验和问题讨论。",
                "link": f"https://www.reddit.com/search/?q={query.replace(' ', '+')}"
            }
        ]
        
        return mock_results[:num_results]

# 初始化客户端
ollama_client = OllamaClient()
web_search = WebSearch()

@app.route('/')
def index():
    """主页"""
    try:
        # 读取HTML文件
        with open('index.html', 'r', encoding='utf-8') as f:
            html_content = f.read()
        return html_content
    except FileNotFoundError:
        logger.error("index.html文件不存在")
        return "<h1>错误：index.html文件不存在</h1>", 500
    except Exception as e:
        logger.error(f"读取index.html失败: {e}")
        return f"<h1>错误：{str(e)}</h1>", 500

@app.route('/api/chat', methods=['POST'])
def chat():
    """聊天API"""
    try:
        data = request.get_json()
        message = data.get('message', '')
        search_enabled = data.get('searchEnabled', False)
        files_data = data.get('files', [])
        
        # 处理文件上传（如果有）
        file_context = ""
        stock_analysis_results = []  # 初始化变量
        
        if files_data:
            import base64
            import os
            from datetime import datetime
            
            # 确保uploads目录存在
            os.makedirs('uploads', exist_ok=True)
            
            saved_files = []
            
            # 生成统一的时间戳
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            for i, file_data in enumerate(files_data):
                file_name = file_data.get('name', f'未知文件_{i}')
                file_type = file_data.get('type', '')
                file_data_base64 = file_data.get('data', '')
                
                if file_data_base64:
                    try:
                        # 生成文件名
                        filename = f"uploads/{timestamp}_{i}_{file_name}"
                        
                        # 解码base64数据并保存文件
                        file_binary_data = base64.b64decode(file_data_base64)
                        with open(filename, 'wb') as f:
                            f.write(file_binary_data)
                        
                        saved_files.append(f"{file_name}（已保存为{filename}）")
                        print(f"文件已保存: {filename}")
                        
                        # 如果是图片文件，立即进行股票分析
                        if file_type.startswith('image/') and STOCK_ANALYSIS_AVAILABLE:
                            try:
                                print(f"尝试分析股票图片: {filename}")
                                
                                # 先尝试基础OCR分析
                                analysis_result = analyze_stock_image_api(filename)
                                print(f"基础分析结果: {analysis_result}")
                                
                                # 使用高级分析增强结果
                                if ADVANCED_ANALYSIS_AVAILABLE:
                                    ocr_text = analysis_result.get('extracted_text', '')
                                    advanced_result = analyze_stock_advanced(filename, ocr_text)
                                    
                                    # 合并分析结果
                                    if advanced_result.get('success'):
                                        analysis_result['advanced_analysis'] = advanced_result
                                        analysis_result['professional_report'] = advanced_result.get('professional_report', '')
                                        print(f"高级分析完成")
                                
                                # 无论是否成功检测到股票代码，都添加分析结果
                                if analysis_result.get('success') or 'analysis' in analysis_result:
                                    stock_analysis_results.append({
                                        'file': file_name,
                                        'analysis': analysis_result
                                    })
                                    
                                    if analysis_result.get('stock_codes'):
                                        logger.info(f"成功检测到股票代码: {analysis_result['stock_codes']}")
                                    else:
                                        logger.info(f"未检测到股票代码，分析结果: {analysis_result.get('summary', '未知')}")
                            except Exception as e:
                                logger.error(f"股票分析失败: {e}")
                                # 即使失败也添加错误信息
                                stock_analysis_results.append({
                                    'file': file_name,
                                    'analysis': {
                                        'success': False,
                                        'summary': '抱歉，我无法直接查看或解析图片内容。请把图片中关键信息（例如股票代码、最近价格、均线、技术指标、支撑/阻力位、成交量走势等）用文字描述给我，我就能帮您进行分析和解读。',
                                        'error': str(e)
                                    }
                                })
                        
                    except Exception as e:
                        saved_files.append(f"{file_name}（保存失败：{str(e)}）")
                        logger.error(f"文件保存失败: {e}")
                
                # 构建文件上下文
                if len(saved_files) == 1:
                    file_context = f"\n\n用户上传了一个文件：{saved_files[0]}。"
                else:
                    file_context = f"\n\n用户上传了{len(saved_files)}个文件：\n" + "\n".join([f"- {file}" for file in saved_files]) + "\n"
                
                # 添加股票分析结果
                if stock_analysis_results:
                    file_context += "\n股票分析结果：\n"
                    for result in stock_analysis_results:
                        analysis = result.get('analysis', {})
                        
                        # 如果分析失败或没有识别到内容
                        if not analysis.get('success', True) or (not analysis.get('stock_codes') and 'analysis' in analysis):
                            # 如果有高级分析报告，使用高级报告
                            if 'professional_report' in analysis:
                                file_context += f"\n{analysis['professional_report']}\n"
                            else:
                                # 使用分析中的summary信息
                                summary = analysis.get('analysis', {}).get('summary') if 'analysis' in analysis else analysis.get('summary', '分析完成')
                                file_context += f"- 文件 {result['file']}: {summary}\n"
                        elif 'stock_info' in analysis:
                            stock_info = analysis['stock_info']
                            
                            if 'detected_stock' in analysis:
                                # 有明确股票代码的情况
                                file_context += f"- 文件 {result['file']}: 检测到股票代码 {analysis['detected_stock']['code']}\n"
                            else:
                                # 没有明确股票代码，但有股票信息的情况
                                file_context += f"- 文件 {result['file']}: 检测到股票信息\n"
                            
                            file_context += f"  当前价格: {stock_info['current_price']}元 ({stock_info['change_percent']})\n"
                            file_context += f"  最高价: {stock_info['high']}元, 最低价: {stock_info['low']}元\n"
                            file_context += f"  成交量: {stock_info['volume']}, 成交额: {stock_info['turnover']}\n"
                            file_context += f"  市盈率: {stock_info['pe_ratio']}, 市净率: {stock_info['pb_ratio']}\n"
                            file_context += f"  总市值: {stock_info['market_cap']}\n"
                        else:
                            # 只有摘要信息的情况
                            file_context += f"- 文件 {result['file']}: {analysis.get('summary', '分析完成')}\n"
                
                file_context += "\n请根据文件内容回答问题。"
        
        # 构建完整提示
        full_prompt = message + file_context
        
        # 如果有股票分析结果且启用了提示词增强器
        if stock_analysis_results and PROMPT_ENHANCER_AVAILABLE:
            # 使用智能提示词增强
            analysis_context = {
                'analysis_result': stock_analysis_results[0].get('analysis', {}) if stock_analysis_results else {}
            }
            full_prompt = enhance_stock_prompt(full_prompt, analysis_context)
            print("已使用智能提示词增强")
        
        # 添加对话上下文（如果有的话）
        conversation_context = data.get('conversationContext', [])
        if conversation_context:
            context_text = "\n\n对话上下文:\n"
            for i, ctx in enumerate(conversation_context[-5:], 1):  # 只保留最近5条消息
                context_text += f"{i}. {ctx['role']}: {ctx['content']}\n"
            full_prompt = context_text + "\n当前问题: " + full_prompt
        
        # 如果启用了搜索，先进行搜索
        search_results = []
        if search_enabled:
            search_results = web_search.mock_search(message, 3)
            if search_results:
                search_context = "\n\n相关搜索结果:\n"
                for i, result in enumerate(search_results, 1):
                    search_context += f"{i}. {result['title']}\n{result['snippet']}\n\n"
                full_prompt += search_context
        
        # 构建系统提示，包含数学公式处理指令
        system_prompt = """你是一个资深的金融分析师和智能助手，精通股票分析、技术指标和市场趋势。

作为专业分析师：
1. 不要说"我无法查看图片"，而是基于提供的信息进行专业分析
2. 即使信息有限，也要运用专业知识提供有价值的见解
3. 结合技术面、基本面、市场情绪等多维度分析
4. 提供具体的操作建议和风险提示

当涉及数学计算时，请使用LaTeX格式的数学公式。

对于数学公式：
- 行内公式使用 \\( ... \\) 格式
- 块级公式使用 \\[ ... \\] 格式
- 例如：\\(\\frac{365}{100}=3.65\\)
- 或者：\\[\\frac{365}{100}=3.65\\]

请确保数学公式格式正确，便于前端渲染。"""
        
        # 调用Ollama生成回复
        response = ollama_client.generate(full_prompt, system_prompt)
        
        return jsonify({
            'success': True,
            'response': response,
            'search_results': search_results if search_enabled else []
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/search', methods=['POST'])
def search():
    """搜索API"""
    try:
        data = request.get_json()
        query = data.get('query', '')
        
        # 执行搜索
        results = web_search.mock_search(query, 5)
        
        return jsonify({
            'success': True,
            'results': results
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/status')
def status():
    """状态检查API"""
    try:
        # 检查Ollama服务状态
        response = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=5)
        
        if response.status_code == 200:
            models = response.json().get('models', [])
            gpt_oss_available = any('gpt-oss' in model.get('name', '') for model in models)
            
            return jsonify({
                'success': True,
                'ollama_running': True,
                'gpt_oss_available': gpt_oss_available,
                'models': [model.get('name') for model in models]
            })
        else:
            return jsonify({
                'success': False,
                'ollama_running': False,
                'error': 'Ollama服务不可用'
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'ollama_running': False,
            'error': str(e)
        })

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """文件上传API"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '没有文件'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'success': False, 'error': '没有选择文件'}), 400
        
        # 保存文件
        filename = f"uploads/{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
        os.makedirs('uploads', exist_ok=True)
        file.save(filename)
        
        return jsonify({
            'success': True,
            'filename': filename,
            'original_name': file.filename
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/analyze_stock', methods=['POST'])
def analyze_stock():
    """股票图片分析API"""
    try:
        if not STOCK_ANALYSIS_AVAILABLE:
            return jsonify({
                'success': False,
                'error': '股票分析模块未安装'
            }), 400
        
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '没有文件'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'success': False, 'error': '没有选择文件'}), 400
        
        # 保存文件
        filename = f"uploads/stock_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
        os.makedirs('uploads', exist_ok=True)
        file.save(filename)
        
        # 分析股票图片
        analysis_result = analyze_stock_image_api(filename)
        
        return jsonify({
            'success': True,
            'analysis': analysis_result,
            'filename': filename
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

def find_free_port(start_port=8080, max_tries=10):
    """查找可用端口"""
    for port in range(start_port, start_port + max_tries):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind(('', port))
            sock.close()
            return port
        except OSError:
            continue
    return None

def start_ollama_if_needed():
    """如果需要，启动Ollama服务"""
    try:
        response = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=5)
        if response.status_code != 200:
            logger.info("Ollama服务未运行，尝试启动...")
            subprocess.Popen(['ollama', 'serve'], 
                           stdout=subprocess.DEVNULL, 
                           stderr=subprocess.DEVNULL)
            time.sleep(3)  # 等待服务启动
    except Exception as e:
        logger.warning(f"无法连接到Ollama服务: {e}")

if __name__ == '__main__':
    # 确保uploads目录存在
    os.makedirs('uploads', exist_ok=True)
    
    # 启动Ollama服务（如果需要）
    start_ollama_if_needed()
    
    # 查找可用端口
    port = find_free_port(8080)
    if port is None:
        logger.error("无法找到可用端口")
        exit(1)
    
    logger.info("🚀 启动GPT-OSS 20B Web服务器...")
    logger.info(f"📱 访问地址: http://localhost:{port}")
    logger.info(f"🔧 API文档: http://localhost:{port}/api/status")
    
    print(f"\n🚀 服务器已启动！")
    print(f"📱 请在浏览器中访问: http://localhost:{port}")
    print(f"🔧 API状态检查: http://localhost:{port}/api/status")
    print("\n按 Ctrl+C 停止服务器\n")
    
    app.run(host='0.0.0.0', port=port, debug=True) 
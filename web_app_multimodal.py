"""
Web 应用 - Vlog 智能混剪工具（集成多模态 AI）
"""
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
import os
from pathlib import Path
import uuid
from datetime import datetime
import threading
import time

from config import Config
from video_analyzer import VideoAnalyzer
from video_editor import VideoEditor
from music_library import MusicLibrary
from multimodal_ai import get_multimodal_ai, MultimodalAI

app = Flask(__name__)
CORS(app)

# 创建必要的目录
Config.ensure_dirs()

# 创建临时上传目录
UPLOAD_FOLDER = Config.PROJECT_ROOT / 'uploads'
UPLOAD_FOLDER.mkdir(exist_ok=True)
DOWNLOAD_FOLDER = Config.OUTPUT_DIR

# 允许的视频格式
ALLOWED_VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.m4v'}
ALLOWED_AUDIO_EXTENSIONS = {'.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac'}

# 全局任务管理
task_manager = {
    'tasks': {},
    'results': {}
}


# 全局多模态 AI 实例
multimodal_ai = get_multimodal_ai()


def ensure_json_serializable(data):
    """确保数据可以被 JSON 序列化，转换 PosixPath 为字符串"""
    if isinstance(data, dict):
        result = {}
        for key, value in data.items():
            if isinstance(value, Path):
                result[key] = str(value)
            elif isinstance(value, (list, tuple)):
                result[key] = [ensure_json_serializable(item) for item in value]
            elif isinstance(value, dict):
                result[key] = ensure_json_serializable(value)
            else:
                result[key] = value
        return result
    elif isinstance(data, (list, tuple)):
        return [ensure_json_serializable(item) for item in data]
    else:
        return data


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/config', methods=['GET'])
def get_config():
    """获取配置"""
    return jsonify({
        'OUTPUT_DURATION': Config.OUTPUT_DURATION,
        'MAX_INPUT_VIDEOS': Config.MAX_INPUT_VIDEOS,
        'MUSIC_VOLUME': Config.MUSIC_VOLUME,
        'TRANSITION_TYPES': Config.TRANSITION_TYPES,
        'multimodal': {
            'vision_model': multimodal_ai.vision_analyzer.model if hasattr(multimodal_ai, 'vision_analyzer') else 'unknown',
            'tts_model': multimodal_ai.tts_generator.model if hasattr(multimodal_ai, 'tts_generator') else 'unknown'
        }
    })


@app.route('/api/upload', methods=['POST'])
def upload_files():
    """上传文件"""
    # 创建临时会话目录
    session_id = uuid.uuid4().hex
    session_folder = UPLOAD_FOLDER / session_id
    session_folder.mkdir(exist_ok=True)

    uploaded_videos = []
    uploaded_music = None

    # 处理视频文件
    if 'videos' in request.files:
        videos = request.files.getlist('videos')
        for video in videos:
            if video and video.filename:
                ext = Path(video.filename).suffix.lower()
                if ext in ALLOWED_VIDEO_EXTENSIONS:
                    filename = f"{uuid.uuid4().hex}{ext}"
                    filepath = session_folder / filename
                    video.save(str(filepath))
                    # 关键：返回字符串路径，而不是 Path 对象
                    uploaded_videos.append({
                        'name': video.filename,
                        'path': str(filepath)  # 转换为字符串
                    })

    # 处理音乐文件
    if 'music' in request.files:
        music = request.files['music']
        if music and music.filename:
            ext = Path(music.filename).suffix.lower()
            if ext in ALLOWED_AUDIO_EXTENSIONS:
                filename = f"{uuid.uuid4().hex}{ext}"
                filepath = session_folder / filename
                music.save(str(filepath))
                # 关键：返回字符串路径，而不是 Path 对象
                uploaded_music = str(filepath)  # 转换为字符串

    if not uploaded_videos:
        return jsonify({'error': '请至少上传一个视频文件'}), 400

    return jsonify({
        'session_id': session_id,
        'videos': uploaded_videos,
        'music': uploaded_music
    })


@app.route('/api/analyze', methods=['POST'])
def analyze_videos():
    """分析视频（支持传统和视觉分析）"""
    data = request.get_json()
    session_id = data.get('session_id')
    video_paths = data.get('videos', [])  # 修复：直接获取列表，不创建 Path 对象
    use_vision = data.get('use_vision', False)  # 是否使用视觉分析
    
    if not session_id or not video_paths:
        return jsonify({'error': '缺少必要参数'}), 400
    
    print(f"🎬 分析 {len(video_paths)} 个视频（使用视觉: {use_vision}）")
    
    try:
        analyzer = VideoAnalyzer()

        # 从 video 对象中提取 path 字段（兼容前端发送的对象数组格式）
        actual_paths = []
        for v in video_paths:
            if isinstance(v, dict):
                # 如果是字典，提取 path 字段
                path_str = v.get('path')
            else:
                # 如果是字符串，直接使用
                path_str = v

            if path_str:
                actual_paths.append(Path(path_str))

        if not actual_paths:
            return jsonify({'error': '没有有效的视频路径'}), 400

        if use_vision:
            # 使用多模态 AI 进行视觉分析
            ai = multimodal_ai
            results = ai.analyze_video_with_vision(actual_paths)
            method = 'vision'
        else:
            # 使用传统的文本分析
            analyzer = VideoAnalyzer()
            results = analyzer.analyze_batch(actual_paths)
            method = 'basic'
        
        return jsonify({
            'success': True,
            'method': method,
            'analyses': results
        })
        
    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/generate-music', methods=['POST'])
def generate_music():
    """生成背景音乐（使用多模态 AI）"""
    data = request.get_json()
    mood = data.get('mood', 'calm')
    duration = data.get('duration', 30)
    style = data.get('style', 'instrumental')
    
    print(f"🎵 生成背景音乐...")
    print(f"   情绪: {mood}")
    print(f"   时长: {duration} 秒")
    print(f"   风格: {style}")
    
    try:
        ai = multimodal_ai
        music_description = ai.generate_music_description(mood, duration, style)
        
        return jsonify({
            'success': True,
            'music_description': music_description
        })
        
    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/tasks', methods=['POST'])
def create_task():
    """创建剪辑任务"""
    data = request.get_json()
    session_id = data.get('session_id')
    # 修复：直接获取字符串列表，不创建 Path 对象
    video_paths = data.get('videos', [])  # 字符串列表
    music_path = data.get('music')  # 字符串
    analyses = data.get('analyses', [])  # 分析结果字典列表
    config = data.get('config', {})
    use_vision_analysis = config.get('use_vision', False)
    
    if not session_id or not video_paths:
        return jsonify({'error': '缺少必要参数'}), 400
    
    # 创建任务ID
    task_id = data.get('task_id') or uuid.uuid4().hex
    
    print(f"🎬 创建任务 {task_id}...")
    print(f"   视频数量: {len(video_paths)}")
    print(f"   音乐: {music_path}")
    print(f"   使用视觉分析: {use_vision_analysis}")

    try:
        # 从 video 对象中提取 path 字段（兼容前端发送的对象数组格式）
        actual_video_paths = []
        for v in video_paths:
            if isinstance(v, dict):
                # 如果是字典，提取 path 字段
                path_str = v.get('path')
            else:
                # 如果是字符串，直接使用
                path_str = v

            if path_str:
                actual_video_paths.append(path_str)

        if not actual_video_paths:
            return jsonify({'error': '没有有效的视频路径'}), 400

        # 保存任务信息（确保不包含 Path 对象）
        task_manager['tasks'][task_id] = {
            'session_id': session_id,
            'video_paths': actual_video_paths,  # 保存提取后的字符串列表
            'music_path': music_path,  # 保持字符串
            'has_music': music_path is not None,
            'video_count': len(actual_video_paths),
            'status': 'pending',
            'progress': 0,
            'created_at': datetime.now().isoformat()
        }

        # 在后台线程中执行任务
        def run_task():
            try:
                # 更新任务状态
                task_manager['tasks'][task_id]['status'] = 'analyzing'
                task_manager['tasks'][task_id]['progress'] = 10
                task_manager['tasks'][task_id]['message'] = '正在分析视频...'

                # 在这里将字符串路径转换为 Path 对象
                path_objects = [Path(p) for p in actual_video_paths]
                actual_music_path = Path(music_path) if music_path else None
                
                # 如果没有提供分析结果，则进行分析
                if not analyses:
                    ai = multimodal_ai if use_vision_analysis else VideoAnalyzer()
                    
                    if use_vision_analysis:
                        results = ai.analyze_video_with_vision(actual_video_paths)
                        method = 'vision'
                    else:
                        results = ai.analyze_batch(actual_video_paths)
                        method = 'basic'
                    
                    # 将分析结果转换为字符串路径（避免 Path 对象）
                    safe_analyses = []
                    for r in results:
                        safe_analyses.append({
                            'path': str(r['path']),  # 转换为字符串
                            'name': r['name'],
                            'duration': r['duration'],
                            'mood': r['mood'],
                            'score': r['score'],
                            'description': r['description'],
                            'highlights': r['highlights']
                        })
                    
                    task_manager['tasks'][task_id]['progress'] = 30
                    task_manager['tasks'][task_id]['message'] = '分析完成，正在规划剪辑...'
                    task_manager['tasks'][task_id]['method'] = method
                    task_manager['tasks'][task_id]['analysis_result'] = safe_analyses
                else:
                    # 使用提供的分析结果
                    task_manager['tasks'][task_id]['method'] = 'pre-analyzed'
                
                task_manager['tasks'][task_id]['status'] = 'editing'
                task_manager['tasks'][task_id]['progress'] = 50
                task_manager['tasks'][task_id]['message'] = '正在剪辑视频...'

                editor = VideoEditor()
                output_path = editor.edit(safe_analyses, actual_music_path)
                
                # 任务完成
                task_manager['tasks'][task_id]['status'] = 'completed'
                task_manager['tasks'][task_id]['progress'] = 100
                task_manager['tasks'][task_id]['message'] = '剪辑完成'
                task_manager['tasks'][task_id]['output_file'] = output_path.name
                task_manager['tasks'][task_id]['output_path'] = str(output_path)
                task_manager['tasks'][task_id]['result'] = {
                    'output_file': output_path.name,
                    'output_path': str(output_path),
                    'download_url': f'/api/download/{output_path.name}'
                }
                
                print(f"✅ 任务 {task_id} 完成！")
                print(f"   输出: {output_path}")
                
            except Exception as e:
                import traceback
                task_manager['tasks'][task_id]['status'] = 'failed'
                task_manager['tasks'][task_id]['progress'] = 0
                task_manager['tasks'][task_id]['message'] = f'错误: {str(e)}'
                task_manager['tasks'][task_id]['error'] = traceback.format_exc()
                print(f"❌ 任务 {task_id} 失败: {e}")
        
        # 启动后台线程
        thread = threading.Thread(target=run_task)
        thread.daemon = True
        thread.start()
        
        # 返回初始任务信息（所有值都是字符串）
        return jsonify({
            'success': True,
            'task_id': task_id,
            'status': 'pending',
            'message': '任务已创建，正在处理'
        })
        
    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/tasks/<task_id>', methods=['GET'])
def get_task_status(task_id):
    """获取任务状态"""
    task = task_manager['tasks'].get(task_id)
    
    if not task:
        return jsonify({'error': '任务不存在'}), 404
    
    # 确保所有返回值都是 JSON 可序列化的
    # 将 Path 对象转换为字符串
    safe_task = {}
    for key, value in task.items():
        if isinstance(value, Path):
            safe_task[key] = str(value)
        elif isinstance(value, (list, tuple)):
            safe_task[key] = [str(v) if isinstance(v, Path) else v for v in value]
        elif isinstance(value, dict):
            safe_dict = {}
            for k, v in value.items():
                if isinstance(v, Path):
                    safe_dict[k] = str(v)
                else:
                    safe_dict[k] = v
            safe_task[key] = safe_dict
        else:
            safe_task[key] = value
    
    return jsonify(safe_task)


@app.route('/api/tasks', methods=['GET'])
def list_tasks():
    """列出所有任务"""
    tasks = list(task_manager['tasks'].values())
    
    # 确保所有任务数据都是 JSON 可序列化的
    safe_tasks = []
    for task in tasks:
        safe_task = {}
        for key, value in task.items():
            if isinstance(value, Path):
                safe_task[key] = str(value)
            elif isinstance(value, (list, tuple)):
                safe_task[key] = [str(v) if isinstance(v, Path) else v for v in value]
            elif isinstance(value, dict):
                safe_dict = {}
                for k, v in value.items():
                    if isinstance(v, Path):
                        safe_dict[k] = str(v)
                    else:
                        safe_dict[k] = v
                safe_task[key] = safe_dict
            else:
                safe_task[key] = value
        safe_tasks.append(safe_task)
    
    return jsonify({
        'tasks': safe_tasks
    })


@app.route('/api/download/<filename>', methods=['GET'])
def download_file(filename):
    """下载文件"""
    try:
        return send_from_directory(str(DOWNLOAD_FOLDER), filename, as_attachment=True)
    except Exception as e:
        return jsonify({'error': str(e)}), 404


@app.route('/api/music/list', methods=['GET'])
def list_music():
    """列出音乐库"""
    library = MusicLibrary()
    return jsonify({
        'music': library.list_music()
    })


@app.route('/api/status', methods=['GET'])
def get_status():
    """获取系统状态"""
    return jsonify({
        'status': 'running',
        'version': '2.0.0-multimodal',
        'ffmpeg_available': os.system('which ffmpeg > /dev/null 2>&1') == 0,
        'output_dir': str(Config.OUTPUT_DIR),
        'inputs_dir': str(Config.INPUT_DIR),
        'music_dir': str(Config.MUSIC_DIR),
        'active_tasks': len([t for t in task_manager['tasks'].values() if t['status'] == 'processing']),
        'multimodal_features': {
            'vision_analysis': True,
            'music_generation': True,
            'background_music_library': os.listdir(str(Config.MUSIC_DIR)) if Config.MUSIC_DIR.exists() else []
        }
    })


if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("🚀 Vlog 智能混剪工具 - Web 版本（多模态 AI）")
    print("=" * 60)
    
    print(f"\n📂 输出目录: {Config.OUTPUT_DIR}")
    print(f"📂 输入目录: {Config.INPUT_DIR}")
    print(f"📂 音乐目录: {Config.MUSIC_DIR}")
    
    print(f"\n🌐 访问地址:")
    print(f"   http://127.0.0.1:5001")
    print(f"   http://localhost:5001")
    print(f"   http://198.18.0.1:5001")
    
    print(f"\n🎬 新功能:")
    print(f"   ✅ GLM-4V 视觉分析")
    print(f"   ✅ GLM-TTS 音乐生成")
    print(f"   ✅ 智能剪辑任务管理")
    
    print("\n" + "=" * 60)
    print("✅ 服务已启动，支持远程调用")
    print("=" * 60 + "\n")
    
    app.run(host='0.0.0.0', port=5001, debug=True)

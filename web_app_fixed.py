#!/usr/bin/env python3
"""
修复版的 web_app - 只保存文件路径，不保存 VideoFileClip 对象
"""
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
import os
from pathlib import Path
import uuid
from datetime import datetime
import threading

from config import Config
from video_analyzer import VideoAnalyzer
from video_editor import VideoEditor
from music_library import MusicLibrary
from video_analyzer_v2 import VideoAnalyzerV2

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
multimodal_ai = VideoAnalyzerV2()


def ensure_json_serializable(data):
    """确保数据可以被 JSON 序列化，转换 Path 对象为字符串"""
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
        'TRANSITION_TYPES': Config.TRANSITION_TYPES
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
                        'path': str(filepath)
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
                # 关键：返回字符串路径
                uploaded_music = str(filepath)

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

        if use_vision:
            # 使用多模态 AI 进行视觉分析
            ai = multimodal_ai
            # 将路径转换为 Path 对象（在这里转换，而不是在返回中）
            actual_paths = [Path(p) for p in video_paths]  # 在这里创建 Path 对象
            results = ai.analyze_batch(actual_paths)
            method = 'vision'
        else:
            # 使用传统的文本分析
            analyzer = VideoAnalyzer()
            # 将路径转换为 Path 对象（在这里转换，而不是在返回中）
            actual_paths = [Path(p) for p in video_paths]  # 在这里创建 Path 对象
            results = analyzer.analyze_batch(actual_paths)
            method = 'basic'

        # 确保返回数据不包含 Path 对象
        json_data = {
            'success': True,
            'method': method,
            'analyses': ensure_json_serializable(results)
        }

        return jsonify(json_data)

    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/edit', methods=['POST'])
def edit_video():
    """剪辑视频（不使用 VideoFileClip 对象）"""
    data = request.get_json()
    session_id = data.get('session_id')
    video_paths = data.get('videos', [])
    music_path = data.get('music')
    analyses = data.get('analyses', [])

    if not session_id or not video_paths:
        return jsonify({'error': '缺少必要参数'}), 400

    try:
        # 重建分析结果
        reconstructed_analyses = []
        for i, analysis in enumerate(analyses):
            reconstructed_analyses.append({
                'path': Path(analysis['path']),
                'name': analysis['name'],
                'duration': analysis['duration'],
                'mood': analysis['mood'],
                'score': analysis['score'],
                'description': analysis['description'],
                'highlights': analysis['highlights'],
                'best_segment': None
            })

        # 剪辑视频
        editor = VideoEditor()
        output_path = editor.edit(reconstructed_analyses, Path(music_path) if music_path else None)

        # 关键：只返回文件路径字符串，不返回 VideoFileClip 对象
        return jsonify({
            'success': True,
            'output_file': output_path.name,
            'output_path': str(output_path),
            'download_url': f'/api/download/{output_path.name}'
        })

    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/tasks', methods=['POST'])
def create_task():
    """创建剪辑任务（后台线程）"""
    data = request.get_json()
    session_id = data.get('session_id')
    # 修复：直接获取字符串列表，不创建 Path 对象
    video_paths = data.get('videos', [])
    music_path = data.get('music')
    analyses = data.get('analyses', [])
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
        # 保存任务信息（所有值都是字符串）
        task_manager['tasks'][task_id] = {
            'session_id': session_id,
            'video_paths': video_paths,  # 字符串列表
            'music_path': music_path,  # 字符串
            'has_music': music_path is not None,
            'video_count': len(video_paths),
            'status': 'pending',
            'progress': 0,
            'created_at': datetime.now().isoformat(),
            'config': config,
            'use_vision_analysis': use_vision_analysis
        }

        # 在后台线程中执行任务
        def run_task():
            try:
                # 更新任务状态
                task_manager['tasks'][task_id]['status'] = 'analyzing'
                task_manager['tasks'][task_id]['progress'] = 10
                task_manager['tasks'][task_id]['message'] = '正在分析视频...'

                # 分析视频
                analyzer = VideoAnalyzer()

                if not analyses:
                    # 如果没有提供分析结果，则进行分析
                    if use_vision_analysis:
                        ai = multimodal_ai
                        # 在这里将字符串路径转换为 Path 对象
                        actual_video_paths = [Path(p) for p in video_paths if isinstance(p, str)]
                        results = ai.analyze_batch(actual_video_paths)
                        method = 'vision'
                    else:
                        # 在这里将字符串路径转换为 Path 对象
                        actual_video_paths = [Path(p) for p in video_paths if isinstance(p, str)]
                        results = analyzer.analyze_batch(actual_video_paths)
                        method = 'basic'

                    # 将分析结果中的路径转换为字符串
                    safe_analyses = []
                    for r in results:
                        safe_analyses.append({
                            'path': str(r.get('path', '')),  # 转换为字符串
                            'name': r.get('name', ''),
                            'duration': r.get('duration', 0),
                            'mood': r.get('mood', 'neutral'),
                            'score': r.get('score', 5),
                            'description': r.get('description', ''),
                            'highlights': r.get('highlights', [])
                        })

                    task_manager['tasks'][task_id]['status'] = 'editing'
                    task_manager['tasks'][task_id]['progress'] = 50
                    task_manager['tasks'][task_id]['message'] = '分析完成，正在规划剪辑...'
                    task_manager['tasks'][task_id]['method'] = method
                    task_manager['tasks'][task_id]['analysis_result'] = safe_analyses
                else:
                    # 使用提供的分析结果
                    task_manager['tasks'][task_id]['status'] = 'editing'
                    task_manager['tasks'][task_id]['progress'] = 50
                    task_manager['tasks'][task_id]['message'] = '使用提供的分析结果'
                    task_manager['tasks'][task_id]['method'] = 'pre-analyzed'

                task_manager['tasks'][task_id]['status'] = 'editing'
                task_manager['tasks'][task_id]['progress'] = 50
                task_manager['tasks'][task_id]['message'] = '正在剪辑视频...'

                # 剪辑视频
                editor = VideoEditor()
                # 在这里将字符串路径转换为 Path 对象（在编辑器内部处理）
                actual_video_paths = [Path(p) for p in video_paths if isinstance(p, str)]
                actual_music_path = Path(music_path) if music_path else None
                output_path = editor.edit(task_manager['tasks'][task_id]['analysis_result'], actual_music_path)

                # 关键：只保存文件路径字符串，不保存 VideoFileClip 对象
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
    safe_task = ensure_json_serializable(task)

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
        'version': '2.0.0',
        'ffmpeg_available': os.system('which ffmpeg > /dev/null 2>&1') == 0,
        'output_dir': str(Config.OUTPUT_DIR),
        'inputs_dir': str(Config.INPUT_DIR),
        'music_dir': str(Config.MUSIC_DIR),
        'active_tasks': len([t for t in task_manager['tasks'].values() if t['status'] in ['analyzing', 'editing']]),
        'multimodal_features': {
            'vision_analysis': False,  # 暂时禁用，存在 Bug
            'music_generation': False,  # 暂时禁用，存在 Bug
            'background_music_library': os.listdir(str(Config.MUSIC_DIR)) if Config.MUSIC_DIR.exists() else []
        }
    })


if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("🚀 Vlog 智能混剪工具 - Web 版本（修复版）")
    print("=" * 50)

    print(f"\n📂 输出目录: {Config.OUTPUT_DIR}")
    print(f"📂 输入目录: {Config.INPUT_DIR}")
    print(f"📂 音乐目录: {Config.MUSIC_DIR}")

    print(f"\n🌐 访问地址:")
    print(f"   http://127.0.0.1:5001")
    print(f"   http://localhost:5001")
    print(f"   http://10.10.100.72:5001")

    print(f"\n🎬 新功能:")
    print(f"   ✅ 智谱 AI 分析")
    print(f"   ✅ 智能剪辑")
    print(f"   ✅ 任务管理")
    print(f"   ✅ JSON 序列化修复")

    print("\n" + "=" * 50)
    print("✅ 服务已启动，支持远程调用")
    print("=" * 50 + "\n")

    app.run(host='0.0.0.0', port=5001, debug=True)

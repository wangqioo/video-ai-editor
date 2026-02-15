#!/usr/bin/env python3
"""
Web 应用 - 修复版本 - 确保所有数据都是 JSON 可序列化的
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

app = Flask(__name__)
CORS(app)

# 创建必要的目录
Config.ensure_dirs()

# 创建临时上传目录
UPLOAD_FOLDER = str(Config.PROJECT_ROOT / 'uploads')  # 确保是字符串
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DOWNLOAD_FOLDER = str(Config.OUTPUT_DIR)  # 确保是字符串

# 允许的视频格式
ALLOWED_VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.m4v'}
ALLOWED_AUDIO_EXTENSIONS = {'.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac'}

# 全局任务管理
task_manager = {
    'tasks': {},
    'results': {}
}


def to_string(path_obj):
    """将 Path 对象转换为字符串"""
    if isinstance(path_obj, Path):
        return str(path_obj)
    return path_obj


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
    session_folder = Path(UPLOAD_FOLDER) / session_id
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
                
                # 关键：返回字符串路径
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
    """分析视频"""
    data = request.get_json()
    session_id = data.get('session_id')
    # 直接获取字符串列表，不创建 Path 对象
    video_paths = data.get('videos', [])  # 字符串列表
    
    if not session_id or not video_paths:
        return jsonify({'error': '缺少必要参数'}), 400
    
    print(f"🎬 分析 {len(video_paths)} 个视频")
    
    try:
        analyzer = VideoAnalyzer()
        # 在这里将字符串转换为 Path 对象（在分析器内部处理）
        actual_paths = [Path(p) for p in video_paths]
        results = analyzer.analyze_batch(actual_paths)
        
        # 确保返回数据不包含 Path 对象
        json_results = []
        for r in results:
            json_results.append({
                'name': r['name'],
                'duration': r['duration'],
                'mood': r['mood'],
                'score': r['score'],
                'description': r['description'],
                'highlights': r['highlights']
            })
        
        return jsonify({
            'success': True,
            'analyses': json_results
        })
        
    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/edit', methods=['POST'])
def edit_video():
    """剪辑视频"""
    data = request.get_json()
    session_id = data.get('session_id')
    # 直接获取字符串列表
    video_paths = data.get('videos', [])  # 字符串列表
    music_path = data.get('music')  # 字符串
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

        editor = VideoEditor()
        
        # 在这里转换为 Path 对象（在编辑器内部处理）
        actual_music_path = Path(music_path) if music_path else None
        
        output_path = editor.edit(reconstructed_analyses, actual_music_path)
        
        return jsonify({
            'success': True,
            'output_file': output_path.name,
            'output_path': str(output_path),  # 转换为字符串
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
    """创建剪辑任务"""
    data = request.get_json()
    session_id = data.get('session_id')
    # 直接获取字符串列表
    video_paths = data.get('videos', [])  # 字符串列表
    music_path = data.get('music')  # 字符串
    analyses = data.get('analyses', [])
    config = data.get('config', {})
    
    if not session_id or not video_paths:
        return jsonify({'error': '缺少必要参数'}), 400
    
    # 创建任务ID
    task_id = data.get('task_id') or uuid.uuid4().hex
    
    print(f"🎬 创建任务 {task_id}")
    print(f"   视频数量: {len(video_paths)}")
    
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
            'config': config
        }
        
        # 在后台线程中执行任务
        def run_task():
            try:
                # 更新任务状态
                task_manager['tasks'][task_id]['status'] = 'analyzing'
                task_manager['tasks'][task_id]['progress'] = 10
                task_manager['tasks'][task_id]['message'] = '正在分析视频...'
                
                # 如果没有提供分析结果，则进行分析
                if not analyses:
                    analyzer = VideoAnalyzer()
                    # 在这里将字符串转换为 Path 对象
                    actual_paths = [Path(p) for p in video_paths]
                    results = analyzer.analyze_batch(actual_paths)
                    
                    # 将分析结果转换为字符串路径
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
                    
                    task_manager['tasks'][task_id]['status'] = 'editing'
                    task_manager['tasks'][task_id]['progress'] = 50
                    task_manager['tasks'][task_id]['message'] = '分析完成，正在规划剪辑...'
                    task_manager['tasks'][task_id]['analysis_result'] = safe_analyses
                else:
                    # 使用提供的分析结果
                    task_manager['tasks'][task_id]['status'] = 'editing'
                    task_manager['tasks'][task_id]['progress'] = 50
                    task_manager['tasks'][task_id]['message'] = '使用提供的分析结果'
                    task_manager['tasks'][task_id]['analysis_result'] = analyses
                
                task_manager['tasks'][task_id]['status'] = 'editing'
                task_manager['tasks'][task_id]['progress'] = 50
                task_manager['tasks'][task_id]['message'] = '正在剪辑视频...'
                
                # 剪辑视频
                editor = VideoEditor()
                # 在这里将字符串路径转换为 Path 对象
                actual_paths = [Path(p) for p in video_paths]
                actual_music_path = Path(music_path) if music_path else None
                actual_analyses = []
                for a in task_manager['tasks'][task_id]['analysis_result']:
                    actual_analyses.append({
                        'path': Path(a['path']),
                        'name': a['name'],
                        'duration': a['duration'],
                        'mood': a['mood'],
                        'score': a['score'],
                        'description': a['description'],
                        'highlights': a['highlights'],
                        'best_segment': None
                    })
                
                output_path = editor.edit(actual_analyses, actual_music_path)
                
                # 关键：只保存字符串路径，不保存 Path 对象或 VideoFileClip 对象
                task_manager['tasks'][task_id]['status'] = 'completed'
                task_manager['tasks'][task_id]['progress'] = 100
                task_manager['tasks'][task_id]['message'] = '剪辑完成'
                task_manager['tasks'][task_id]['output_file'] = output_path.name
                task_manager['tasks'][task_id]['output_path'] = str(output_path)  # 转换为字符串
                task_manager['tasks'][task_id]['result'] = {
                    'output_file': output_path.name,
                    'output_path': str(output_path),  # 转换为字符串
                    'download_url': f'/api/download/{output_path.name}'
                }
                
                print(f"✅ 任务 {task_id} 完成！")
                print(f"   输出: {output_path}")
                
            except Exception as e:
                import traceback
                task_manager['tasks'][task_id]['status'] = 'failed'
                task_manager['tasks'][task_id]['progress'] = 0
                task_manager['tasks'][task_id]['message'] = f'错误: {str(e)}'
                task_manager['tasks'][task_id]['error'] = str(e)  # 确保是字符串
                print(f"❌ 任务 {task_id} 失败: {e}")
        
        # 启动后台线程
        thread = threading.Thread(target=run_task)
        thread.daemon = True
        thread.start()
        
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
    
    return jsonify(task)


@app.route('/api/tasks', methods=['GET'])
def list_tasks():
    """列出所有任务"""
    tasks = list(task_manager['tasks'].values())
    
    return jsonify({
        'tasks': tasks
    })


@app.route('/api/download/<filename>', methods=['GET'])
def download_file(filename):
    """下载文件"""
    try:
        # 关键：DOWNLOAD_FOLDER 是字符串
        return send_from_directory(DOWNLOAD_FOLDER, filename, as_attachment=True)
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
        'active_tasks': len([t for t in task_manager['tasks'].values() if t['status'] == 'editing'])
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
    print("=" * 50 + "\n")

    app.run(host='0.0.0.0', port=5001, debug=True)

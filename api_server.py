"""
API 服务器 - 支持局域网远程调用
提供 REST API 和 WebSocket 接口
"""
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room
import os
import sys
import uuid
from pathlib import Path
from datetime import datetime
import threading

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config import Config
from video_analyzer import VideoAnalyzer
from video_editor import VideoEditor
from music_library import MusicLibrary
from task_manager import TaskManager, TaskStatus

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB

# 启用 CORS
CORS(app, resources={
    r"/api/*": {
        "origins": "*",
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})

# SocketIO 配置
socketio = SocketIO(
    app,
    cors_allowed_origins="*",
    async_mode='threading',
    logger=False,
    engineio_logger=False
)

# 任务管理器
task_manager = TaskManager()

# 创建必要的目录
Config.ensure_dirs()

# 创建临时上传目录
UPLOAD_FOLDER = Config.PROJECT_ROOT / 'uploads'
UPLOAD_FOLDER.mkdir(exist_ok=True)
DOWNLOAD_FOLDER = Config.OUTPUT_DIR

# 允许的视频格式
ALLOWED_VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.m4v'}
ALLOWED_AUDIO_EXTENSIONS = {'.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac'}


# ============ WebSocket 事件处理 ============

@socketio.on('connect')
def handle_connect():
    """客户端连接"""
    print(f"客户端连接: {request.sid}")
    emit('connected', {'status': 'ok', 'message': '已连接到服务器'})


@socketio.on('disconnect')
def handle_disconnect():
    """客户端断开"""
    print(f"客户端断开: {request.sid}")


@socketio.on('join_task')
def handle_join_task(data):
    """加入任务房间，接收进度更新"""
    task_id = data.get('task_id')
    if task_id:
        join_room(f'task_{task_id}')
        print(f"客户端 {request.sid} 加入任务: {task_id}")

        # 发送当前任务状态
        task = task_manager.get_task(task_id)
        if task:
            emit('task_update', {
                'task_id': task_id,
                'status': task.status.value,
                'progress': task.progress,
                'message': task.message,
                'result': task.result,
                'error': task.error
            })


@socketio.on('leave_task')
def handle_leave_task(data):
    """离开任务房间"""
    task_id = data.get('task_id')
    if task_id:
        leave_room(f'task_{task_id}')
        print(f"客户端 {request.sid} 离开任务: {task_id}")


def emit_task_progress(task_id: str, task):
    """发送任务进度到所有订阅的客户端"""
    socketio.emit('task_update', {
        'task_id': task_id,
        'status': task.status.value,
        'progress': task.progress,
        'message': task.message,
        'result': task.result,
        'error': task.error
    }, room=f'task_{task_id}')


# ============ REST API ============

@app.route('/')
def index():
    """API 文档主页"""
    return jsonify({
        'name': 'Vlog 智能混剪工具 API',
        'version': '2.0.0',
        'description': '支持局域网远程调用的视频剪辑服务',
        'endpoints': {
            'POST /api/upload': '上传视频和音乐文件',
            'POST /api/tasks': '创建剪辑任务',
            'GET /api/tasks/<task_id>': '查询任务状态',
            'GET /api/tasks': '列出所有任务',
            'DELETE /api/tasks/<task_id>': '删除任务',
            'POST /api/tasks/<task_id>/cancel': '取消任务',
            'GET /api/download/<filename>': '下载输出视频',
            'GET /api/music/list': '列出音乐库',
            'GET /api/config': '获取配置'
        },
        'websocket': {
            'join_task': '加入任务房间接收进度',
            'leave_task': '离开任务房间',
            'task_update': '接收任务进度更新'
        }
    })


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
    try:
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
                    uploaded_music = str(filepath)

        if not uploaded_videos:
            return jsonify({'error': '请至少上传一个视频文件'}), 400

        return jsonify({
            'session_id': session_id,
            'videos': uploaded_videos,
            'music': uploaded_music
        })

    except Exception as e:
        import traceback
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500


@app.route('/api/tasks', methods=['POST'])
def create_task():
    """创建剪辑任务"""
    try:
        data = request.get_json()
        session_id = data.get('session_id') or uuid.uuid4().hex
        video_paths = [Path(v['path']) for v in data.get('videos', [])]
        music_path = Path(data.get('music')) if data.get('music') else None

        # 可选参数
        analyses = data.get('analyses')  # 如果已有分析结果
        config = data.get('config', {})  # 自定义配置

        if not video_paths:
            return jsonify({'error': '缺少视频文件'}), 400

        # 创建任务
        task_id = data.get('task_id') or uuid.uuid4().hex
        task = task_manager.create_task(
            task_id=task_id,
            metadata={
                'session_id': session_id,
                'video_count': len(video_paths),
                'has_music': music_path is not None,
                'config': config,
                'video_paths': [str(p) for p in video_paths],  # 转换为字符串
                'music_path': str(music_path) if music_path else None  # 转换为字符串
            }
        )

        # 注册进度回调（通过 WebSocket 发送）
        task_manager.register_progress_callback(task_id, lambda t: emit_task_progress(task_id, t))

        # 在后台线程中执行任务
        def run_task():
            try:
                task_manager.set_status(task_id, TaskStatus.PROCESSING, '正在初始化...')

                # 1. 分析视频（如果没有提供）
                task_manager.update_progress(task_id, 10, '正在分析视频...')
                analyzer = VideoAnalyzer()

                if analyses:
                    # 使用提供的分析结果
                    reconstructed_analyses = []
                    for i, analysis in enumerate(analyses):
                        reconstructed_analyses.append({
                            'path': video_paths[i],
                            'name': analysis.get('name', Path(video_paths[i]).name),
                            'duration': analysis.get('duration', 0),
                            'mood': analysis.get('mood', 'neutral'),
                            'score': analysis.get('score', 5),
                            'description': analysis.get('description', ''),
                            'highlights': analysis.get('highlights', []),
                            'best_segment': None
                        })
                    analyses_data = reconstructed_analyses
                else:
                    # 执行分析
                    analyses_data = analyzer.analyze_batch(video_paths)
                    task_manager.update_progress(task_id, 40, '视频分析完成')

                # 2. 剪辑视频
                task_manager.update_progress(task_id, 50, '正在剪辑视频...')
                editor = VideoEditor()

                # 应用自定义配置（如果有）
                if config:
                    if 'output_duration' in config:
                        editor.output_duration = config['output_duration']
                    if 'music_volume' in config:
                        editor.music_volume = config['music_volume']

                output_path = editor.edit(analyses_data, music_path)
                task_manager.update_progress(task_id, 90, '正在导出视频...')

                # 3. 完成
                # 确保文件名正确（只取文件名，不包含路径）
                output_filename = Path(output_path).name
                
                # 验证文件是否存在
                if not Path(output_path).exists():
                    raise Exception(f"输出文件不存在: {output_path}")
                
                task_manager.set_result(task_id, {
                    'output_file': output_filename,
                    'output_path': str(output_path),
                    'download_url': f'/api/download/{output_filename}',
                    'analyses': analyses_data
                })
                
                print(f"✅ 任务完成，文件: {output_filename}")
                task_manager.update_progress(task_id, 100, '剪辑完成！')

            except Exception as e:
                import traceback
                error_msg = f'{str(e)}\n{traceback.format_exc()}'
                task_manager.set_error(task_id, error_msg)
                task_manager.update_progress(task_id, 0, f'失败: {str(e)}')

        # 启动后台任务
        thread = threading.Thread(target=run_task)
        thread.daemon = True
        thread.start()

        return jsonify({
            'success': True,
            'task_id': task_id,
            'status': TaskStatus.PENDING.value,
            'message': '任务已创建，正在处理'
        })

    except Exception as e:
        import traceback
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500


def _serialize_metadata(metadata):
    """序列化 metadata，将 Path 对象转换为字符串"""
    if isinstance(metadata, dict):
        return {k: _serialize_metadata(v) for k, v in metadata.items()}
    elif isinstance(metadata, list):
        return [_serialize_metadata(v) for v in metadata]
    elif isinstance(metadata, Path):
        return str(metadata)
    else:
        return metadata


@app.route('/api/tasks', methods=['GET'])
def list_tasks():
    """列出所有任务"""
    status_filter = request.args.get('status')
    status_enum = TaskStatus(status_filter) if status_filter else None

    tasks = task_manager.list_tasks(status_enum)

    result = []
    for task in tasks:
        # 序列化 result，处理 Path 对象
        task_result = _serialize_metadata(task.result) if task.result else None
        
        result.append({
            'task_id': task.task_id,
            'status': task.status.value,
            'progress': task.progress,
            'message': task.message,
            'result': task_result,
            'error': task.error,
            'created_at': task.created_at.isoformat(),
            'started_at': task.started_at.isoformat() if task.started_at else None,
            'completed_at': task.completed_at.isoformat() if task.completed_at else None,
            'metadata': _serialize_metadata(task.metadata)
        })

    return jsonify({'tasks': result})


@app.route('/api/tasks/<task_id>', methods=['GET'])
def get_task(task_id):
    """查询任务状态"""
    task = task_manager.get_task(task_id)

    if not task:
        return jsonify({'error': '任务不存在'}), 404

    # 序列化 result，处理 Path 对象
    result = _serialize_metadata(task.result) if task.result else None

    return jsonify({
        'task_id': task.task_id,
        'status': task.status.value,
        'progress': task.progress,
        'message': task.message,
        'result': result,
        'error': task.error,
        'created_at': task.created_at.isoformat(),
        'started_at': task.started_at.isoformat() if task.started_at else None,
        'completed_at': task.completed_at.isoformat() if task.completed_at else None,
        'metadata': _serialize_metadata(task.metadata)
    })


@app.route('/api/tasks/<task_id>/cancel', methods=['POST'])
def cancel_task(task_id):
    """取消任务"""
    task = task_manager.get_task(task_id)

    if not task:
        return jsonify({'error': '任务不存在'}), 404

    if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
        return jsonify({'error': '任务已完成，无法取消'}), 400

    task_manager.set_status(task_id, TaskStatus.CANCELLED, '任务已取消')

    return jsonify({
        'success': True,
        'message': '任务已取消'
    })


@app.route('/api/tasks/<task_id>', methods=['DELETE'])
def delete_task(task_id):
    """删除任务"""
    success = task_manager.delete_task(task_id)

    if not success:
        return jsonify({'error': '任务不存在'}), 404

    return jsonify({
        'success': True,
        'message': '任务已删除'
    })


@app.route('/api/download/<filename>', methods=['GET'])
def download_file(filename):
    """下载文件"""
    try:
        # 安全检查：防止路径遍历攻击
        # 检查是否包含路径分隔符或相对路径
        if ('..' in filename or 
            '/' in filename or 
            '\\' in filename or
            filename.startswith('/') or
            filename.startswith('\\')):
            return jsonify({
                'error': 'Invalid filename',
                'message': 'Filename cannot contain path separators or relative paths'
            }), 400
        
        file_path = Path(DOWNLOAD_FOLDER) / filename
        
        # 检查文件是否存在
        if not file_path.exists():
            # 列出目录中的文件用于调试
            existing_files = [f.name for f in Path(DOWNLOAD_FOLDER).glob('*.mp4')][:10]
            return jsonify({
                'error': f'File not found: {filename}',
                'requested_file': filename,
                'download_folder': str(DOWNLOAD_FOLDER),
                'existing_files': existing_files,
                'hint': 'Check if the file exists in the outputs directory'
            }), 404
        
        return send_from_directory(str(DOWNLOAD_FOLDER), filename, as_attachment=True)
    except Exception as e:
        import traceback
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/music/list', methods=['GET'])
def list_music():
    """列出音乐库"""
    library = MusicLibrary()
    return jsonify({
        'music': library.list_music()
    })


@app.route('/api/files/list', methods=['GET'])
def list_output_files():
    """列出输出目录中的所有文件（调试用）"""
    try:
        files = []
        for f in Path(DOWNLOAD_FOLDER).glob('*.mp4'):
            files.append({
                'name': f.name,
                'size': f.stat().st_size,
                'modified': f.stat().st_mtime
            })
        
        # 按修改时间排序
        files.sort(key=lambda x: x['modified'], reverse=True)
        
        return jsonify({
            'folder': str(DOWNLOAD_FOLDER),
            'file_count': len(files),
            'files': files[:20]  # 只返回最近20个
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/copy/generate', methods=['POST'])
def generate_copy():
    """
    根据视频分析结果生成文案
    
    请求体:
    {
        "analyses": [...],  // 视频分析结果（可选，如果有 task_id 则从任务获取）
        "task_id": "xxx",   // 任务ID（可选）
        "style": "douyin",  // 风格: douyin, xiaohongshu, formal
        "tone": "casual",   // 语气: casual, humorous, emotional, professional
        "versions": 1       // 生成版本数量（1-3）
    }
    """
    try:
        from copywriter import AICopywriter
        
        data = request.get_json()
        analyses = data.get('analyses')
        task_id = data.get('task_id')
        style = data.get('style', 'douyin')
        tone = data.get('tone', 'casual')
        versions = min(data.get('versions', 1), 3)
        
        # 如果没有 analyses，尝试从任务获取
        if not analyses and task_id:
            task = task_manager.get_task(task_id)
            if task and task.result:
                analyses = task.result.get('analyses', [])
        
        if not analyses:
            return jsonify({'error': '缺少视频分析数据，请提供 analyses 或有效的 task_id'}), 400
        
        writer = AICopywriter()
        
        if versions > 1:
            # 生成多个版本
            copies = writer.generate_multiple_versions(analyses, versions)
            return jsonify({
                'success': True,
                'copies': copies,
                'count': len(copies)
            })
        else:
            # 生成单个版本
            copy = writer.generate_copy(analyses, style, tone)
            return jsonify({
                'success': True,
                'copy': copy
            })
    
    except Exception as e:
        import traceback
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500


@app.route('/api/transitions', methods=['GET'])
def list_transitions():
    """列出可用的转场效果"""
    from transitions import AVAILABLE_TRANSITIONS
    
    transition_info = {
        'fade': {'name': '淡入淡出', 'description': '经典转场，平滑过渡', 'style': 'classic'},
        'crossfade': {'name': '交叉溶解', 'description': '两个画面叠加过渡', 'style': 'classic'},
        'zoom': {'name': '缩放转场', 'description': '画面缩放效果，抖音热门', 'style': 'douyin'},
        'flash_white': {'name': '闪白转场', 'description': '屏幕闪白，抖音热门', 'style': 'douyin'},
        'glitch': {'name': '故障转场', 'description': '故障艺术风格，抖音热门', 'style': 'douyin'},
        'shake': {'name': '抖动转场', 'description': '画面抖动效果', 'style': 'douyin'},
    }
    
    transitions = []
    for t in AVAILABLE_TRANSITIONS:
        info = transition_info.get(t, {'name': t, 'description': '', 'style': 'other'})
        transitions.append({
            'id': t,
            **info
        })
    
    return jsonify({
        'transitions': transitions,
        'douyin_recommended': ['flash_white', 'zoom', 'glitch']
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
        'active_tasks': len([t for t in task_manager.list_tasks() if t.status == TaskStatus.PROCESSING])
    })


# ============ 智能剪辑 API ============

@app.route('/api/smart-edit/styles', methods=['GET'])
def list_styles():
    """列出可用的剪辑风格"""
    from smart_editor import SmartEditor
    
    styles = SmartEditor.list_styles()
    return jsonify({
        'styles': [
            {'id': k, 'name': k, 'description': v}
            for k, v in styles.items()
        ],
        'default': 'auto'
    })


@app.route('/api/smart-edit/effects', methods=['GET'])
def list_effects():
    """列出可用的剪辑效果"""
    from smart_editor import SmartEditor
    
    effects = SmartEditor.list_effects()
    return jsonify(effects)


@app.route('/api/smart-edit', methods=['POST'])
def create_smart_edit_task():
    """
    创建智能剪辑任务
    
    请求体:
    {
        "session_id": "xxx",           // 上传会话ID
        "videos": [{"path": "..."}],   // 视频路径
        "style": "douyin",             // 风格: auto/douyin/cinematic/vlog/professional/vintage/energetic
        "user_preference": "要有节奏感",  // 用户偏好描述（可选）
        "target_duration": 30          // 目标时长（可选）
    }
    """
    try:
        data = request.get_json()
        session_id = data.get('session_id') or uuid.uuid4().hex
        video_paths = [v['path'] for v in data.get('videos', [])]
        style = data.get('style', 'auto')
        user_preference = data.get('user_preference')
        target_duration = data.get('target_duration')
        
        if not video_paths:
            return jsonify({'error': '缺少视频文件'}), 400
        
        # 验证风格
        from smart_editor import SmartEditor
        valid_styles = SmartEditor.list_styles().keys()
        if style not in valid_styles:
            return jsonify({'error': f'无效的风格，可选: {list(valid_styles)}'}), 400
        
        # 创建任务
        task_id = data.get('task_id') or uuid.uuid4().hex
        task = task_manager.create_task(
            task_id=task_id,
            metadata={
                'session_id': session_id,
                'video_count': len(video_paths),
                'style': style,
                'user_preference': user_preference,
                'target_duration': target_duration,
                'video_paths': video_paths,
                'type': 'smart_edit'
            }
        )
        
        # 注册进度回调
        task_manager.register_progress_callback(task_id, lambda t: emit_task_progress(task_id, t))
        
        # 后台执行
        def run_smart_edit():
            try:
                import os
                # 禁用代理
                for key in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'all_proxy']:
                    os.environ.pop(key, None)
                
                from smart_editor import SmartEditor
                
                task_manager.set_status(task_id, TaskStatus.PROCESSING, '正在初始化智能剪辑...')
                
                editor = SmartEditor(output_dir=str(Config.OUTPUT_DIR))
                
                # 进度回调
                def progress_callback(progress, message):
                    task_manager.update_progress(task_id, int(progress), message)
                
                # 执行智能剪辑
                result = editor.auto_edit(
                    video_paths=video_paths,
                    style=style,
                    target_duration=target_duration,
                    user_preference=user_preference,
                    progress_callback=progress_callback
                )
                
                # 完成
                output_path = Path(result['output_path'])
                output_filename = output_path.name
                
                # 验证文件是否存在
                if not output_path.exists():
                    raise Exception(f"输出文件不存在: {output_path}")
                
                task_manager.set_result(task_id, {
                    'output_file': output_filename,
                    'output_path': str(output_path),
                    'download_url': f'/api/download/{output_filename}',
                    'plan': result['plan'],
                    'analyses': result['analyses'],
                    'stats': result['stats']
                })
                
                print(f"✅ 智能剪辑完成，文件: {output_filename}")
                task_manager.update_progress(task_id, 100, '智能剪辑完成！')
                
            except Exception as e:
                import traceback
                error_msg = f'{str(e)}\n{traceback.format_exc()}'
                task_manager.set_error(task_id, error_msg)
                task_manager.update_progress(task_id, 0, f'失败: {str(e)}')
        
        # 启动后台任务
        thread = threading.Thread(target=run_smart_edit)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'task_id': task_id,
            'status': TaskStatus.PENDING.value,
            'message': '智能剪辑任务已创建',
            'style': style
        })
        
    except Exception as e:
        import traceback
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500


@app.route('/api/smart-edit/preview', methods=['POST'])
def preview_effect():
    """
    预览单个效果
    
    请求体:
    {
        "video_path": "...",
        "effect_type": "color_styles",  // color_styles/visual_effects/speed_effects
        "effect_name": "cinematic",
        "duration": 3
    }
    """
    try:
        from ffmpeg_editor import FFmpegEditor
        
        data = request.get_json()
        video_path = data.get('video_path')
        effect_type = data.get('effect_type')
        effect_name = data.get('effect_name')
        duration = data.get('duration', 3)
        
        if not all([video_path, effect_type, effect_name]):
            return jsonify({'error': '缺少必要参数'}), 400
        
        editor = FFmpegEditor(output_dir=str(Config.OUTPUT_DIR))
        output_path = editor.preview_effect(video_path, effect_type, effect_name, duration)
        
        return jsonify({
            'success': True,
            'preview_path': output_path,
            'download_url': f'/api/download/{Path(output_path).name}'
        })
        
    except Exception as e:
        import traceback
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500


@app.route('/api/smart-edit/plan', methods=['POST'])
def generate_plan_only():
    """
    只生成剪辑方案，不执行（用于预览/调整）
    
    请求体:
    {
        "videos": [{"path": "..."}],
        "style": "douyin",
        "user_preference": "..."
    }
    """
    try:
        import os
        for key in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'all_proxy']:
            os.environ.pop(key, None)
        
        from smart_editor import SmartEditor
        
        data = request.get_json()
        video_paths = [v['path'] for v in data.get('videos', [])]
        style = data.get('style', 'auto')
        user_preference = data.get('user_preference')
        
        if not video_paths:
            return jsonify({'error': '缺少视频文件'}), 400
        
        editor = SmartEditor(output_dir=str(Config.OUTPUT_DIR))
        result = editor.interactive_edit(video_paths, style)
        
        return jsonify({
            'success': True,
            'plan': result['plan'],
            'analyses': result['analyses']
        })
        
    except Exception as e:
        import traceback
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500


@app.route('/api/smart-edit/execute', methods=['POST'])
def execute_plan():
    """
    执行已有的剪辑方案
    
    请求体:
    {
        "videos": [{"path": "..."}],
        "plan": {...}  // 从 /api/smart-edit/plan 获取的方案
    }
    """
    try:
        from smart_editor import SmartEditor
        
        data = request.get_json()
        video_paths = [v['path'] for v in data.get('videos', [])]
        plan = data.get('plan')
        
        if not video_paths or not plan:
            return jsonify({'error': '缺少视频文件或剪辑方案'}), 400
        
        # 创建任务
        task_id = data.get('task_id') or uuid.uuid4().hex
        task = task_manager.create_task(
            task_id=task_id,
            metadata={
                'video_count': len(video_paths),
                'video_paths': video_paths,
                'type': 'execute_plan'
            }
        )
        
        task_manager.register_progress_callback(task_id, lambda t: emit_task_progress(task_id, t))
        
        def run_execute():
            try:
                from smart_editor import SmartEditor
                
                task_manager.set_status(task_id, TaskStatus.PROCESSING, '正在执行剪辑方案...')
                
                editor = SmartEditor(output_dir=str(Config.OUTPUT_DIR))
                output_path = editor.execute_plan(video_paths, plan)
                
                task_manager.set_result(task_id, {
                    'output_file': Path(output_path).name,
                    'output_path': output_path,
                    'download_url': f'/api/download/{Path(output_path).name}'
                })
                task_manager.update_progress(task_id, 100, '执行完成！')
                
            except Exception as e:
                import traceback
                task_manager.set_error(task_id, f'{str(e)}\n{traceback.format_exc()}')
        
        thread = threading.Thread(target=run_execute)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'task_id': task_id,
            'status': TaskStatus.PENDING.value,
            'message': '正在执行剪辑方案'
        })
        
    except Exception as e:
        import traceback
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500


def print_banner():
    """打印横幅"""
    banner = """
╔════════════════════════════════════════════════════╗
║      Vlog 智能混剪工具 API v2.0                    ║
║      Remote Video Editing Service                  ║
╚════════════════════════════════════════════════════╝
    """
    print(banner)


def get_local_ip():
    """获取本机 IP 地址"""
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except:
        return "127.0.0.1"


if __name__ == '__main__':
    print_banner()

    local_ip = get_local_ip()

    print(f"\n📂 输出目录: {Config.OUTPUT_DIR}")
    print(f"📂 输入目录: {Config.INPUT_DIR}")
    print(f"📂 音乐目录: {Config.MUSIC_DIR}")

    print(f"\n🌐 本地访问:")
    print(f"   http://127.0.0.1:5001")
    print(f"   http://localhost:5001")

    print(f"\n🌐 局域网访问:")
    print(f"   http://{local_ip}:5001")

    print(f"\n📖 API 文档: http://{local_ip}:5001/")

    print(f"\n" + "=" * 50)
    print("✅ 服务已启动，支持远程调用")
    print("💡 局域网设备可通过以下地址访问:")
    print(f"   http://{local_ip}:5001")
    print("=" * 50 + "\n")

    # 启动 SocketIO 服务器
    socketio.run(app, host='0.0.0.0', port=5001, debug=True, allow_unsafe_werkzeug=True)

"""
Web 应用 - Vlog 智能混剪工具
"""
from flask import Flask, render_template, request, jsonify, send_from_directory
import os
from pathlib import Path
import uuid
from datetime import datetime

from config import Config
from video_analyzer import VideoAnalyzer
from video_editor import VideoEditor
from music_library import MusicLibrary

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB 最大上传

# 创建必要的目录
Config.ensure_dirs()

# 创建临时上传目录
UPLOAD_FOLDER = Config.PROJECT_ROOT / 'uploads'
UPLOAD_FOLDER.mkdir(exist_ok=True)
DOWNLOAD_FOLDER = Config.OUTPUT_DIR

# 允许的视频格式
ALLOWED_VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.m4v'}
ALLOWED_AUDIO_EXTENSIONS = {'.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac'}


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


@app.route('/api/analyze', methods=['POST'])
def analyze_videos():
    """分析视频"""
    data = request.get_json()
    session_id = data.get('session_id')
    video_paths = [Path(v['path']) for v in data.get('videos', [])]

    if not session_id or not video_paths:
        return jsonify({'error': '缺少必要参数'}), 400

    try:
        analyzer = VideoAnalyzer()
        analyses = analyzer.analyze_batch(video_paths)

        # 转换为 JSON 友好格式
        results = []
        for analysis in analyses:
            results.append({
                'name': analysis['name'],
                'duration': analysis['duration'],
                'mood': analysis['mood'],
                'score': analysis['score'],
                'description': analysis['description'],
                'highlights': analysis['highlights']
            })

        return jsonify({
            'success': True,
            'analyses': results
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/edit', methods=['POST'])
def edit_video():
    """剪辑视频"""
    data = request.get_json()
    session_id = data.get('session_id')
    video_paths = [Path(v['path']) for v in data.get('videos', [])]
    music_path = Path(data.get('music')) if data.get('music') else None
    analyses = data.get('analyses', [])

    if not session_id or not video_paths:
        return jsonify({'error': '缺少必要参数'}), 400

    try:
        # 重建分析结果
        reconstructed_analyses = []
        for i, analysis in enumerate(analyses):
            reconstructed_analyses.append({
                'path': video_paths[i],
                'name': analysis['name'],
                'duration': analysis['duration'],
                'mood': analysis['mood'],
                'score': analysis['score'],
                'description': analysis['description'],
                'highlights': analysis['highlights'],
                'best_segment': None
            })

        editor = VideoEditor()

        # 调用剪辑
        output_path = editor.edit(reconstructed_analyses, music_path)

        # 返回输出视频信息
        return jsonify({
            'success': True,
            'output_file': output_path.name,
            'output_path': str(output_path),
            'download_url': f'/api/download/{output_path.name}'
        })

    except Exception as e:
        import traceback
        return jsonify({'error': f'{str(e)}\n{traceback.format_exc()}'}), 500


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
        'ffmpeg_available': os.system('which ffmpeg > /dev/null 2>&1') == 0,
        'output_dir': str(Config.OUTPUT_DIR),
        'inputs_dir': str(Config.INPUT_DIR),
        'music_dir': str(Config.MUSIC_DIR)
    })


if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("🚀 Vlog 智能混剪工具 - Web 版本")
    print("=" * 50)
    print(f"\n📂 输出目录: {Config.OUTPUT_DIR}")
    print(f"📂 输入目录: {Config.INPUT_DIR}")
    print(f"📂 音乐目录: {Config.MUSIC_DIR}")
    # 获取本机IP
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except:
        local_ip = "127.0.0.1"
    
    print(f"\n🌐 访问地址:")
    print(f"   本地: http://127.0.0.1:5002")
    print(f"   本地: http://localhost:5002")
    print(f"   局域网: http://{local_ip}:5002")
    print("=" * 50 + "\n")

    app.run(host='0.0.0.0', port=5002, debug=True)

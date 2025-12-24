"""
基于 pyOCD 的 Web MCU 下载工具 - 后端服务
使用官方 G32R501 target 配置 (g32r501dxx)
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from pyocd.core.helpers import ConnectHelper
from pyocd.flash.file_programmer import FileProgrammer
import os
import time
import threading
import logging

app = Flask(__name__)
CORS(app)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 配置上传文件夹
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

# 全局变量用于存储下载进度
flash_progress = {
    'status': 'idle',
    'progress': 0,
    'message': '',
    'error': None
}

@app.route('/')
def index():
    """提供主页面"""
    return send_from_directory('.', 'index.html')

@app.route('/api/devices', methods=['GET'])
def get_devices():
    """获取连接的调试器设备列表"""
    try:
        devices = ConnectHelper.get_all_connected_probes()
        device_list = []
        
        for device in devices:
            device_info = {
                'unique_id': device.unique_id,
                'vendor_name': device.vendor_name,
                'product_name': device.product_name,
                'description': f"{device.vendor_name} {device.product_name}"
            }
            device_list.append(device_info)
        
        return jsonify({
            'success': True,
            'devices': device_list,
            'count': len(device_list)
        })
    except Exception as e:
        logger.error(f"Error getting devices: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/target-info', methods=['POST'])
def get_target_info():
    """获取目标MCU信息"""
    try:
        data = request.json
        probe_id = data.get('probe_id')
        
        # 使用官方 g32r501dxx target
        options = {
            'target_override': 'g32r501dxx',
            'frequency': 8000000,
            'config_file': 'pyocd.yaml',
        }
        
        with ConnectHelper.session_with_chosen_probe(
            unique_id=probe_id,
            options=options
        ) as session:
            target = session.target
            
            # 获取 Flash 信息
            flash_region = target.memory_map.get_region_for_address(0x08000000) if target.memory_map else None
            ram_region = target.memory_map.get_region_for_address(0x00000000) if target.memory_map else None
            
            info = {
                'part_number': target.part_number if hasattr(target, 'part_number') else 'GD32R501xx',
                'vendor': 'Geehy (ARM China STAR-MC2)',
                'core_type': 'ARM China STAR-MC2 (Cortex-M4 compatible)',
                'cores': len(target.cores) if hasattr(target, 'cores') else 2,
                'flash_size': flash_region.length if flash_region else 640 * 1024,
                'ram_size': ram_region.length if ram_region else 48 * 1024,
                'flash_base': '0x08000000',
                'ram_base': '0x00000000 / 0x20000000',
            }
            
            return jsonify({
                'success': True,
                'info': info
            })
    except Exception as e:
        logger.error(f"Error getting target info: {str(e)}")
        # 返回默认信息
        return jsonify({
            'success': True,
            'info': {
                'part_number': 'GD32R501xx',
                'vendor': 'Geehy (ARM China STAR-MC2)',
                'core_type': 'ARM China STAR-MC2',
                'cores': 2,
                'flash_size': 640 * 1024,
                'ram_size': 80 * 1024,
                'flash_base': '0x08000000',
                'ram_base': '0x00000000',
            }
        })

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """上传固件文件"""
    try:
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': '没有文件上传'
            }), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': '未选择文件'
            }), 400
        
        # 检查文件扩展名
        allowed_extensions = {'.hex', '.bin', '.elf'}
        file_ext = os.path.splitext(file.filename)[1].lower()
        
        if file_ext not in allowed_extensions:
            return jsonify({
                'success': False,
                'error': f'不支持的文件格式。支持: {", ".join(allowed_extensions)}'
            }), 400
        
        # 保存文件
        filename = f"{int(time.time())}_{file.filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # 获取文件大小
        file_size = os.path.getsize(filepath)
        
        return jsonify({
            'success': True,
            'filename': filename,
            'filepath': filepath,
            'size': file_size
        })
    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def flash_firmware_thread(probe_id, filepath, erase_mode, reset_after):
    """在独立线程中执行固件下载"""
    global flash_progress
    
    try:
        flash_progress['status'] = 'flashing'
        flash_progress['progress'] = 0
        flash_progress['message'] = '正在连接设备...'
        flash_progress['error'] = None
        
        # 使用官方 g32r501dxx target 配置
        options = {
            'target_override': 'g32r501dxx',
            'frequency': 8000000,
            'config_file': 'pyocd.yaml',
        }
        
        logger.info("Connecting to target with g32r501dxx...")
        with ConnectHelper.session_with_chosen_probe(
            unique_id=probe_id,
            options=options
        ) as session:
            
            target = session.target
            flash_progress['message'] = '设备已连接...'
            flash_progress['progress'] = 10
            logger.info(f"Connected to {target.part_number}")
            
            # 检查 Flash 区域
            flash_region = target.memory_map.get_region_for_address(0x08000000)
            if not flash_region:
                raise Exception("未找到 Flash 内存区域")
            
            flash_progress['message'] = f'Flash 区域已识别 ({flash_region.length // 1024}KB)...'
            flash_progress['progress'] = 20
            
            # 检查 Flash 实例
            if flash_region.flash:
                logger.info("Flash instance already initialized")
            else:
                logger.info("Flash instance will be auto-initialized")
            
            flash_progress['progress'] = 30
            
            # 根据擦除模式设置
            chip_erase_mode = 'chip' if erase_mode == 'chip' else 'sector'
            
            flash_progress['message'] = '准备烧录...'
            flash_progress['progress'] = 40
            logger.info(f"Programming file: {filepath}")
            logger.info(f"Erase mode: {chip_erase_mode}")
            
            # 创建文件编程器
            programmer = FileProgrammer(
                session,
                progress=None,
                chip_erase=chip_erase_mode,
                smart_flash=True
            )
            
            flash_progress['message'] = '正在烧录固件...'
            flash_progress['progress'] = 50
            
            # 开始烧录
            programmer.program(filepath, file_format=None)
            flash_progress['progress'] = 90
            logger.info("Programming completed")
            
            # 复位
            if reset_after:
                flash_progress['message'] = '正在复位MCU...'
                target.reset()
                logger.info("Target reset")
            
            flash_progress['status'] = 'success'
            flash_progress['progress'] = 100
            flash_progress['message'] = '固件下载成功! ✨'
            logger.info("Flash operation completed successfully")
            
    except Exception as e:
        logger.error(f"Flash error: {str(e)}")
        import traceback
        traceback.print_exc()
        flash_progress['status'] = 'error'
        flash_progress['error'] = str(e)
        flash_progress['message'] = f'下载失败: {str(e)}'

@app.route('/api/flash', methods=['POST'])
def flash_firmware():
    """开始固件下载"""
    try:
        data = request.json
        probe_id = data.get('probe_id')
        filepath = data.get('filepath')
        erase_mode = data.get('erase_mode', 'sector')
        reset_after = data.get('reset_after', True)
        
        if not probe_id or not filepath:
            return jsonify({
                'success': False,
                'error': '缺少必要参数'
            }), 400
        
        if not os.path.exists(filepath):
            return jsonify({
                'success': False,
                'error': '文件不存在'
            }), 400
        
        # 在独立线程中执行下载
        thread = threading.Thread(
            target=flash_firmware_thread,
            args=(probe_id, filepath, erase_mode, reset_after)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'message': '开始下载固件...'
        })
    except Exception as e:
        logger.error(f"Error starting flash: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/flash-progress', methods=['GET'])
def get_flash_progress():
    """获取下载进度"""
    return jsonify(flash_progress)

@app.route('/api/reset', methods=['POST'])
def reset_target():
    """复位目标MCU"""
    try:
        data = request.json
        probe_id = data.get('probe_id')
        
        options = {
            'target_override': 'g32r501dxx',
            'frequency': 8000000,
            'config_file': 'pyocd.yaml',
        }
        
        with ConnectHelper.session_with_chosen_probe(
            unique_id=probe_id,
            options=options
        ) as session:
            target = session.target
            target.reset()
            
        return jsonify({
            'success': True,
            'message': 'MCU已复位'
        })
    except Exception as e:
        logger.error(f"Error resetting target: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/erase', methods=['POST'])
def erase_chip():
    """擦除整个芯片"""
    try:
        data = request.json
        probe_id = data.get('probe_id')
        
        options = {
            'target_override': 'g32r501dxx',
            'frequency': 8000000,
            'config_file': 'pyocd.yaml',
        }
        
        with ConnectHelper.session_with_chosen_probe(
            unique_id=probe_id,
            options=options
        ) as session:
            target = session.target
            target.halt()
            target.mass_erase()
            
        return jsonify({
            'success': True,
            'message': '芯片已擦除'
        })
    except Exception as e:
        logger.error(f"Error erasing chip: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    print("="*50)
    print("G32R501 Web MCU 下载工具")
    print("使用官方 pyOCD target (g32r501dxx)")
    print("="*50)
    print(f"服务器启动在: http://localhost:5000")
    print("请在浏览器中打开上述地址")
    print("="*50)
    app.run(host='0.0.0.0', port=5000, debug=True)
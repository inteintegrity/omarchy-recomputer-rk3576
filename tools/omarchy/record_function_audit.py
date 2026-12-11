"""Summarize the completed board audit before allowing an image rebuild."""
from pathlib import Path
import hashlib,json,re,shutil,time
base=Path('D:/rk3576/Omarchy');out=base/'artifacts/2026-12-10-gui-repair';live=base/'artifacts/2026-12-10-omarchy-live'
def text(name):return (out/name).read_text(encoding='utf-8')
def object_in(name):
 t=text(name);return json.JSONDecoder().raw_decode(t[t.index('{'):])[0]
gpu=object_in('runtime-retest-and-reboot-preflight.stdout.txt')
npu=object_in('npu-native-inference.stdout.txt')
camera=text('usb-camera-capture-tests.stdout.txt')
manual=text('camera-short-exposure-framerate-test.stdout.txt')
persist=text('camera-inventory-and-final-reboot.stdout.txt')
wireless=text('bluetooth-persistent-service.stdout.txt')
assert gpu['gpu_shader_render_readback']['passed'] and gpu['storage_8mib_write_fsync_read']['passed']
assert npu['passed'] and npu['iterations']==3
assert 'RAW_CAPTURE_EXIT=0' in camera and 'MJPEG_CAPTURE_EXIT=0' in camera and 'frame=90' in camera
assert 'MANUAL_EXPOSURE_CAPTURE_EXIT=0' in manual and 'frame=60' in manual and 'out_time_us=2000000' in manual
assert 'auto_exposure: 3' in manual
assert 'wifi      connected' in wireless and 'HTTP/2 200' in wireless
assert 'No errors detected.' in persist and 'Powered: yes' in persist
assert text('usb-input-and-bluetooth-scan.stdout.txt').find('device events=3')>=0
report={
 'audit_completed_before_image_rebuild':True,'ready_for_core_desktop_image':True,
 'checked_unix':time.time(),'board':'Seeed reComputer RK3576 Dev Kit','kernel':'6.1.172-vendor-rk35xx',
 'passed':{
  'user_confirmed_desktop_login':True,'direct_hdmi_hyprland_quickshell':True,
  'gpu_shader_render_and_readback':gpu['gpu_shader_render_readback'],
  'storage_short_write_fsync_read_hash':gpu['storage_8mib_write_fsync_read'],
  'ethernet_1g_full_duplex_gateway_dns_https':True,'wifi_association_dhcp_gateway_https':True,
  'wifi_auto_reconnect_after_reboot':True,'sshd_and_graphical_login_auto_start_after_reboot':True,
  'bluetooth_uart_controller_and_scan':True,'bluetooth_auto_start_after_reboot':True,
  'usb_keyboard_mouse':True,
  'usb_camera':{'device':'Wed Camera (32e6:9221)','capture_node':'/dev/video0','metadata_node':'/dev/video1',
    'ordinary_user_capture':True,'raw_640x480_frames':10,'mjpeg_1920x1080_auto_frames':90,
    'automatic_exposure_observed_fps':20,'manual_10ms_exposure_frames':60,'manual_exposure_observed_fps':30,
    'original_auto_exposure_restored':True,'media_files_saved':False},
  'npu_synthetic_model_inference':npu,
  'video_dma_device_permissions_for_video_group':True,
  'audio_analog_and_hdmi_silent_playback':True,'rtc_read_write_with_synchronized_time':True,
  'gpt_metadata_repaired_without_partition_or_loader_changes':True,'current_failed_system_services':0,
  'fcitx5_running':True,'kvm_api_version':12,
 },
 'thermal_celsius_range':[36,39],
 'fixed':['Initial clock/keyring failure and dependent-service retry','AIC firmware compatibility paths',
  'Bluetooth UART4/H4 initialization','MPP/RGA/DMA video-group permissions','GPT backup placement'],
 'not_fully_verified_or_not_integrated':[
  'Audible audio, microphone recording and USB microphone audio',
  'Bluetooth pairing and audio/data transfer with another device',
  'Hardware video decode: current FFmpeg has no RKMPP decoder; only device permissions fixed',
  'NPU test used explicitly authorized temporary runtime/model; full RKNN development environment is not preinstalled',
  'Second Ethernet port, NVMe/PCIe expansion, USB3 throughput, USB-C/DP, MIPI, GPIO/I2C/SPI/CAN physical I/O',
  'Cold power-off RTC retention, suspend/resume and long-duration stress',
  'Fresh-card boot of the forthcoming r2 compressed image'],
 'temporary_npu_test_files_removed':True,'live_password_or_wifi_credentials_copied_into_build':False,
}
logs=['runtime-retest-and-reboot-preflight.stdout.txt','npu-native-inference.stdout.txt','camera-inventory-and-final-reboot.stdout.txt',
 'usb-camera-capture-tests.stdout.txt','camera-short-exposure-framerate-test.stdout.txt','bluetooth-persistent-service.stdout.txt',
 'usb-input-and-bluetooth-scan.stdout.txt','authorized-gpt-metadata-repair.stdout.txt']
report['evidence_sha256']={name:hashlib.file_digest((out/name).open('rb'),'sha256').hexdigest() for name in logs}
(out/'function-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
recovery={'revision':'r2-clock-keyring-service-retry','base_image_booted_on_board':True,'base_direct_desktop_confirmed':True,
 'firstboot_clock_problem_observed':True,'recovery_dependency_test':json.loads(text('systemd-recovery-test.json')),
 'function_audit_completed_before_image_rebuild':True,'fresh_card_test_for_rebuilt_revision':False}
(live/'firstboot-recovery.json').write_text(json.dumps(recovery,indent=2),encoding='utf-8')
if not (out/'base-r1-image-verification.json').exists():shutil.copyfile(live/'image-verification.json',out/'base-r1-image-verification.json')
(out/'检查结论.txt').write_text('''RK3576 Omarchy 整机检查（2026-12-10）
已先完成真机检查，再允许重建 r2 镜像。
通过：桌面/HDMI、GPU 着色器绘制与回读、USB 键鼠、SD 短时读写、
有线网络、Wi-Fi 连接/网关/HTTPS、蓝牙控制器与扫描、RTC 读写、KVM API。
摄像头：普通用户 640x480 原始采集 10 帧、1080p MJPEG 采集解码 90 帧通过；
默认自动曝光时约 20fps，手动 10ms 曝光测试达到约 30fps/60 帧，之后恢复原设置。
NPU：经用户明确授权，使用临时 RKNN 2.5.0 库与已知 RK3576 模型，三次合成输入推理通过。
临时 NPU 库和模型已删除，未将个人账号或 Wi-Fi 凭据复制到构建目录。
已修复：首次开机时间下限/密钥初始化/服务重试、AIC 固件路径、蓝牙 UART 初始化、
视频设备 video 组权限，以及大卡 GPT 备份头位置。GPT 修复未改分区大小或启动器。
重启复验：SSH、图形登录、已保存 Wi-Fi 和蓝牙均自动恢复，当前系统失败服务为 0。
音频只验证模拟/HDMI 静音链路；实际发声、录音、蓝牙配对传输和硬件视频解码仍未完成。
没有相应外设的端口、断电 RTC、休眠、长时压力测试仍需专项验收。
完整逐项结果及日志哈希见 function-audit.json。
''',encoding='utf-8')
print('BOARD_FUNCTION_AUDIT_COMPLETE_BEFORE_IMAGE_REBUILD')


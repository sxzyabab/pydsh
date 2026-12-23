'''终端。独占控制码、模式、读写、尺寸、剪贴板、响铃与标题'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import base64,codecs,ctypes,os,select,sys,time
from dataclasses import dataclass as 数据类
from ..异常 import 界面错误
from .按键 import 按键序列
if 仅类型检查:
    from .按键 import 按键

if sys.platform=='win32':
    import msvcrt
else:
    import termios,tty

__all__=['终端','终端尺寸','进入备用屏','退出备用屏','隐藏光标','显示光标','清屏',
    '开鼠标','关鼠标','开粘贴','关粘贴','同步开始','同步结束','轮询片','序列宽限']

进入备用屏='\x1b[?1049h'
退出备用屏='\x1b[?1049l'
隐藏光标='\x1b[?25l'
显示光标='\x1b[?25h'
清屏='\x1b[2J'
开鼠标='\x1b[?1002h\x1b[?1006h'
关鼠标='\x1b[?1002l\x1b[?1006l'
开粘贴='\x1b[?2004h'
关粘贴='\x1b[?2004l'
同步开始='\x1b[?2026h'
同步结束='\x1b[?2026l'

轮询片=0.005
序列宽限=0.05

扫描码表={
    'H':'\x1b[A','P':'\x1b[B','M':'\x1b[C','K':'\x1b[D',
    'G':'\x1b[H','O':'\x1b[F',
    'R':'\x1b[2~','S':'\x1b[3~',
    'I':'\x1b[5~','Q':'\x1b[6~',
}#Windows 控制台扫描码到 VT 序列

@数据类(frozen=True)
class 终端尺寸:
    '可见窗口的列数与行数'
    列数:int
    行数:int

class 终端:
    '一块接管屏幕的终端。所有控制码只在本模块发出'
    def __init__(自身):
        '尚未进入'
        自身.输出=sys.stdout
        自身.读法=None
        自身.上一帧=None
        自身.缓冲=''
        自身._解码器=codecs.getincrementaldecoder('utf-8')(errors='replace')
        自身._旧终端模式=None
        自身._win句柄=None
        自身._旧输入模式=None
        自身._旧输出模式=None
        自身.已进入=False
        自身._显光标=False

    def 探测(自身):
        '确认这是能接管的交互终端；不满足直接拒绝，不降级'
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise 界面错误('TUI 需要交互终端；管道与重定向不受支持')
        if sys.platform=='win32':
            自身._探测win32()
            return
        自身.读法='字节流'

    def _探测win32(自身):
        'Windows 上只有带 VT 能力的终端才放行；纯 conhost 直接拒绝'
        if not 终端.是控制台():
            raise 界面错误('Windows 上只支持控制台型终端；请使用 Windows Terminal')
        宿主=os.environ.get('WT_SESSION') is not None or os.environ.get('TERM_PROGRAM') is not None
        if not 宿主:
            raise 界面错误('Windows 控制台不支持鼠标上报与括号粘贴，请改用 Windows Terminal')
        自身.读法='控制台'

    def _开vt模式(自身):
        '打开输入与输出的 VT 模式，并关掉行编辑与信号处理'
        内核=ctypes.WinDLL('kernel32',use_last_error=True)
        内核.GetStdHandle.restype=ctypes.c_void_p
        内核.GetStdHandle.argtypes=[ctypes.c_uint32]
        内核.GetConsoleMode.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)]
        内核.SetConsoleMode.argtypes=[ctypes.c_void_p,ctypes.c_uint32]
        输入句柄=内核.GetStdHandle(-10)
        输出句柄=内核.GetStdHandle(-11)
        if not 输入句柄 or not 输出句柄:
            raise 界面错误('取控制台句柄失败')
        输入模式=ctypes.c_uint32()
        输出模式=ctypes.c_uint32()
        if 内核.GetConsoleMode(输入句柄,ctypes.byref(输入模式))==0:
            raise 界面错误('读取控制台输入模式失败')
        if 内核.GetConsoleMode(输出句柄,ctypes.byref(输出模式))==0:
            raise 界面错误('读取控制台输出模式失败')
        自身._win句柄=(内核,输入句柄,输出句柄)
        自身._旧输入模式=输入模式.value
        自身._旧输出模式=输出模式.value
        新输入=(输入模式.value&~0x0001&~0x0002&~0x0004&~0x0010)|0x0080|0x0200
        新输出=输出模式.value|0x0004|0x0001
        if 内核.SetConsoleMode(输入句柄,新输入)==0:
            raise 界面错误('设置控制台输入模式失败')
        if 内核.SetConsoleMode(输出句柄,新输出)==0:
            raise 界面错误('设置控制台输出模式失败')

    def 进入(自身):
        '进备用屏，藏光标，开鼠标与粘贴'
        if 自身.已进入:
            return
        if 自身.读法 is None:
            自身.探测()
        if 自身.读法=='控制台':
            自身._开vt模式()
        elif sys.platform!='win32':
            文件号=sys.stdin.fileno()
            自身._旧终端模式=终端.取终端模式(文件号)
            tty.setraw(文件号)
        自身._写(进入备用屏+清屏+隐藏光标+开鼠标+开粘贴)
        自身.已进入=True
        自身.上一帧=None
        自身._显光标=False

    def 退出(自身):
        '还终端：关鼠标、关粘贴、显光标、退备用屏、恢复模式。未进入时直接返回'
        if not 自身.已进入:
            return
        自身._写(关粘贴+关鼠标+显示光标+退出备用屏)
        if 自身._旧终端模式 is not None:
            终端.设终端模式(sys.stdin.fileno(),自身._旧终端模式)
            自身._旧终端模式=None
        if 自身._win句柄 is not None:
            内核,输入句柄,输出句柄=自身._win句柄
            内核.SetConsoleMode(输入句柄,自身._旧输入模式)
            内核.SetConsoleMode(输出句柄,自身._旧输出模式)
            自身._win句柄=None
        自身.已进入=False

    def 尺寸(自身)->终端尺寸:
        '当前可见窗口的列数与行数。Windows 上 get_terminal_size 报的是缓冲区，比窗口宽时右栏会画到外面。'
        if sys.platform=='win32':
            窗口=终端.读控制台窗口尺寸()
            if 窗口 is not None:
                return 窗口
        尺寸=os.get_terminal_size(sys.stdout.fileno())
        return 终端尺寸(max(1,尺寸.columns),max(1,尺寸.lines))

    def 画(自身,行列表:list,光标:tuple|None=None):
        '按行差分写。只改变化的行，一帧攒一次落地'
        帧=list(行列表)
        if 自身.上一帧 is None or len(自身.上一帧)!=len(帧):
            变化=list(range(len(帧)))
        else:
            变化=[序 for 序 in range(len(帧)) if 帧[序]!=自身.上一帧[序]]
        片段=[同步开始]
        for 序 in 变化:
            片段.append(f'\x1b[{序+1};1H')
            片段.append(帧[序])
            片段.append('\x1b[K')
        if 光标 is not None:
            if not 自身._显光标:
                片段.append(显示光标)
                自身._显光标=True
            片段.append(f'\x1b[{光标[0]+1};{光标[1]+1}H')
        elif 自身._显光标:
            片段.append(隐藏光标)
            自身._显光标=False
        片段.append(同步结束)
        自身._写(''.join(片段))
        自身.上一帧=帧

    def 读键(自身,超时秒:float)->按键|None:
        '超时内取一次按键，超时交回 None。半截转义会把截止往后推，宽限用完仍不完整就整段丢掉。'
        截止=time.monotonic()+max(0.0,超时秒)
        while True:
            if 自身.缓冲!='':
                键,剩=按键序列.取首键(自身.缓冲)
                if 键 is not None:
                    自身.缓冲=剩
                    return 键
            剩余=截止-time.monotonic()
            if 剩余<=0:
                if 自身.缓冲!='':
                    键,_=按键序列.取首键(自身.缓冲,收尾=True)
                    自身.缓冲=''
                    if 键 is not None and 键.种类!='未知':
                        return 键
                return None
            if 自身.读法=='控制台':
                块=自身._读控制台(min(剩余,轮询片))
            else:
                块=自身._读字节流(min(剩余,轮询片))
            if 块!='':
                自身.缓冲=自身.缓冲+块
                截止=max(截止,time.monotonic()+序列宽限)

    def _读控制台(自身,等待:float)->str:
        '等控制台字符并译成 VT。0x00 或 0xe0 后是扫描码；一次排干，免得鼠标上报被截断。'
        截止=time.monotonic()+等待
        while True:
            片段=[]
            while msvcrt.kbhit():
                字符=msvcrt.getwch()
                if 字符 in ('\x00','\xe0'):
                    片段.append(扫描码表.get(msvcrt.getwch(),''))
                else:
                    片段.append(字符)
            if len(片段)>0:
                return ''.join(片段)
            if time.monotonic()>=截止:
                return ''
            time.sleep(轮询片)

    def _读字节流(自身,等待:float)->str:
        '在文件描述符上等一批字节'
        文件号=sys.stdin.fileno()
        就绪,_,_=select.select([文件号],[],[],等待)
        if len(就绪)==0:
            return ''
        数据=os.read(文件号,4096)
        if 数据==b'':
            raise 界面错误('标准输入已关闭')
        return 自身._解码器.decode(数据)

    def 写剪贴板(自身,文本:object):
        '用 OSC 52 把文本交给终端剪贴板'
        载荷=base64.b64encode(str(文本).encode('utf-8')).decode('ascii')
        自身._写('\x1b]52;c;'+载荷+'\x07')

    def 响铃(自身):
        '发一次终端响铃'
        自身._写('\x07')

    def 设标题(自身,文本:str):
        '把标题写到窗口'
        自身._写(f'\x1b]0;{文本}\x07')

    def _写(自身,文本:str):
        '写出去并立即冲刷'
        自身.输出.write(文本)
        自身.输出.flush()

    @staticmethod
    def 取终端模式(文件号:int)->object:
        '取终端的 termios 设置，Windows 上没有对应物'
        if sys.platform=='win32':
            return None
        return termios.tcgetattr(文件号)

    @staticmethod
    def 设终端模式(文件号:int,模式:object):
        '把 termios 设置写回终端；没有旧模式就不动'
        if sys.platform=='win32' or 模式 is None:
            return
        termios.tcsetattr(文件号,termios.TCSADRAIN,模式)

    @staticmethod
    def 读控制台窗口尺寸()->终端尺寸|None:
        '''读 Windows 控制台的可见窗口宽高；API 不可用时交回 None。
        结构按 CONSOLE_SCREEN_BUFFER_INFO，只用 srWindow 与 dwSize。'''
        内核=ctypes.WinDLL('kernel32',use_last_error=True)
        内核.GetStdHandle.restype=ctypes.c_void_p
        内核.GetStdHandle.argtypes=[ctypes.c_uint32]
        内核.GetConsoleScreenBufferInfo.argtypes=[
            ctypes.c_void_p,ctypes.POINTER(_控制台缓冲信息)]
        句柄=内核.GetStdHandle(-11)
        if not 句柄:
            return None
        信息=_控制台缓冲信息()
        if 内核.GetConsoleScreenBufferInfo(句柄,ctypes.byref(信息))==0:
            return None
        宽=信息.窗口.Right-信息.窗口.Left+1
        高=信息.窗口.Bottom-信息.窗口.Top+1
        if 宽<1 or 高<1:
            return None
        return 终端尺寸(宽,高)

    @staticmethod
    def 是控制台()->bool:
        '判断标准输入是不是 Windows 控制台'
        内核=ctypes.WinDLL('kernel32',use_last_error=True)
        内核.GetStdHandle.restype=ctypes.c_void_p
        内核.GetStdHandle.argtypes=[ctypes.c_uint32]
        内核.GetConsoleMode.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)]
        模式=ctypes.c_uint32()
        句柄=内核.GetStdHandle(-10)
        return bool(句柄) and 内核.GetConsoleMode(句柄,ctypes.byref(模式))!=0

class _坐标(ctypes.Structure):
    'CONSOLE COORD'
    _fields_=[('X',ctypes.c_short),('Y',ctypes.c_short)]

class _小矩形(ctypes.Structure):
    'CONSOLE SMALL_RECT'
    _fields_=[('Left',ctypes.c_short),('Top',ctypes.c_short),
        ('Right',ctypes.c_short),('Bottom',ctypes.c_short)]

class _控制台缓冲信息(ctypes.Structure):
    'CONSOLE_SCREEN_BUFFER_INFO'
    _fields_=[
        ('大小',_坐标),
        ('光标',_坐标),
        ('属性',ctypes.c_ushort),
        ('窗口',_小矩形),
        ('最大窗口',_坐标),
    ]

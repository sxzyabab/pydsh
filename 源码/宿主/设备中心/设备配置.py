'设备中心的配置校验、识别策略与取消信号'
import threading
from contextvars import ContextVar as 上下文变量
from .异常 import 设备身份非法错误

__all__=[
    '轮询毫秒下限','轮询毫秒上限','轮询毫秒缺省','设备行上限缺省','主机标识变量',
    '校验配置','配置','识别策略','取消信号','空动作',
]

轮询毫秒下限=100#轮询间隔的下限
轮询毫秒上限=2147483647#轮询间隔的上限，受 32 位毫秒计时器限制
轮询毫秒缺省=2000#默认轮询间隔
设备行上限缺省=256#不挂连接的行数上限

主机标识变量=上下文变量('设备中心主机标识',default=None)#同一进程里目录重载后仍沿用同一主机标识

def 校验配置(原始=None):
    '缺席的键用默认值。布尔写成别的、数字越界都在这里拒绝'
    if 原始 is None:
        数据={}
    elif isinstance(原始,dict):
        数据=原始
    else:
        raise 设备身份非法错误('设备中心配置必须是对象','DEVICE_HUB_INVALID_CONFIG')
    认浏览器配置=数据.get('browserProfileRecognition',True)
    if not isinstance(认浏览器配置,bool):
        raise 设备身份非法错误('browserProfileRecognition 必须是布尔','DEVICE_HUB_INVALID_CONFIG')
    行上限=数据.get('maxDevices',设备行上限缺省)
    if isinstance(行上限,bool) or not isinstance(行上限,int) or 行上限<1:
        raise 设备身份非法错误('maxDevices 必须是不小于 1 的整数','DEVICE_HUB_INVALID_CONFIG')
    轮询=数据.get('pollIntervalMs',轮询毫秒缺省)
    if (isinstance(轮询,bool) or not isinstance(轮询,int)
            or 轮询<轮询毫秒下限 or 轮询>轮询毫秒上限):
        raise 设备身份非法错误(
            'pollIntervalMs 必须是 '+str(轮询毫秒下限)+' 到 '+str(轮询毫秒上限)+' 的整数',
            'DEVICE_HUB_INVALID_CONFIG')
    return {
        'browserProfileRecognition':认浏览器配置,
        'maxDevices':行上限,
        'pollIntervalMs':轮询,
    }

配置=校验配置

class 识别策略:
    '当前生效的识别来源。同一时刻只允许一个'
    __slots__=('来源','核验')

    def __init__(自身,来源,核验):
        '核验是可选的可调用，交回来源内的稳定键或 None'
        自身.来源=来源
        自身.核验=核验

class 取消信号:
    '交给在线流与识别核验的取消标记。提供方读 aborted，也能挂 abort 监听'
    __slots__=('_事件','_监听器')

    def __init__(自身):
        '未取消'
        自身._事件=threading.Event()
        自身._监听器=[]

    @property
    def aborted(自身):
        '是否已经取消'
        return 自身._事件.is_set()

    def addEventListener(自身,事件名,回调,选项=None):
        '让等在这一信号上的一方在取消时被叫醒'
        if 事件名=='abort':
            自身._监听器.append(回调)

    def removeEventListener(自身,事件名,回调,选项=None):
        '摘掉一条监听'
        if 事件名=='abort' and 回调 in 自身._监听器:
            自身._监听器.remove(回调)

    def 取消(自身):
        '取消并叫醒等待方'
        自身._事件.set()
        for 回调 in list(自身._监听器):
            回调()

def 空动作():
    '什么也不做的拆除器'
    return None

'本文件对应上游 types.ts。缺省值与进程内结果形状放在这里，线路键只在转字典出现'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=[
    '默认配置档名','默认初始化超时毫秒','默认关闭超时毫秒','默认流结束宽限毫秒',
    '默认终止确认宽限毫秒','默认提供方','默认模型',
    '服务器身份','拆除宽限','提示回执','命令回执','装备通知','运行结果',
]

默认配置档名='sdk'#上游 HarnessClientOptions.profile 的缺省
默认初始化超时毫秒=10000#上游 launch.ts 的 DEFAULT_INITIALIZE_TIMEOUT_MS，握手必须有界
默认关闭超时毫秒=1000#close 里协议 shutdown 交换的上限
默认流结束宽限毫秒=6000#关标准输入后等运行时自己收尾的上限，上游同值
默认终止确认宽限毫秒=3000#温和与强制终止之后等退出边缘的上限，上游同值
默认提供方='deepseek-official'#上游 DeepSeekHarnessOptions.provider 的缺省
默认模型='deepseek-v4-flash'#上游 DeepSeekHarnessOptions.model 的缺省


@数据类(frozen=True)
class 服务器身份:
    '握手交回的线稳定身份'
    名称:str
    版本:str

    def 转字典(自身)->dict:
        '写成 initialize 结果'
        return {'serverInfo':{'name':自身.名称,'version':自身.版本}}


@数据类(frozen=True)
class 拆除宽限:
    '关标准输入与强制终止各自的等待上限'
    流结束宽限毫秒:int
    终止确认宽限毫秒:int


@数据类(frozen=True)
class 提示回执:
    '提示已准入，只证明入队'
    消息号:str


@数据类(frozen=True)
class 命令回执:
    '原生命令已结算。执行体是线路上的命令结果，原样保留'
    命令号:str
    执行:object


@数据类(frozen=True)
class 装备通知:
    '一条服务端通知。参数是线路对象'
    方法:str
    参数:object


@数据类(frozen=True)
class 运行结果:
    '一次输入跑完后交给调用方的区间结果。事件与通知是会话日志信封'
    会话号:str
    最终回复:str
    结局:str|None
    事件:tuple
    通知:tuple

    def 转字典(自身)->dict:
        '写成与上游 RunResult 同键的字典'
        return {
            'sessionId':自身.会话号,
            'finalResponse':自身.最终回复,
            'finishReason':自身.结局,
            'events':list(自身.事件),
            'notifications':list(自身.通知),
        }

'本包内嵌的 ACP 智能体侧 NDJSON JSON-RPC 最小线路'
from __future__ import annotations
lazy import json,threading
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from ...sdk.sdk协议 import 换行帧解码器,ndjson帧工具
lazy from ...sdk.sdk协议 import jsonrpc消息工具
lazy from .内容 import ACP内容工具
lazy from .更新 import ACP更新工具
lazy from .异常 import ACP线路错误,请求错误

__all__=[
    '协议版本','ACP线路错误','请求错误','NDJSON流','智能体侧连接','一次结果','初始化结果','许可结局',
]

协议版本=1

class 一次结果:
    '只落定一次。等待方阻塞到解决或拒绝'
    def __init__(自身):
        '尚未落定'
        自身._事件=threading.Event()
        自身._锁=threading.Lock()
        自身._成功值=None
        自身._错误=None
        自身._已落定=False

    def 解决(自身,成功值:object):
        '第一次写入成功值并唤醒等待方'
        with 自身._锁:
            if 自身._已落定:
                return
            自身._成功值=成功值
            自身._已落定=True
            自身._事件.set()

    def 拒绝(自身,错误:BaseException):
        '第一次写入失败并唤醒等待方'
        with 自身._锁:
            if 自身._已落定:
                return
            自身._错误=错误
            自身._已落定=True
            自身._事件.set()

    def 等待(自身)->object:
        '阻塞到落定。失败则抛出当时的错误'
        自身._事件.wait()
        if 自身._错误 is not None:
            raise 自身._错误
        return 自身._成功值

@数据类
class 初始化结果:
    'initialize 的响应字段。写出时才变成字典'
    协议版本:int
    名称:str
    版本:str
    图像:bool
    音频:bool
    嵌入上下文:bool

@数据类
class 许可结局:
    '对端许可响应里用到的字段'
    已取消:bool
    选项标识:object

class NDJSON流:
    '可读可写的字节或文本流对'
    def __init__(自身,写出流:object,读入流:object):
        '记下写出与读入'
        自身.写出=写出流
        自身.读入=读入流

class 智能体侧连接:
    '入站方法派发到智能体对象，出站写 session/update 与 session/request_permission'
    def __init__(自身,铸造智能体:可调用,流:NDJSON流):
        '铸造智能体并开始读帧'
        自身.流=流
        自身.写锁=threading.Lock()
        自身._标识锁=threading.Lock()
        自身._下一标识=1
        自身._待响应={}
        自身.已关闭=一次结果()
        自身._关闭锁=threading.Lock()
        自身._关闭落定=False
        自身.智能体=铸造智能体(自身)
        自身._读线程=threading.Thread(target=自身._读取循环,daemon=True)
        自身._读线程.start()

    def 发送会话更新(自身,会话标识:str,更新:object):
        '写出一条 session/update'
        自身._写出消息({'jsonrpc':'2.0','method':'session/update','params':{
            'sessionId':会话标识,
            'update':ACP更新工具.编码更新体(更新),
        }})

    def 请求许可(自身,会话标识:str,工具调用标识:object)->许可结局:
        '写出 session/request_permission 并等到对端响应'
        with 自身._标识锁:
            标识=自身._下一标识
            自身._下一标识+=1
            待定=一次结果()
            自身._待响应[标识]=待定
        try:
            自身._写出消息(jsonrpc消息工具.构造jsonrpc请求(标识,'session/request_permission',{
                'sessionId':会话标识,
                'toolCall':{'toolCallId':工具调用标识},
                'options':[
                    {'optionId':'allow-once','name':'允许一次','kind':'allow_once'},
                    {'optionId':'reject-once','name':'拒绝','kind':'reject_once'},
                ],
            }))
        except BaseException as 错误:
            自身._待响应.pop(标识,None)
            待定.拒绝(错误)
        载荷=待定.等待()
        结局=载荷['outcome'] if isinstance(载荷,dict) and 'outcome' in 载荷 else None
        结局种类=结局['outcome'] if isinstance(结局,dict) and 'outcome' in 结局 else None
        选项标识=结局['optionId'] if isinstance(结局,dict) and 'optionId' in 结局 else None
        return 许可结局(结局种类=='cancelled',选项标识)

    def _写出消息(自身,消息:dict):
        '序列化后加换行'
        行=ndjson帧工具.编码ndjson行(消息)
        with 自身.写锁:
            写出=自身.流.写出
            编码=getattr(写出,'encoding',None)
            if 编码 is not None:
                写出.write(行)
            else:
                写出.write(行.encode('utf-8'))
            if hasattr(写出,'flush'):
                写出.flush()

    def _读取循环(自身):
        '派发请求、响应和通知'
        解码器=换行帧解码器()
        读入=自身.流.读入
        按行=hasattr(读入,'readline')
        try:
            while True:
                if 按行:
                    行=读入.readline()
                    if 行=='' or 行 is None:
                        break
                    for 整行 in (解码器 << 行):
                        自身._处理行(整行)
                    continue
                块=读入.read(65536)
                if not 块:
                    break
                for 整行 in (解码器 << 块):
                    自身._处理行(整行)
            if 按行:
                for 整行 in 解码器.结束():
                    自身._处理行(整行)
        except BaseException as 错误:
            自身._关闭(错误)
            return
        自身._关闭(None)

    def _处理行(自身,行:str):
        '畸形 JSON 忽略'
        try:
            消息=json.loads(行)
        except json.JSONDecodeError:
            return
        if not isinstance(消息,dict):
            return
        种类=jsonrpc消息工具.分类jsonrpc消息(消息)
        if 种类=='响应':
            标识=消息['id']
            待定=自身._待响应.pop(标识,None)
            if 待定 is None:
                return
            if 'error' in 消息 and isinstance(消息['error'],dict):
                错=消息['error']
                错误码=错['code'] if 'code' in 错 else None
                原始消息=错['message'] if 'message' in 错 else None
                文案=原始消息 if isinstance(原始消息,str) and 原始消息!='' else 'ACP error'
                数据=错['data'] if 'data' in 错 else None
                待定.拒绝(请求错误(错误码,文案,数据))
            else:
                待定.解决(消息['result'] if 'result' in 消息 else None)
            return
        if 种类=='请求' or 种类=='通知':
            标识=消息['id'] if 种类=='请求' else None
            方法=消息['method']
            原始参数=消息['params'] if 'params' in 消息 else None
            参数=原始参数 if isinstance(原始参数,dict) else {}
            threading.Thread(target=自身._派发入站, args=(标识,方法,参数), daemon=True).start()

    def _派发入站(自身,标识:object,方法:str,参数:dict):
        '有 id 则回写响应。线路错误按 name 识别'
        #入站方法名映射到智能体上的处理
        处理映射={
            'initialize':'initialize',
            'authenticate':'authenticate',
            'session/new':'newSession',
            'session/prompt':'prompt',
        }
        名=处理映射[方法] if 方法 in 处理映射 else None
        def 回写成功(结果:object):
            '有 id 则回写成功响应'
            if 标识 is not None:
                自身._写出消息({'jsonrpc':'2.0','id':标识,'result':结果 if 结果 is not None else {}})

        #initialize、新建会话和 prompt 各写一种成功体
        try:
            if 名 is None:
                raise 请求错误(-32601,'method not found: '+方法)
            处理=getattr(自身.智能体,名,None)
            if 处理 is None:
                raise 请求错误(-32601,'method not found: '+方法)
            if 方法=='initialize':
                结果=处理()
                回写成功({
                    'protocolVersion':结果.协议版本,
                    'agentInfo':{'name':结果.名称,'version':结果.版本},
                    'agentCapabilities':{
                        'promptCapabilities':{
                            'image':结果.图像,
                            'audio':结果.音频,
                            'embeddedContext':结果.嵌入上下文,
                        },
                    },
                    'authMethods':[],
                })
            elif 方法=='session/new':
                回写成功({'sessionId':处理(参数)})
            elif 方法=='session/prompt':
                会话号=参数['sessionId'] if 'sessionId' in 参数 else None
                原始提示=参数['prompt'] if 'prompt' in 参数 else None
                if not isinstance(原始提示,list):
                    原始提示=[]
                回写成功({'stopReason':处理(会话号,[ACP内容工具.读取提示块(块) for 块 in 原始提示])})
            else:
                回写成功(处理())
        except BaseException as 错误:
            #有 id 的失败按 RequestError 回写，其余用 -32603
            if 标识 is None:
                return
            if getattr(错误,'name',None)=='RequestError':
                自身._写出消息(jsonrpc消息工具.构造jsonrpc错误响应(标识,getattr(错误,'code',None),getattr(错误,'message',str(错误))))
                return
            自身._写出消息(jsonrpc消息工具.构造jsonrpc错误响应(标识,-32603,str(错误)))

    def _关闭(自身,错误:BaseException|None):
        '只落定一次'
        with 自身._关闭锁:
            if 自身._关闭落定:
                return
            自身._关闭落定=True
            待响应列表=list(自身._待响应.values())
            自身._待响应.clear()
        关闭错=错误 if 错误 is not None else ACP线路错误('ACP connection closed')
        for 待定 in 待响应列表:
            待定.拒绝(关闭错)
        if 错误 is not None:
            自身.已关闭.拒绝(错误)
        else:
            自身.已关闭.解决(None)

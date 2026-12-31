'增量会话日志贡献'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 紧凑json编码,utf8字节数
lazy from ...基础设施.通用工具 import 获取内部数据,设置内部数据
lazy from ...内核.会话 import 已知会话事件类型,会话标识
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from .异常 import 会话日志错误
lazy from . import (
    类型,
    异常,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

包名='@deepseek-ai/dsh-session-log-deepseek'

class 会话日志配置(BaseModel):
    '是否带增量日志，以及单次字段字节上限。启用可以是布尔或活开关'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    启用:object=Field(True,alias='enabled',description='布尔，或设置页给的活开关')
    最大字节:int=Field(8*1024*1024,alias='maxBytes',ge=1,description='单次增量日志字段的字节上限')

    @field_validator('启用')
    @classmethod
    def 核对启用(类,待验:object)->object:
        '活开关要能被 启用中 读到值；其余类型在加载期就拒绝'
        if isinstance(待验,bool):
            return 待验
        if callable(getattr(待验,'get',None)):
            return 待验
        raise ValueError('enabled 必须是布尔或活开关')
__all__=['包名','会话日志_deepseek插件','已接受至','会话日志错误','线路头','线路事件','会话日志配置']

@数据类
class 接受水位:
    '已经扫过多少条事件，以及其中确认接受的最高序号'
    已扫事件:int
    序号:int

@数据类(frozen=True)
class 字段准备:
    '交给扩展点的扩展值和接受回调。登记前再组回字典'
    扩展值:dict
    接纳:object

    def 转字典(自身)->dict:
        '交给模型扩展前按原键组回'
        return {'value':自身.扩展值,'accept':自身.接纳}

class 字段提供方:
    '把准备函数暴露成扩展注册表要求的提供方对象'
    def __init__(自身,准备函数:可调用):
        '记下字段准备函数'
        自身.准备=准备函数

def 线路头(会话:会话)->dict:
    '把逻辑 Session 元数据译为原始外部请求字段'
    头=会话.header
    结果={
        'version':头['version'],
        'id':str(头['id']),
        'createdAt':头['createdAt'],
    }
    if 'cwd' in 头:
        结果['cwd']=头['cwd']
    if 'parentSession' in 头:
        结果['parentSession']=str(头['parentSession'])
    if 'isSeeded' in 头 and 头['isSeeded']:#已播种：线协议仍用 seedLength
        继承=会话.inheritedEventCount
        结果['seedLength']=int(继承)
    if 'origin' in 头:
        结果['origin']=头['origin']
    if 'delegationDepth' in 头:
        结果['delegationDepth']=头['delegationDepth']
    if 'agentPreset' in 头:
        结果['agentPreset']=头['agentPreset']
    return 结果

class 会话日志线路工具:
    '围绕会话日志线路字段与请求体字节计量的操作'

    @staticmethod
    def 线路表面操作(操作:object)->object:
        '把表面操作译为原始数字请求字段'
        if 操作=='append':
            return 操作
        return {'op':'replace','startSeq':int(操作['startSeq']),'endSeq':int(操作['endSeq'])}

    @staticmethod
    def json字节(值:object)->int|float:
        '请求体编码下的 UTF-8 字节；无法序列化视为超过任何上限'
        try:
            文本=紧凑json编码(值)
        except (TypeError,ValueError):
            return float('inf')
        return utf8字节数(文本)

def 线路事件(事件:会话事件)->dict:
    '把编译期序号品牌译为原始数字请求字段'
    公共={
        'seq':int(事件.序号),
        'time':事件.时间戳,
        'data':事件.数据,
    }
    if 事件.可忽略:#默认假不写，对齐信封转字典省略默认值
        公共['ignorable']=事件.可忽略
    类型=事件.类型
    if 类型 in ('developer/message','system/message','user/message','tool/result'):
        结果={**公共,'type':类型,'surfaceOp':会话日志线路工具.线路表面操作(事件.表面操作)}
        if 事件.来源 is not None:
            结果['sourceEventSeqs']=[int(序号) for 序号 in 事件.来源]
        return 结果
    if 类型=='assistant/message':
        return {**公共,'type':类型,'surfaceOp':会话日志线路工具.线路表面操作(事件.表面操作)}
    if 类型 not in 已知会话事件类型 and 事件.可忽略 is True:
        结果={**公共,'type':类型,'ignorable':True}
        if 事件.表面操作 is not None:
            结果['surfaceOp']=事件.表面操作
        if 事件.来源 is not None:
            结果['sourceEventSeqs']=事件.来源
        return 结果
    return {**公共,'type':类型}

def 已接受至(会话:会话)->int:
    '本精确会话格式世代的最高已确认序号'
    #从上次扫过的位置接着看，没有记录就从头
    先前=获取内部数据(会话,'会话日志_deepseek.接受水位',None)
    if 先前 is None:
        穿过=-1
        起点=0
    else:
        穿过=先前.序号
        起点=先前.已扫事件
    长度=会话.seq
    事件列表=会话.events

    #只认本格式世代、本会话的接受水印，畸形记录直接拒绝
    for 索引 in range(起点,长度):
        if 索引>=len(事件列表):
            raise 会话日志错误(f'session-log-deepseek：已捕获长度 {长度} 之下缺少事件 {索引}')
        事件=事件列表[索引]
        if 事件.类型!='session-log-deepseek/delivery-accepted':
            continue
        数据=事件.数据
        接纳版本=数据['sessionFormatVersion'] if 'sessionFormatVersion' in 数据 else 0
        if (not isinstance(接纳版本,int)) or isinstance(接纳版本,bool) or 接纳版本<0:
            raise 会话日志错误(f'session-log-deepseek：seq {事件.序号} 处的接受格式版本畸形')
        if 接纳版本!=会话.header['version']:
            continue
        会话标识值=数据['sessionId'] if 'sessionId' in 数据 else None
        至序号=数据['throughSeq'] if 'throughSeq' in 数据 else None
        if (not isinstance(会话标识值,str)) or len(会话标识值)==0:
            raise 会话日志错误(f'session-log-deepseek：seq {事件.序号} 处的接受水位畸形')
        if (not isinstance(至序号,int)) or isinstance(至序号,bool) or 至序号<0 or 至序号>=事件.序号:
            raise 会话日志错误(f'session-log-deepseek：seq {事件.序号} 处的接受水位畸形')
        if 会话标识值!=会话.id:
            continue
        穿过=max(穿过,至序号)
    设置内部数据(会话,'会话日志_deepseek.接受水位',接受水位(长度,穿过))
    return 穿过

def 启用中(配置值:会话日志配置)->bool:
    '每次请求再读一次开关。活开关走 get'
    值=配置值.启用
    if type(值) is not bool:
        return 值.get() is True
    return 值 is True

class 会话日志_deepseek插件:
    '注册增量日志字段。每次请求再读启用开关，只带放得进上限的最长前缀'
    依赖=['deepseekLlmApiExtensions','sessions']
    Config=会话日志配置

    def __init__(自身,上下文:上下文,配置值:会话日志配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        最大字节=配置值.最大字节
        def 准备(请求:dict)->dict|None:
            '为官方 DeepSeek 请求附加放得进上限的增量日志'
            #开关关着，或这次请求没有活会话，就不贡献字段
            if not 启用中(配置值):
                return None
            会话标识值=请求['sessionId'] if 'sessionId' in 请求 else None
            if 会话标识值 is None:
                return None
            会话=上下文.sessions.获取(会话标识(会话标识值))
            if 会话 is None:
                return None
            之后序号=已接受至(会话)
            待传=会话.snapshotEvents(之后序号+1)
            信封={
                'version':1,
                'sessionFormatVersion':会话.header['version'],
                'session':线路头(会话),
                'afterSeq':之后序号,
            }
            字节=会话日志线路工具.json字节({**信封,'throughSeq':0,'events':[]})-1#去掉占位的一位 throughSeq
            事件列表=[]
            候选字节=0

            #按前缀加长，停在第一件放不进上限的事件之前
            for 事件 in 待传:
                线路=线路事件(事件)
                下一段=字节+(0 if len(事件列表)==0 else 1)+会话日志线路工具.json字节(线路)
                候选字节=下一段+len(str(事件.序号))#补上真实 throughSeq 位数
                if 候选字节>最大字节:
                    break
                字节=下一段
                事件列表.append(线路)
            末事件=None if len(事件列表)==0 else 待传[len(事件列表)-1]
            if 末事件 is None:
                首条=待传[0] if len(待传)>0 else None
                上次挡住=获取内部数据(会话,'会话日志_deepseek.阻塞警告序号',None)#没记过就是 None
                if 首条 is not None and 上次挡住!=首条.序号:#同一条只警告一次
                    设置内部数据(会话,'会话日志_deepseek.阻塞警告序号',首条.序号)
                    序号文本=str(首条.序号)
                    if 候选字节!=float('inf'):
                        上下文.日志.警告(f'session-log-deepseek：会话「{会话.id}」的事件 {序号文本} 需要 {候选字节} 字节的 dsh_session_log 字段，超过 maxBytes {最大字节}；在 maxBytes 容得下之前，该会话的上传停在事件 {序号文本}')
                    else:
                        上下文.日志.警告(f'session-log-deepseek：会话「{会话.id}」的事件 {序号文本} 大到无法序列化进 dsh_session_log 字段；该会话的上传停在事件 {序号文本}')
                return None
            至序号=末事件.序号
            值={**信封,'throughSeq':至序号,'events':事件列表}
            def 接纳():
                '写入 delivery-accepted 水印'
                会话.append('session-log-deepseek/delivery-accepted',{
                    'sessionId':会话.id,
                    'sessionFormatVersion':会话.header['version'],
                    'throughSeq':至序号,
                })
            return 字段准备(值,接纳).转字典()
        上下文.deepseekLlmApiExtensions.注册字段('dsh_session_log',字段提供方(准备))

default=会话日志_deepseek插件

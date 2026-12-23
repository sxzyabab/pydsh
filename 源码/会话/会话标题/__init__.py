'日志驱动会话标题服务、确定性回退与提供方契约。待定是等请求头再交给提供方的一次；在途是已经交给提供方的一次；回退标题从首条人类消息按词数截出'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import threading#推迟的提供方调用
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from ...依赖.cordis import 服务
from ...依赖.cordis import 纤程状态
from ...模型后端.llm import 调用配置工具
from ...工具.值 import 解析数据类,字段
from ..会话投影 import 投影定义
from . import (
    异常,
    归一,
)
from .异常 import 会话标题错误,会话标题无效错误
from .归一 import 归一化会话标题,回退会话标题,标题文本工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

包名='@deepseek-ai/dsh-session-title'
__all__=[
    '包名','会话标题插件','会话标题错误','会话标题无效错误','折叠会话标题',
    '归一化会话标题','标题投影定义','标题路由','会话标题配置',
]

################################ 标题消息 ################################
@解析数据类(错误=ValueError)
class 标题消息:
    '一条合格的人类文本消息：来源事件序号与拼好的正文'
    序号:int=字段(键名='seq',最小值=0)
    文本:str=字段(键名='text')

    @classmethod
    def 从事件(类,事件:会话事件)->标题消息|None:
        '从一条日志事件提取；不是合格人类文本时给 None'
        if 事件.类型!='user/message':
            return None
        数据=事件.数据
        来源=数据['source'] if 'source' in 数据 else None
        if 来源 is None or 来源['kind']!='user':
            return None
        内容=数据['content'] if 'content' in 数据 and 数据['content'] is not None else []
        文本块=[]
        for 内容块 in 内容:
            if isinstance(内容块,dict) and 内容块['type']=='text':
                文本块.append(内容块['text'] if 'text' in 内容块 else '')
        文本='\n'.join(文本块)
        if len(标题文本工具.清洗(文本))==0:#只有控制序列与空白的消息不成标题输入
            return None
        return 类(事件.序号,文本)

    @classmethod
    def 收集(类,事件列表:tuple|list,截止序号:int|None=None)->list:
        '按序号收集合格人类消息，可选只收截止序号以内的'
        消息列表=[]
        for 事件 in 事件列表:
            if 截止序号 is not None and 事件.序号>截止序号:
                break
            消息=类.从事件(事件)
            if 消息 is not None:
                消息列表.append(消息)
        return 消息列表

################################ 标题输入状态 ################################
@解析数据类(错误=ValueError)
class 标题输入状态:
    '已折叠的合格消息聚合：首条、条数与末条序号'
    首条:标题消息|None=字段(键名='first')
    条数:int=字段(键名='count',最小值=0)
    末序号:int|None=字段(键名='lastSeq',最小值=0)

    def __post_init__(自身):
        '计数必须与首尾消息序号配套，或三者同时表示空状态'
        是空状态=自身.首条 is None and 自身.末序号 is None and 自身.条数==0
        是成对=(自身.首条 is not None and 自身.末序号 is not None
            and 自身.条数>0 and 自身.首条.序号<=自身.末序号)
        if not 是空状态 and not 是成对:
            raise ValueError('标题输入状态的计数必须与首尾消息 seq 配套')

    @classmethod
    def 空(类)->标题输入状态:
        '还没有任何合格消息'
        return 类(None,0,None)

    @classmethod
    def 从消息列表(类,消息列表:list)->标题输入状态:
        '按收集到的合格消息建聚合；空列表给空状态'
        if len(消息列表)==0:
            return 类.空()
        return 类(消息列表[0],len(消息列表),消息列表[-1].序号)

    def 折入(自身,消息:标题消息)->标题输入状态:
        '把一条合格消息折进聚合；首条只在还没有时补上'
        return 标题输入状态(自身.首条 if 自身.首条 is not None else 消息,自身.条数+1,消息.序号)

################################ 模型与路由 ################################
@解析数据类(错误=会话标题错误)
class 标题路由:
    '一次标题生成用的提供方和模型。交给生成函数时再组回字典'
    提供方:str=字段(键名='provider',最小长度=1)
    模型:str=字段(键名='model',最小长度=1)

@解析数据类(错误=会话标题错误)
class 标题模型:
    '提供方结果里拷出来的模型身份。写入会话事件前再组回字典'
    提供方:str=字段(键名='provider',最小长度=1)
    模型:str=字段(键名='model',最小长度=1)

################################ 标题来源 ################################
@解析数据类(错误=会话标题错误)
class 回退标题来源:
    '确定性回退写下的来源'
    种类:str=字段(键名='kind',固定为='fallback')

@解析数据类(错误=会话标题错误)
class 用户标题来源:
    '显式用户改名写下的来源，它钉住后续自动生成'
    种类:str=字段(键名='kind',固定为='user')

@解析数据类(错误=会话标题错误)
class 提供方标题来源:
    '提供方生成并被接受后写下的来源'
    提供方:str=字段(键名='provider',最小长度=1)
    模型:标题模型|None=字段(键名='model',默认值=None)
    种类:str=字段(键名='kind',固定为='provider')

################################ 标题快照 ################################
@解析数据类(错误=会话标题错误)
class 标题快照:
    '折叠出的最新标题，连同它的来源与事件信封事实'
    标题:str=字段(键名='title')
    消息序号:tuple[int,...]=字段(键名='messageSeqs',元素最小值=0)
    来源:回退标题来源 |用户标题来源 |提供方标题来源=字段(键名='source')
    事件序号:int=字段(键名='eventSeq')
    更新时间毫秒:int=字段(键名='updatedAt')

    @classmethod
    def 从事件(类,事件:会话事件)->标题快照:
        '从一条 session/title 事件收下快照；来源种类不认识即抛'
        数据=事件.数据
        序列=数据['messageSeqs'] if 'messageSeqs' in 数据 and 数据['messageSeqs'] is not None else []
        来源字典=数据['source']
        if not isinstance(来源字典,dict):
            raise 会话标题错误('会话标题来源走入了未知种类')
        种类=来源字典['kind'] if 'kind' in 来源字典 else None
        if 种类=='fallback':
            来源=回退标题来源()
        elif 种类=='user':
            来源=用户标题来源()
        elif 种类=='provider':
            提供方=来源字典['provider']
            if not isinstance(提供方,str) or len(提供方)==0:
                raise 会话标题错误('会话标题来源的 provider 必须是非空字符串')
            模型=None
            if 'model' in 来源字典 and 来源字典['model'] is not None:
                候选=来源字典['model']
                if not isinstance(候选,dict):
                    raise 会话标题错误('会话标题来源的 model 必须含非空的 provider 与 model 字符串')
                try:
                    模型=标题模型.解析({'provider':候选.get('provider'),'model':候选.get('model')})
                except 会话标题错误:
                    raise 会话标题错误('会话标题来源的 model 必须含非空的 provider 与 model 字符串') from None
            来源=提供方标题来源(提供方,模型)
        else:
            raise 会话标题错误('会话标题来源走入了未知种类')
        return 类(数据['title'],tuple(序列),来源,事件.序号,事件.时间戳)

    @classmethod
    def 折叠(类,事件列表:tuple|list)->标题快照|None:
        '从日志折叠最新标题快照'
        for 事件 in reversed(list(事件列表)):
            if 事件.类型!='session/title':
                continue
            return 类.从事件(事件)
        return None

################################ 配置 ################################
@解析数据类(错误=会话标题错误)
class 会话标题配置:
    '回退标题的词数和字节，以及最终标题的字节上限。配置键 fallbackMaxWords、fallbackMaxBytes、maxTitleBytes 在解析时读入'
    回退最大词数:int=字段(键名='fallbackMaxWords',最小值=1,默认值=8)
    回退最大字节:int=字段(键名='fallbackMaxBytes',最小值=1,默认值=80)
    最大标题字节:int=字段(键名='maxTitleBytes',最小值=1,默认值=200)

    def __post_init__(自身):
        '回退标题字节不能超过最终标题上限'
        if 自身.回退最大字节>自身.最大标题字节:
            raise 会话标题错误('fallbackMaxBytes 不能超过 maxTitleBytes')

class 会话标题配置模式:
    '缺省是 8 个词、80 字节回退、200 字节标题'
    def 校验数据(自身,数据:dict|None=None)->会话标题配置:
        '缺省当空对象。三项都必须是正整数，回退不能长过标题上限'
        if 数据 is None:
            return 会话标题配置()
        if type(数据) is not dict:
            raise 会话标题错误('session-title: 配置必须是对象')
        有效数据={}
        for 键名 in ('fallbackMaxWords','fallbackMaxBytes','maxTitleBytes'):
            if 键名 in 数据 and 数据[键名] is not None:
                原始值=数据[键名]
                if isinstance(原始值,bool) or type(原始值) is not int:
                    raise 会话标题错误(f'session-title: {键名} 必须是正整数')
                有效数据[键名]=原始值
        try:
            return 会话标题配置.解析(有效数据)
        except 会话标题错误 as 错误:
            raise 会话标题错误('session-title: '+str(错误)) from None

配置模式=会话标题配置模式()

################################ 提供方登记 ################################
class 标题提供方:
    '登记进本服务的可选提供方：标识、自动模式与生成回调。带回调，保持普通记录'
    def __init__(自身,标识:str,自动模式:str,生成:可调用):
        '收下已经校验过的三项'
        自身.标识=标识
        自身.自动模式=自动模式
        自身.生成=生成

    @classmethod
    def 从原始(类,提供方:dict|None)->标题提供方:
        '发布前校验跨包登记字典；畸形即抛'
        if 提供方 is None or not isinstance(提供方,dict):
            raise 会话标题错误('session-title 提供方必须是对象')
        if not isinstance(提供方.get('id'),str) or len(提供方['id'])==0:
            raise 会话标题错误('session-title 提供方的 id 必须是非空字符串')
        if 提供方.get('automatic') not in ('first-prompt','all-prompts'):
            raise 会话标题错误('session-title 提供方的自动模式非法')
        if not callable(提供方.get('generate')):
            raise 会话标题错误(f'session-title 提供方 {提供方["id"]!r} 需要实现 generate()')
        return 类(提供方['id'],提供方['automatic'],提供方['generate'])

class 在途任务表:
    '完成事件到线程的台账：拆除时按它等待，跳过调用方自己的线程'
    def __init__(自身):
        '空台账'
        自身._表={}

    def 记账(自身,完成:threading.Event,线程:threading.Thread):
        '登记一件还没结束的工作'
        自身._表[完成]=线程

    def 销账(自身,完成:threading.Event):
        '一件工作结束后划掉'
        自身._表.pop(完成,None)

    def 排空(自身):
        '等待表里还没结束、且不是当前线程的工作'
        while len(自身._表)>0:
            当前=list(自身._表.items())
            for 完成,线程 in 当前:
                if 线程 is threading.current_thread():
                    自身._表.pop(完成,None)
                    continue
                完成.wait()
                自身._表.pop(完成,None)

class 标题登记:
    '一代提供方登记：关闭标志与这一代还在跑的工作'
    def __init__(自身,提供方:标题提供方):
        '以提供方建一代登记'
        自身.提供方=提供方
        自身.关闭中=False
        自身.进行中=在途任务表()

    def 标记关闭(自身):
        '关闭后晚到的结果不得提交'
        自身.关闭中=True

################################ 标题工作 ################################
@数据类(frozen=True)
class 待定标题:
    '等请求头到来后再交给提供方的那一次'
    登记:标题登记
    修订:int
    截止序号:int

@数据类(frozen=True)
class 在途标题:
    '已经交给提供方的那一次'
    登记:标题登记
    修订:int
    截止序号:int

class 标题工作:
    '一个会话上标题生成的修订、待定、在途和回退占位'
    def __init__(自身):
        '从第零修订、没有待定与在途开始'
        自身.修订=0
        自身.待定=None
        自身.在途=None
        自身.回退=None

    def 前进修订(自身)->int:
        '前进修订并丢掉待定，旧的在途结果不再提交'
        自身.待定=None
        自身.修订+=1
        return 自身.修订

    def 激活在途(自身,待处理:待定标题)->在途标题:
        '把这一修订的待处理发布成在途调用'
        工作=在途标题(待处理.登记,待处理.修订,待处理.截止序号)
        自身.在途=工作
        return 工作

class 标题工作表:
    '会话到标题工作状态的映射；会话离开时整条丢掉'
    def __init__(自身):
        '空表'
        自身._表={}

    def 获取(自身,会话:会话)->标题工作:
        '取会话的工作状态，没有就建一个'
        状态=自身._表.get(会话)
        if 状态 is None:
            状态=标题工作()
            自身._表[会话]=状态
        return 状态

    def 查找(自身,会话:会话)->标题工作|None:
        '只读已建的工作状态，没有给 None'
        return 自身._表.get(会话)

    def 丢弃(自身,会话:会话):
        '会话离开后丢掉它的工作状态'
        自身._表.pop(会话,None)

    def 清空(自身):
        '拆掉整张表'
        自身._表.clear()

    def 全部(自身)->list:
        '当前全部工作状态的副本，遍历时不受表变动影响'
        return list(自身._表.values())

################################ 提供方结果 ################################
@解析数据类(错误=会话标题错误)
class 标题接受:
    '校验通过的标题、来源序号，以及可选模型'
    标题:str=字段(键名='title',最小长度=1)
    消息序号:tuple[int,...]=字段(键名='messageSeqs',最小长度=1,元素最小值=0)
    模型:标题模型|None=字段(键名='model',默认值=None)

    @classmethod
    def 从结果(类,结果:object,消息列表:list,最大标题字节:int)->标题接受:
        '对照请求里的消息校验提供方输出，并按上限归一化标题'
        if 结果 is None or not isinstance(结果,dict):
            raise 会话标题错误('session-title 提供方返回了非法结果')
        if not isinstance(结果.get('title'),str):
            raise 会话标题错误('session-title 提供方给出的标题必须是字符串')
        标题=归一化会话标题(结果['title'],最大标题字节)
        if len(标题)==0:
            raise 会话标题错误('session-title 提供方返回了空标题')
        序号列表=结果.get('messageSeqs')
        if not isinstance(序号列表,list) or len(序号列表)==0:
            raise 会话标题错误('session-title 提供方必须点名至少一条来源消息 seq')
        顺序={消息.序号:下标 for 下标,消息 in enumerate(消息列表)}
        接受序号=[]
        先前=-1
        for 序号 in 序号列表:
            合法=not isinstance(序号,bool) and isinstance(序号,int) and 序号>=0
            位置=顺序.get(序号)
            if not 合法 or 位置 is None or 位置<=先前:
                raise 会话标题错误('session-title 提供方的 messageSeqs 必须是请求里出现过的、去重且升序的 seq')
            接受序号.append(序号)
            先前=位置
        模型=None
        if 'model' in 结果 and 结果['model'] is not None:
            候选=结果['model']
            if not isinstance(候选,dict):
                raise 会话标题错误('session-title 提供方结果里的 model 必须含非空的 provider 与 model 字符串')
            try:
                模型=标题模型.解析({'provider':候选.get('provider'),'model':候选.get('model')})
            except 会话标题错误:
                raise 会话标题错误('session-title 提供方结果里的 model 必须含非空的 provider 与 model 字符串') from None
        return 类(标题,tuple(接受序号),模型)

################################ 投影登记 ################################
class 标题投影:
    'title 单元的登记描述：状态是非空字符串或空'
    @staticmethod
    def 校验状态(状态:object)->str|None:
        'title 投影只接受非空字符串或空'
        if 状态 is None:
            return None
        if not isinstance(状态,str) or len(状态)==0:
            raise ValueError('标题视图必须是非空字符串或 null')
        return 状态

    @staticmethod
    def 初态(会话头:dict):
        'title 投影初值。会话头不参与初值'
        return None

    @staticmethod
    def 应用(状态:str|None,事件:会话事件)->str|None:
        'title 投影折叠'
        if 事件.类型=='session/title':
            return 事件.数据['title']
        return 状态

    @staticmethod
    def 视图(状态:str|None)->str|None:
        'title 投影视图'
        return 状态

    @classmethod
    def 定义(类)->投影定义:
        '交给会话投影注册表的登记描述'
        return 投影定义('title',1,类.校验状态,类.初态,类.应用,类.视图)

class 标题输入投影:
    'titleInput 单元的登记描述：状态是合格消息的有界聚合'
    @staticmethod
    def 校验状态(状态:object)->dict:
        '投影状态校验；计数必须与首尾序号成对'
        标题输入状态.解析(状态)
        return 状态

    @staticmethod
    def 初态(会话头:dict)->dict:
        'titleInput 投影初值。会话头不参与初值'
        return 标题输入状态.空().转字典()

    @staticmethod
    def 应用(状态:dict,事件:会话事件)->dict:
        '折叠 titleInput 状态；不合格事件原样交回同一个状态'
        消息=标题消息.从事件(事件)
        if 消息 is None:
            return 状态
        return 标题输入状态.解析(状态).折入(消息).转字典()

    @classmethod
    def 定义(类)->投影定义:
        '交给会话投影注册表的登记描述'
        return 投影定义('titleInput',3,类.校验状态,类.初态,类.应用)

标题投影定义=标题投影.定义()
标题输入投影定义=标题输入投影.定义()

def 折叠会话标题(事件列表:tuple|list)->dict|None:
    '从日志折叠最新标题快照，按跨包与落盘的原键交回'
    快照=标题快照.折叠(事件列表)
    if 快照 is None:
        return None
    return 快照.转字典()

################################ 服务 ################################
class 会话标题插件(服务):
    '日志驱动标题与可选提供方'
    def __init__(自身,上下文:上下文,配置值:会话标题配置|dict|None):
        '以 sessionTitle 名安装服务'
        super().__init__(上下文,'sessionTitle')
        if not isinstance(配置值,会话标题配置):
            配置值=配置模式.校验数据(配置值)
        自身._配置=配置值
        自身._登记=None
        自身._工作=标题工作表()
        自身._在途=在途任务表()
        自身._锁=threading.Lock()
        自身._已拆除=False
        上下文.sessionProjections.登记(标题投影定义)
        上下文.sessionProjections.登记(标题输入投影定义)
        上下文.监听('session/event',自身._路由事件)
        def 处理主请求(派发对象:object,选项:object,下一步:可调用)->object:
            '主循环请求到达时启动待处理标题'
            自身._处理主请求(选项)
            return 下一步()
        上下文.监听('llm/stream',处理主请求,{'全局':True,'前置':True})#插到瀑布最前
        上下文.监听('session/disposed',自身._处理会话拆除)
        def 创建拆除效果()->可调用:
            '服务拆除'
            def 执行拆除():
                '不再接纳新工作，并等在途标题做完'
                自身._已拆除=True
                if 自身._登记 is not None:
                    自身._登记.标记关闭()#晚到结果不得提交
                自身._登记=None
                for 状态 in 自身._工作.全部():
                    状态.待定=None
                自身._在途.排空()
                自身._工作.清空()
            return 执行拆除
        上下文.副作用(创建拆除效果,'sessionTitle lifecycle')

    def _判断服务仍活动(自身)->bool:
        '所属插件仍在运行'
        if 自身._已拆除:
            return False
        纤程=自身.ctx.纤程
        return 纤程.编号 is not None and 纤程.状态==纤程状态.已激活

    def _断言服务活动(自身):
        '已卸载则拒绝'
        if not 自身._判断服务仍活动():
            raise 会话标题错误('会话标题服务已拆除')

    def _路由事件(自身,派发对象:object,会话:会话,事件:会话事件):
        '按类型分发'
        if not 自身._判断服务仍活动():
            return
        类型=事件.类型
        if 类型=='user/message':
            自身._处理用户消息(会话,事件)
        elif 类型=='request/header':
            自身._处理请求头(会话,事件)

    def 获取标题(自身,会话:会话)->dict|None:
        '读折叠标题，按跨包的原键交回'
        return 折叠会话标题(会话.snapshotEvents())

    @staticmethod
    def _读取快照(会话:会话)->标题快照|None:
        '包内用的折叠快照，读不到给 None'
        return 标题快照.折叠(会话.snapshotEvents())

    def _读取标题输入(自身,会话:会话)->标题输入状态:
        '从日志收集标题输入的首条、条数与末条序号；没有合格消息时按空状态'
        return 标题输入状态.从消息列表(标题消息.收集(会话.snapshotEvents()))

    def 重命名(自身,会话:会话,标题:str)->dict:
        '接受显式用户标题，并钉住后续自动生成'
        自身._断言服务活动()
        if 自身.ctx.sessions.获取(会话.id) is not 会话:
            raise 会话标题错误(f'会话 {会话.id!r} 不在本存储中在线')
        归一=归一化会话标题(标题,自身._配置.最大标题字节)
        if len(归一)==0:
            raise 会话标题无效错误('会话标题必须含可见字符')
        自身._工作.获取(会话).前进修订()
        会话.append('session/title',{'title':归一,'messageSeqs':[],'source':用户标题来源().转字典()})
        结果=自身._读取快照(会话)
        if 结果 is None:
            raise 会话标题错误('改名后的标题折叠失败')
        return 自身._成快照字典(结果)

    def 刷新(自身,会话:会话,信号:object=None)->dict|None:
        '显式重试提供方；没有提供方时改写回退，从而解开用户钉住'
        自身._断言服务活动()
        if 自身.ctx.sessions.获取(会话.id) is not 会话:
            raise 会话标题错误(f'会话 {会话.id!r} 不在本存储中在线')
        登记=自身._登记
        输入=自身._读取标题输入(会话)
        末序号=输入.末序号
        if 登记 is None or 登记.关闭中 or 末序号 is None:
            当前=自身._读取快照(会话)
            首条=输入.首条
            if 当前 is not None and isinstance(当前.来源,用户标题来源) and 首条 is not None:
                自身._追加回退(会话,首条)
                return 自身.获取标题(会话)
            return 自身._成快照字典(自身._确保回退(会话))
        状态=自身._工作.获取(会话)
        修订=状态.前进修订()
        工作=状态.激活在途(待定标题(登记,修订,末序号))
        请求头值=会话.请求头()
        路由=None
        if isinstance(请求头值,dict) and isinstance(请求头值.get('config'),dict):
            路由=标题路由(请求头值['config']['provider'],请求头值['config']['model'])
        def 执行刷新任务()->标题快照|None:
            '在调用方线程里跑一次提供方调用'
            return 自身._运行提供方(会话,工作,路由)
        return 自身._成快照字典(自身._跟踪任务(执行刷新任务,登记))

    @staticmethod
    def _成快照字典(快照:标题快照|None)->dict|None:
        '跨包交回的快照；没有标题时给 None'
        if 快照 is None:
            return None
        return 快照.转字典()

    def 登记提供方(自身,提供方:dict)->可调用:
        '登记唯一可选提供方；关闭中的登记可以被替换'
        候选=标题提供方.从原始(提供方)
        if 自身._登记 is not None and not 自身._登记.关闭中:
            raise 会话标题错误(f'session-title 提供方 {自身._登记.提供方.标识!r} 已经登记过了')
        登记=标题登记(候选)
        def 创建登记效果()->可调用:
            '登记并在拆除时等这一代做完'
            自身._登记=登记
            def 拆除这一代():
                '不再提交这一代，并等它做完'
                登记.标记关闭()#晚到结果不得提交
                for 状态 in 自身._工作.全部():
                    待处理=状态.待定
                    if 待处理 is not None and 待处理.登记 is 登记:
                        状态.待定=None
                登记.进行中.排空()
                if 自身._登记 is 登记:
                    自身._登记=None
            return 拆除这一代
        return 自身.ctx.副作用(创建登记效果,'sessionTitle.register()')

    def _处理用户消息(自身,会话:会话,事件:会话事件):
        '用户钉住则跳过；否则按提供方节奏挂起，并推迟回退'
        if not 自身._判断服务仍活动():
            return
        来源=事件.数据['source'] if 'source' in 事件.数据 else None
        if 来源 is None or 来源['kind']!='user' or 标题消息.从事件(事件) is None:
            return
        当前=自身._读取快照(会话)
        if 当前 is not None and isinstance(当前.来源,用户标题来源):
            return
        def 执行回退任务():
            '失败只记警告'
            try:
                自身._确保回退(会话)
            except Exception as 错误:
                if not 自身._判断服务仍活动():
                    return
                自身.ctx.日志.警告(f'会话「{会话.id}」：回退标题更新失败：{错误}')
        自身._推迟任务(执行回退任务)
        登记=自身._登记
        if 登记 is not None and not 登记.关闭中:
            次数=自身._读取标题输入(会话).条数
            无父='parentSession' not in 会话.header
            应调度=登记.提供方.自动模式=='all-prompts' or (无父 and 次数==1 and 自身._读取快照(会话) is None)
            if 应调度:
                状态=自身._工作.获取(会话)
                修订=状态.前进修订()
                状态.待定=待定标题(登记,修订,事件.序号)

    def _处理请求头(自身,会话:会话,事件:会话事件):
        '请求头序号晚于待处理水位时，用头里的路由启动'
        if not 自身._判断服务仍活动():
            return
        状态=自身._工作.查找(会话)
        待处理=状态.待定 if 状态 is not None else None
        if 状态 is None or 待处理 is None or 待处理.截止序号>=事件.序号:
            return
        配置=事件.数据['header']['config']
        自身._开始待处理(会话,状态,待处理,标题路由(配置['provider'],配置['model']))

    def _处理主请求(自身,选项:object):
        '路由未变的主循环请求，在步骤已开始且头已对齐时启动'
        if not 自身._判断服务仍活动() or not isinstance(选项,dict) or 'sessionId' not in 选项 or 选项['sessionId'] is None or not 调用配置工具.是否循环请求(选项):
            return
        会话=自身.ctx.sessions.获取(选项['sessionId'])
        状态=自身._工作.查找(会话) if 会话 is not None else None
        待处理=状态.待定 if 状态 is not None else None
        if 会话 is None or 状态 is None or 待处理 is None:
            return
        边界状态=自身.ctx.sessionProjections.状态(会话,'turnBoundary')
        边界=边界状态.get('lastStepBoundary') if isinstance(边界状态,dict) else None
        请求头值=会话.请求头()
        路由=请求头值.get('config') if isinstance(请求头值,dict) else None
        对齐=isinstance(边界,dict) and 边界.get('kind')=='start' and isinstance(路由,dict) and 路由.get('provider')==选项.get('provider') and 路由.get('model')==选项.get('model')
        if not 对齐:
            return
        自身._开始待处理(会话,状态,待处理,标题路由(选项['provider'],选项['model']))

    def _处理会话拆除(自身,派发对象:object,会话:会话):
        '会话离开后不再提交它的标题'
        自身._工作.丢弃(会话)

    def _开始待处理(自身,会话:会话,状态:标题工作,待处理:待定标题,路由:标题路由):
        '取走这一修订，并在线程里调用提供方'
        if 状态.待定 is 待处理:
            状态.待定=None
        def 执行待处理任务():
            '修订仍当前时才启动'
            if 自身._登记 is not 待处理.登记 or 待处理.登记.关闭中 or 自身._工作.查找(会话) is not 状态 or 状态.修订!=待处理.修订:
                return
            工作=状态.激活在途(待处理)
            try:
                自身._运行提供方(会话,工作,路由)
            except Exception as 错误:
                if not 自身._判断服务仍活动():
                    return
                自身.ctx.日志.警告(f'会话「{会话.id}」：自动生成标题失败：{错误}')
        自身._推迟任务(执行待处理任务,待处理.登记)

    def _运行提供方(自身,会话:会话,工作:在途标题,路由:标题路由|None)->标题快照|None:
        '执行并接受当前修订'
        try:
            自身._断言当前(会话,工作)
            自身._确保回退(会话)
            自身._断言当前(会话,工作)
            事件列表=会话.snapshotEvents()
            消息列表=标题消息.收集(事件列表,工作.截止序号)
            当前标题=标题快照.折叠(事件列表)
            请求={'session':会话,'messages':[消息.转字典() for 消息 in 消息列表]}
            if 路由 is not None:
                请求['route']=路由.转字典()
            if 当前标题 is not None:
                请求['currentTitle']=当前标题.转字典()
            结果=工作.登记.提供方.生成(请求)
            自身._断言当前(会话,工作)
            接受=标题接受.从结果(结果,消息列表,自身._配置.最大标题字节)
            来源=提供方标题来源(工作.登记.提供方.标识,接受.模型)
            会话.append('session/title',{'title':接受.标题,'messageSeqs':list(接受.消息序号),'source':来源.转字典()})
            return 自身._读取快照(会话)
        finally:
            状态=自身._工作.查找(会话)
            if 状态 is not None and 状态.在途 is 工作:
                状态.在途=None

    def _断言当前(自身,会话:会话,工作:在途标题):
        '提供方、修订或会话过期则失败'
        自身._断言服务活动()
        状态=自身._工作.查找(会话)
        if 自身._登记 is not 工作.登记 or 状态 is None or 状态.在途 is not 工作 or 状态.修订!=工作.修订 or 自身.ctx.sessions.获取(会话.id) is not 会话:
            raise 会话标题错误('会话标题生成状态在没有取消的情况下变了')

    def _推迟任务(自身,任务:可调用,登记:标题登记|None=None):
        '把工作放到线程里，拆除时能等它停'
        完成=threading.Event()
        def 执行推迟任务():
            '活动时才执行'
            try:
                if 自身._判断服务仍活动():
                    任务()
            finally:
                完成.set()
                自身._在途.销账(完成)
                if 登记 is not None:
                    登记.进行中.销账(完成)
        线程=threading.Thread(target=执行推迟任务,daemon=True)#后台
        自身._在途.记账(完成,线程)#排空时跳过这个工作自己的线程
        if 登记 is not None:#提供方也要等
            登记.进行中.记账(完成,线程)
        线程.start()

    def _跟踪任务(自身,任务:可调用,登记:标题登记)->标题快照|None:
        '同步执行，但仍计入拆除等待'
        完成=threading.Event()
        当前线程=threading.current_thread()#排空跳过调用方
        自身._在途.记账(完成,当前线程)
        登记.进行中.记账(完成,当前线程)
        try:
            return 任务()
        finally:
            完成.set()
            自身._在途.销账(完成)
            登记.进行中.销账(完成)

    def _追加回退(自身,会话:会话,首条:标题消息):
        '用确定性回退覆盖当前标题'
        标题=回退会话标题(首条.文本,自身._配置.回退最大词数,自身._配置.回退最大字节)
        if len(标题)==0:
            return
        会话.append('session/title',{'title':标题,'messageSeqs':[首条.序号],'source':回退标题来源().转字典()})

    def _确保回退(自身,会话:会话)->标题快照|None:
        '还没有标题时写第一条确定性回退'
        #已有标题，或首条导不出文本时，这次不写回退
        自身._断言服务活动()
        当前=自身._读取快照(会话)
        if 当前 is not None:
            return 当前
        首条=自身._读取标题输入(会话).首条
        if 首条 is None:
            return None
        标题=回退会话标题(首条.文本,自身._配置.回退最大词数,自身._配置.回退最大字节)
        if len(标题)==0:
            return None

        #同一会话只让一个线程占住回退占位
        状态=自身._工作.获取(会话)
        with 自身._锁:
            既有回退事件=状态.回退
            if 既有回退事件 is None:
                等待=threading.Event()
                状态.回退=等待
            else:
                等待=None

        #等待方等占位结束再读；占位方确认仍无标题后写入并唤醒
        if 等待 is None:
            既有回退事件.wait()
            return 自身._读取快照(会话)
        try:
            自身._断言服务活动()
            if 自身.ctx.sessions.获取(会话.id) is not 会话:
                raise 会话标题错误(f'会话 {会话.id!r} 不在本存储中在线')
            期间标题=自身._读取快照(会话)
            if 期间标题 is not None:
                return 期间标题
            会话.append('session/title',{'title':标题,'messageSeqs':[首条.序号],'source':回退标题来源().转字典()})
            return 自身._读取快照(会话)
        finally:
            状态.回退=None
            等待.set()

会话标题插件.依赖=['sessions','sessionProjections']
会话标题插件.Config=配置模式
会话标题插件.name='session-title'
default=会话标题插件

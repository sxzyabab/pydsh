'工具执行体的共用取用：调用方、聊天归属、线程限制、消息定位与视图'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import hashlib,json,re
if 仅类型检查:
    from .协议 import 即时通讯配置
    from .工具 import 工具宿主
    from .异常 import 即时通讯错误
lazy from .异常 import (
    即时通讯错误,
    即时通讯配置错误,
    即时通讯所有权错误,
    即时通讯准入错误,
    即时通讯不可用,
    即时通讯容量,
    即时通讯持久化错误,
    即时通讯冲突,
)
lazy from .协议 import 键工具
lazy from .媒体 import 媒体引用工具
lazy from .发送 import 授予链工具,线程工具

__all__=[
    '序号形态','已截断','工具结果工具','工具调用工具','线程限制工具',
    '消息定位工具','消息视图工具','文本限额工具','操作标识工具','返回真',
]

序号形态=re.compile(r'^#?([0-9]+)\Z',re.ASCII)#12 与 #12 两种写法都认；\Z 而非 $，避免匹配到末尾换行之前
已截断='\n…（已截断：结果超过配置的读取上限）'

#工具结果的 code 是线上身份，从领域类型映射，字符串保持原契约
_失败码表=(
    (即时通讯配置错误,'configuration'),
    (即时通讯所有权错误,'ownership'),
    (即时通讯准入错误,'access'),
    (即时通讯不可用,'unavailable'),
    (即时通讯容量,'capacity'),
    (即时通讯持久化错误,'persistence'),
    (即时通讯冲突,'conflict'),
)

class 工具结果工具:
    '工具边界上的失败结果'
    @staticmethod
    def 错误值(错误:即时通讯错误)->dict:
        '一条声明过的拒绝，模型可以直接照它行动'
        码=None
        for 类型,登记码 in _失败码表:
            if isinstance(错误,类型):
                码=登记码
                break
        if 码 is None:
            raise KeyError('没有登记工具边界的即时通讯失败类型：'+type(错误).__name__)
        return {'status':'error','code':码,'message':str(错误)}

class 工具调用工具:
    '一次工具调用的会话、聊天与机器人身份'
    @staticmethod
    def 调用方(宿主:工具宿主,执行上下文:object)->dict:
        '这次调用服务的那个托管会话记录；别的会话一律算所有权错误'
        智能体=执行上下文.智能体
        记录=None if 智能体 is None else 宿主.会话宿主.属于(智能体.session.id)
        if 智能体 is None or 记录 is None:
            raise 即时通讯所有权错误('即时通讯工具需要一个由即时通讯宿主服务的会话')
        return 记录

    @staticmethod
    def 归属聊天(宿主:工具宿主,记录:dict,聊天引用:str|None)->str:
        '这次调用作用的聊天：按键或平台标识找到一条绑定，都不给就用主场绑定'
        绑定表=[]
        for 项 in 授予链工具.授予链(宿主.会话宿主,记录['sessionId']):
            绑定表.extend(项['bindings'])
        if 聊天引用 is None:
            主场=None
            for 绑定 in 绑定表:
                if 绑定.get('home') is True:
                    主场=绑定
                    break
            if 主场 is None and len(绑定表)>0:
                主场=绑定表[0]
            if 主场 is None:
                raise 即时通讯准入错误('这个会话没有绑定任何即时通讯聊天')
            return 主场['chat']
        目标=聊天引用.strip()
        for 绑定 in 绑定表:
            if 绑定['chat']==目标:
                return 绑定['chat']
        for 绑定 in 绑定表:
            if 键工具.拆分键(绑定['chat'])['id']==目标:
                return 绑定['chat']
        raise 即时通讯准入错误(f'聊天 {聊天引用} 对这个会话不可用')

    @staticmethod
    def 机器人自身标识(宿主:工具宿主,聊天:str)->object:
        'serve 这个聊天的机器人的平台用户 id；没挂载就是 None'
        try:
            return 宿主.机器人(聊天)['selfId']
        except 即时通讯不可用:
            return None

class 线程限制工具:
    '记录授予链上的线程限制'
    @staticmethod
    def 允许线程集(宿主:工具宿主,记录:dict,聊天:str,只算可写:bool=False)->set|None:
        '这个聊天在记录授予链上的线程限制；None 表示任意线程或主时间线'
        绑定表=[]
        for 项 in 授予链工具.授予链(宿主.会话宿主,记录['sessionId']):
            绑定表.extend(项['bindings'])
        线程集=set()
        命中=False
        for 绑定 in 绑定表:
            if 绑定['chat']!=聊天:
                continue
            if 只算可写 and not 绑定['writable']:
                continue
            命中=True
            if 绑定.get('thread') is None:
                return None
            线程集.add(绑定['thread'])
        if not 命中:
            return None
        return 线程集

    @staticmethod
    def 线程判定(宿主:工具宿主,记录:dict,聊天:str)->可调用|None:
        '强制线程限制的消息谓词；无限制就是 None'
        允许=线程限制工具.允许线程集(宿主,记录,聊天)
        if 允许 is None:
            return None

        def 判定(消息:dict)->bool:
            '消息是否落在获准的线程里'
            return 线程工具.在允许线程里(消息,允许)
        return 判定

class 消息定位工具:
    '按序号或消息键在聊天里定位一条消息'
    @staticmethod
    def 解析消息(宿主:工具宿主,聊天:str,消息引用:str,允许线程:set|None)->dict:
        '按每聊天序号（#12、12）或消息键（机器人|标识、裸标识）在聊天里定位一条消息'
        文本=消息引用.strip()
        匹配=序号形态.match(文本)
        序号=None if 匹配 is None else int(匹配.group(1))
        if 序号 is None:
            标识=文本[文本.rfind('|')+1:] if '|' in 文本 else 文本
            消息=宿主.读取消息(聊天,标识)
        else:
            消息=None
            for 候选 in 宿主.历史.之后(聊天,序号-1,1):
                if 候选['seq']==序号:
                    消息=候选
                    break
            if 消息 is None:
                raise 即时通讯准入错误(f'聊天 {聊天} 里没有消息 {消息引用}')
            消息=宿主.读取消息(聊天,键工具.拆分键(消息['key'])['id'])
        if 允许线程 is not None and not 线程工具.在允许线程里(消息,允许线程):
            raise 即时通讯准入错误(f'消息 {消息引用} 在这个会话获准的线程之外')
        return 消息

class 消息视图工具:
    '工具结果里的消息与发布形态'
    @staticmethod
    def 视图(消息:dict,自身标识:object)->dict:
        '一条已存消息在工具里的形态'
        提及=[]
        for 用户 in 消息['mentions']['users']:
            if 用户['id']==自身标识:
                continue
            项={'id':用户['id']}
            if 用户.get('name') is not None:
                项['name']=用户['name']
            提及.append(项)
        结果={
            'key':消息['key'],
            'seq':消息['seq'],
            'chat':消息['chat']['key'],
            'sender':消息['sender'].get('name') or 消息['sender']['id'],
            'senderId':消息['sender']['id'],
            'self':消息['sender']['self'],
            'time':消息['time'],
            'text':消息['text'],
            'mentions':提及,
            'media':[媒体引用工具.媒体标签(引用) for 引用 in 媒体引用工具.媒体引用表(消息)],
        }
        if 消息.get('quote') is not None:
            结果['quote']=消息['quote']['key']
        if 消息.get('thread') is not None:
            结果['thread']=消息['thread']['id']
        return 结果

    @staticmethod
    def 发送视图(结果:dict)->dict:
        '一次发布的结果值'
        值={'status':结果['status']}
        if 结果.get('message') is not None:
            值['message']=结果['message']['key']
            值['seq']=结果['message']['seq']
        if 结果.get('report') is not None:
            报告=结果['report']
            值['report']=报告['summary']() if hasattr(报告,'summary') else str(报告)
        if 结果.get('error') is not None:
            值['error']=结果['error']
        return 值

class 文本限额工具:
    '给模型读的文本的 UTF-8 字节上限'
    @staticmethod
    def 截断utf8(文本:str,最大字节:int)->str:
        '把一段 UTF-8 文本截到至多 最大字节 个字节，切点落在字符边界'
        已用=0
        截到=0
        for 字符 in 文本:
            字节数=len(字符.encode('utf-8'))
            if 已用+字节数>最大字节:
                break
            已用=已用+字节数
            截到=截到+1
        return 文本[:截到]

    @staticmethod
    def 限制文本(文本:str,配置:即时通讯配置)->str:
        '把一段给模型读的文本限制在 maxReadBytes 个 UTF-8 字节内'
        上限=配置.工具.最大读字节
        编码=文本.encode('utf-8')
        if len(编码)<=上限:
            return 文本
        提示=已截断.encode('utf-8')
        if 上限<=len(提示):
            return 文本限额工具.截断utf8(已截断,上限)
        return 文本限额工具.截断utf8(文本,上限-len(提示))+已截断

    @staticmethod
    def 紧凑json(值:object)->str:
        '不带空白的 JSON 文本'
        return json.dumps(值,ensure_ascii=False,separators=(',',':'))

class 操作标识工具:
    '工具调用的回执键'
    @staticmethod
    def 操作标识(会话标识:str,调用号:str)->str:
        '工具用的回执键：sha256(会话标识 \\0 调用号)'
        return hashlib.sha256((会话标识+'\u0000'+调用号).encode('utf-8')).hexdigest()

def 返回真()->bool:
    '这些工具不持有共享状态，可以并行'
    return True

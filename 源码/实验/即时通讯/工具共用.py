'工具执行体的共用取用：调用方、聊天归属、线程限制、消息定位与视图'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import hashlib,json,re
if 仅类型检查:
    from .协议 import 即时通讯配置
    from .工具 import 工具宿主
    from .异常 import 即时通讯错误
from .异常 import (
    即时通讯错误,
    即时通讯配置错误,
    即时通讯所有权错误,
    即时通讯准入错误,
    即时通讯不可用,
    即时通讯容量,
    即时通讯持久化错误,
    即时通讯冲突,
)
from .协议 import 拆分键
from .媒体 import 媒体标签,媒体引用表
from .发送 import 授予链,在允许线程里

__all__=[
    '序号形态','已截断','取即时通讯失败码','错误值','调用方','归属聊天','允许线程集',
    '线程判定','机器人自身标识','解析消息','序号匹配','视图','发送视图',
    '提及语法','花名册','截断utf8','限制文本','操作标识','返回真','紧凑json',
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

def 取即时通讯失败码(错误:即时通讯错误)->str:
    '''把即时通讯失败映射成工具结果里的稳定码。

    未登记的类型当场 KeyError，新增失败种类必须同时决定它的线上身份'''
    for 类型,码 in _失败码表:
        if isinstance(错误,类型):
            return 码
    raise KeyError('没有登记工具边界的即时通讯失败类型：'+type(错误).__name__)

def 错误值(错误:即时通讯错误)->dict:
    '一条声明过的拒绝，模型可以直接照它行动'
    return {'status':'error','code':取即时通讯失败码(错误),'message':str(错误)}

def 调用方(宿主:工具宿主,执行上下文:object)->dict:
    '这次调用服务的那个托管会话记录；别的会话一律算所有权错误'
    智能体=执行上下文.智能体
    记录=None if 智能体 is None else 宿主.会话宿主.属于(智能体.session.id)
    if 智能体 is None or 记录 is None:
        raise 即时通讯所有权错误('即时通讯工具需要一个由即时通讯宿主服务的会话')
    return 记录

def 归属聊天(宿主:工具宿主,记录:dict,聊天引用:str|None)->str:
    '这次调用作用的聊天：按键或平台标识找到一条绑定，都不给就用主场绑定'
    绑定表=[]
    for 项 in 授予链(宿主.会话宿主,记录['sessionId']):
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
        if 拆分键(绑定['chat'])['id']==目标:
            return 绑定['chat']
    raise 即时通讯准入错误(f'聊天 {聊天引用} 对这个会话不可用')

def 允许线程集(宿主:工具宿主,记录:dict,聊天:str,只算可写:bool=False)->set|None:
    '这个聊天在记录授予链上的线程限制；None 表示任意线程或主时间线'
    绑定表=[]
    for 项 in 授予链(宿主.会话宿主,记录['sessionId']):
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

def 线程判定(宿主:工具宿主,记录:dict,聊天:str)->可调用|None:
    '强制线程限制的消息谓词；无限制就是 None'
    允许=允许线程集(宿主,记录,聊天)
    if 允许 is None:
        return None

    def 判定(消息:dict)->bool:
        '消息是否落在获准的线程里'
        return 在允许线程里(消息,允许)
    return 判定

def 机器人自身标识(宿主:工具宿主,聊天:str)->object:
    'serve 这个聊天的机器人的平台用户 id；没挂载就是 None'
    try:
        return 宿主.机器人(聊天)['selfId']
    except 即时通讯不可用:
        return None

def 解析消息(宿主:工具宿主,聊天:str,消息引用:str,允许线程:set|None)->dict:
    '按每聊天序号（#12、12）或消息键（机器人|标识、裸标识）在聊天里定位一条消息'
    文本=消息引用.strip()
    序号=序号匹配(文本)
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
        消息=宿主.读取消息(聊天,拆分键(消息['key'])['id'])
    if 允许线程 is not None and not 在允许线程里(消息,允许线程):
        raise 即时通讯准入错误(f'消息 {消息引用} 在这个会话获准的线程之外')
    return 消息

def 序号匹配(文本:str)->int|None:
    '把 #12 或 12 解析成序号；不是序号引用就是 None'
    匹配=序号形态.match(文本)
    return None if 匹配 is None else int(匹配.group(1))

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
        'media':[媒体标签(引用) for 引用 in 媒体引用表(消息)],
    }
    if 消息.get('quote') is not None:
        结果['quote']=消息['quote']['key']
    if 消息.get('thread') is not None:
        结果['thread']=消息['thread']['id']
    return 结果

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

def 提及语法(成员:dict)->str:
    '点到一个人的 markdown：提及寻址平台用户 id 并显示名字'
    标识=成员['id']
    清理=''.join(字符 for 字符 in 标识 if 字符.isalnum() or 字符 in '_-')
    名字=''.join(字符 for 字符 in (成员.get('name') or '') if 字符 not in '<>&"')
    return '<at user_id="'+清理+'">'+名字+'</at>'

def 花名册(宿主:工具宿主,聊天:str,查询:str|None,配置:即时通讯配置)->dict:
    '翻页列出一个聊天的成员，只留 query 点到的人，最多 maxMembers 个'
    #限额：成员数、页数和筛选词在翻页前定好
    界=配置.工具.最大成员
    最多页=配置.工具.最大成员页
    关键词='' if 查询 is None else 查询.strip().lower()
    成员列表=[]
    游标=None
    页数=0
    while True:
        #翻页：满员、没有下一页或页数到顶就停
        if 页数==最多页:
            return {'chat':聊天,'members':成员列表,'total':len(成员列表),'more':True}
        每页=100 if 关键词 else min(界-len(成员列表),100)
        页=宿主.成员(聊天,游标,每页)
        满=False
        for 成员 in 页['data']:
            名字=成员.get('name') or ''
            if 关键词 and 关键词 not in 名字.lower():
                continue
            if len(成员列表)==界:
                满=True
                break
            项={'id':成员['id'],'mention':提及语法(成员)}
            if 名字:
                项['name']=名字
            成员列表.append(项)
        if 满:
            return {'chat':聊天,'members':成员列表,'total':len(成员列表),'more':True}
        if 页.get('next') is None:
            return {'chat':聊天,'members':成员列表,'total':len(成员列表),'more':False}
        if len(成员列表)==界:
            return {'chat':聊天,'members':成员列表,'total':len(成员列表),'more':True}
        游标=页['next']
        页数=页数+1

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

def 限制文本(文本:str,配置:即时通讯配置)->str:
    '把一段给模型读的文本限制在 maxReadBytes 个 UTF-8 字节内'
    上限=配置.工具.最大读字节
    编码=文本.encode('utf-8')
    if len(编码)<=上限:
        return 文本
    提示=已截断.encode('utf-8')
    if 上限<=len(提示):
        return 截断utf8(已截断,上限)
    return 截断utf8(文本,上限-len(提示))+已截断

def 操作标识(会话标识:str,调用号:str)->str:
    '工具用的回执键：sha256(会话标识 \\0 调用号)'
    return hashlib.sha256((会话标识+'\u0000'+调用号).encode('utf-8')).hexdigest()

def 返回真()->bool:
    '这些工具不持有共享状态，可以并行'
    return True

def 紧凑json(值:object)->str:
    '不带空白的 JSON 文本'
    return json.dumps(值,ensure_ascii=False,separators=(',',':'))

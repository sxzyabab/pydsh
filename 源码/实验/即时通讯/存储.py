'按聊天单调递增序号的消息存储、保留期清扫，以及 ctx.im.history 的读取面'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from ...基础设施.通用工具 import 当前毫秒,重载运算符
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .协议 import 即时通讯配置
lazy from .异常 import 即时通讯持久化错误,即时通讯容量
lazy from .状态 import 消息域声明
lazy from .协议 import 键工具

__all__=['消息存储','最近保留条数']

最近保留条数=100


class 消息次序工具:
    '已存消息与待派发状态的排序键'
    @staticmethod
    def 按序号(消息:dict)->int:
        '按每聊天序号排序'
        return 消息['seq']

    @staticmethod
    def 派发次序(状态:dict)->tuple:
        '派发顺序：先按聊天键，再按聊天内序号'
        return (状态['message']['chat']['key'],状态['message']['seq'])

    @staticmethod
    def 首个更后下标(消息列表:list,序号:int|float)->int:
        '第一条 seq 大于给定位置的消息的下标（每聊天的消息表按 seq 升序且有界）'
        下标=0
        for 消息 in 消息列表:
            if 消息['seq']>序号:
                break
            下标+=1
        return 下标


class 消息存储:
    '耐久消息存储：同一把锁里先查后写，读打内存镜像'

    def __init__(自身,上下文:上下文,配置:即时通讯配置):
        自身.上下文=上下文
        自身.配置=配置
        自身.锁=threading.RLock()
        自身.域=None
        自身.聊天表={}
        自身.事件表={}
        自身.记录表={}
        自身.别名表={}
        自身.聊天消息表={}
        自身.最近结果=[]

    def 启动(自身):
        '打开 im_messages 域，把已存聊天、事件与消息装进内存镜像'
        域=自身.上下文.storageDomain.open(消息域声明)
        自身.域=域
        for 键,聊天 in 域.chats.entries():
            自身.聊天表[键]=聊天
        for 键,事件 in 域.events.entries():
            自身.事件表[键]=事件
        for 键,记录 in 域.messages.entries():
            自身.记录表[键]=记录
            自身.索引别名(记录['message'])
            聊天键值=记录['message']['chat']['key']
            if 聊天键值 in 自身.聊天消息表:
                自身.聊天消息表[聊天键值].append(记录['message'])
            else:
                自身.聊天消息表[聊天键值]=[记录['message']]
        #介质保的是插入顺序而不是 seq 顺序：重启后补投的聊天仍要按 seq 升序
        for 消息列表 in 自身.聊天消息表.values():
            消息列表.sort(key=消息次序工具.按序号)

    def 关闭(自身):
        '关掉域并清空镜像'
        with 自身.锁:
            域=自身.域
            自身.域=None
            自身.聊天表.clear()
            自身.事件表.clear()
            自身.记录表.clear()
            自身.别名表.clear()
            自身.聊天消息表.clear()
        if 域 is not None:
            域.close()

    def 触碰聊天(自身,聊天:dict):
        '登记或刷新一个聊天的身份（来源按第一条准入规则）；没变就不重写'
        with 自身.锁:
            if 自身.是当前聊天(聊天):
                return
            已知=自身.聊天表.get(聊天['key'])
            记录={
                'key':聊天['key'],
                'bot':聊天['bot'],
                'ref':dict(聊天['ref']),
                'source':聊天['source'],
                'seq':0 if 已知 is None else 已知['seq'],
                'updatedAt':当前毫秒(),
            }
            自身.域.chats[聊天['key']]=记录
            自身.聊天表[聊天['key']]=记录

    def 聊天(自身,键:str)->dict|None:
        '一个已准入聊天的留存身份；从未准入过的聊天是 None'
        with 自身.锁:
            记录=自身.聊天表.get(键)
        if 记录 is None:
            return None
        return {
            'key':记录['key'],
            'bot':记录['bot'],
            'ref':dict(记录['ref']),
            'source':记录['source'],
        }

    def 存入(自身,草稿:dict,派发:str)->dict:
        '存一条消息，分配该聊天的下一个 seq；同一个键幂等。派发是 pending 或 none'
        #同一个键已在就交回；none 被要求 pending 时才提升
        with 自身.锁:
            已知=自身.记录表.get(草稿['key'])
            if 已知 is not None:
                if 派发=='pending' and 已知['dispatch']=='none' and 已知['message']['via']!='self':
                    提升=dict(已知)
                    提升['dispatch']='pending'
                    自身.域.messages[草稿['key']]=提升
                    自身.记录表[草稿['key']]=提升
                return 已知['message']
            #新消息：腾出位置并分配下一个 seq
            自身.淘汰(草稿['chat']['key'])
            存入时刻=当前毫秒()
            已知聊天=自身.聊天表.get(草稿['chat']['key'])
            序号=(0 if 已知聊天 is None else 已知聊天['seq'])+1
            消息=dict(草稿)
            消息['seq']=序号
            聊天记录={
                'key':草稿['chat']['key'],
                'bot':草稿['chat']['bot'],
                'ref':dict(草稿['chat']['ref']),
                'source':草稿['chat']['source'],
                'seq':序号,
                'updatedAt':存入时刻,
            }
            #计数器先写：中途崩只留空洞，绝不重复
            自身.域.chats[聊天记录['key']]=聊天记录
            自身.聊天表[聊天记录['key']]=聊天记录
            记录={'message':消息,'dispatch':派发,'storedAt':存入时刻}
            自身.域.messages[草稿['key']]=记录
            自身.记录表[草稿['key']]=记录
            #别名和聊天列表指向刚写入的这条，锁外再广播
            自身.索引别名(消息)
            if 草稿['chat']['key'] in 自身.聊天消息表:
                自身.聊天消息表[草稿['chat']['key']].append(消息)
            else:
                自身.聊天消息表[草稿['chat']['key']]=[消息]
        自身.上下文.广播('im/stored',消息)
        return 消息

    def 结算(自身,键:str,结果:object):
        '记下一次消息瀑布的结局（恰好一次的对账）'
        with 自身.锁:
            记录=自身.记录表.get(键)
            if 记录 is None:
                raise 即时通讯持久化错误(f'即时通讯消息 {键} 已经不在存储里')
            下一条={'message':记录['message'],'dispatch':'done','outcome':结果,'storedAt':记录['storedAt']}
            自身.域.messages[键]=下一条
            自身.记录表[键]=下一条
            自身.最近结果.append({'key':键,'outcome':结果,'at':当前毫秒()})
            if len(自身.最近结果)>最近保留条数:
                del 自身.最近结果[0:len(自身.最近结果)-最近保留条数]

    def 待派发(自身)->list:
        '仍在等派发的入站消息，按（聊天, seq）升序'
        with 自身.锁:
            状态列表=[]
            for 记录 in 自身.记录表.values():
                if 记录['dispatch']=='pending':
                    状态列表.append({'message':记录['message'],'dispatch':记录['dispatch']})
            状态列表.sort(key=消息次序工具.派发次序)
            return 状态列表

    def 状态(自身,键:str)->dict|None:
        '一条已存消息的派发状态'
        with 自身.锁:
            return 自身.记录表.get(键)

    def 最近(自身,条数:int)->list:
        '最近的结局，供 status() 诊断；只留内存，永不落盘'
        with 自身.锁:
            return list(自身.最近结果[-条数:]) if 条数>0 else []

    def 事件(自身,键:str)->dict|None:
        '一条平台事件的去重记录；第一次投递之前是 None'
        with 自身.锁:
            return 自身.事件表.get(键)

    def 记住事件(自身,键:str,事件:dict):
        '耐久记下一条平台事件；入站只在它落定之后回执'
        with 自身.锁:
            自身.域.events[键]=事件
            自身.事件表[键]=事件

    def 清扫(自身,此刻:int|float):
        '过期超期保留的记录，pending 的永不过期'
        with 自身.锁:
            截止=此刻-自身.配置.保留毫秒
            过期消息=[]
            for 记录 in 自身.记录表.values():
                if 记录['dispatch']!='pending' and 记录['storedAt']<截止:
                    过期消息.append(记录['message'])
            if len(过期消息)>0:
                表=自身.域.messages
                for 消息 in 过期消息:
                    表.pop(消息['key'])
                    自身.记录表.pop(消息['key'],None)
                    自身.摘别名(消息)
                for 消息列表 in 自身.聊天消息表.values():
                    保留=[消息 for 消息 in 消息列表 if 消息['key'] in 自身.记录表]
                    if len(保留)!=len(消息列表):
                        消息列表[:]=保留
            过期事件=[]
            for 键,事件 in 自身.事件表.items():
                if 事件['receivedAt']<截止:
                    过期事件.append(键)
            if len(过期事件)>0:
                表=自身.域.events
                for 键 in 过期事件:
                    表.pop(键)
                for 键 in 过期事件:
                    自身.事件表.pop(键,None)

    def 之后(自身,聊天:str,序号:int|float,条数:int,保留:可调用|None=None)->list:
        'seq 大于给定位置的最多 条数 条消息，最旧的在前'
        with 自身.锁:
            消息列表=自身.聊天消息表.get(聊天)
            if 消息列表 is None or 条数<=0:
                return []
            起点=消息次序工具.首个更后下标(消息列表,序号)
            if 保留 is None:
                return list(消息列表[起点:起点+条数])
            结果=[]
            for 消息 in 消息列表[起点:]:
                if 保留(消息):
                    结果.append(消息)
                if len(结果)==条数:
                    break
            return 结果

    def 之前(自身,聊天:str,序号:int|float,条数:int,保留:可调用|None=None)->list:
        'seq 小于给定位置的最多 条数 条消息，最旧的在前'
        with 自身.锁:
            消息列表=自身.聊天消息表.get(聊天)
            if 消息列表 is None or 条数<=0:
                return []
            终点=消息次序工具.首个更后下标(消息列表,序号-1)
            if 保留 is None:
                return list(消息列表[max(0,终点-条数):终点])
            结果=[]
            for 消息 in reversed(消息列表[:终点]):
                if 保留(消息):
                    结果.insert(0,消息)
                if len(结果)==条数:
                    break
            return 结果

    @重载运算符('[]')
    def 获取(自身,键:str)->dict|None:
        '按规范键或已记录的别名（机器人|别名）取一条已存消息'
        with 自身.锁:
            记录=自身.记录表.get(键)
            if 记录 is not None:
                return 记录['message']
            规范=自身.别名表.get(键)
            if 规范 is None:
                return None
            记录=自身.记录表.get(规范)
            return None if 记录 is None else 记录['message']

    def 最新(自身,聊天:str)->dict|None:
        '一个聊天最新的一条消息'
        with 自身.锁:
            消息列表=自身.聊天消息表.get(聊天)
            if 消息列表 is None or len(消息列表)==0:
                return None
            return 消息列表[-1]

    def 淘汰(自身,聊天:str):
        '丢掉该聊天最旧的已结算消息，直到再放一条也不超 maxRecords'
        消息列表=自身.聊天消息表.get(聊天)
        if 消息列表 is None:
            return
        while len(消息列表)>=自身.配置.最大记录数:
            牺牲=None
            for 消息 in 消息列表:
                记录=自身.记录表.get(消息['key'])
                if 记录 is not None and 记录['dispatch']!='pending':
                    牺牲=消息
                    break
            if 牺牲 is None:
                raise 即时通讯容量(
                    f'即时通讯聊天 {聊天} 的 {len(消息列表)} 条消息全在等派发；先处理掉待办，或者调大 maxRecords',
                    永久=True)
            自身.域.messages.pop(牺牲['key'])
            自身.记录表.pop(牺牲['key'],None)
            自身.摘别名(牺牲)
            消息列表.remove(牺牲)

    def 索引别名(自身,消息:dict):
        '同一条消息的平台别名也指向规范键'
        别名=消息.get('aliases')
        if 别名 is None:
            return
        for 项 in 别名:
            自身.别名表[键工具.消息键之(消息['chat']['bot'],项)]=消息['key']

    def 摘别名(自身,消息:dict):
        '去掉一条消息登记的全部别名'
        别名=消息.get('aliases')
        if 别名 is None:
            return
        for 项 in 别名:
            自身.别名表.pop(键工具.消息键之(消息['chat']['bot'],项),None)

    def 是当前聊天(自身,聊天:dict)->bool:
        '已存聊天记录是否已经描述了这份身份'
        已知=自身.聊天表.get(聊天['key'])
        if 已知 is None:
            return False
        if 已知['bot']!=聊天['bot'] or 已知['source']!=聊天['source']:
            return False
        return (已知['ref']['id']==聊天['ref']['id']
            and 已知['ref']['type']==聊天['ref']['type']
            and 已知['ref'].get('name')==聊天['ref'].get('name'))



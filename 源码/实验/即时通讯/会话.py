'托管会话：按所有者定义的键存会话记录，耐久投递意图带去重与重启恢复，绑定、重置、停止、父链查找与一次性拆除'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查,Any
import hashlib,threading
from pydantic import BaseModel,ConfigDict,Field
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .协议 import 即时通讯配置
    from .托管 import 智能体宿主
from ...基础设施.通用工具 import 当前毫秒,重载运算符
from ...存储.存储域 import 域声明,域表
from .异常 import (
    即时通讯错误,
    即时通讯配置错误,
    即时通讯所有权错误,
    即时通讯不可用,
    即时通讯容量,
    即时通讯持久化错误,
    即时通讯准入错误,
)
from .协议 import 输入字节数,键链

__all__=['会话域声明','投递消息标识','会话标识之','会话宿主','会话域名称']

会话域名称='im_sessions'
会话域版本=1

class 绑定模式(BaseModel):
    '一条聊天绑定'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    聊天:str=Field(alias='chat',description='聊天键')
    可写:bool=Field(alias='writable',description='是否接受写入')
    家:bool|None=Field(None,alias='home',description='是否是家聊天')
    线程:str|None=Field(None,alias='thread',description='线程标识')


class 限制模式(BaseModel):
    '会话的允许与拒绝名单'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    允许:tuple[str,...]|None=Field(None,alias='allow',description='允许的名单')
    拒绝:tuple[str,...]|None=Field(None,alias='deny',description='拒绝的名单')


class 组合模式(BaseModel):
    '托管会话的智能体组合'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    预设:str=Field(alias='agentPreset',description='智能体预设名')
    工作目录:str=Field(alias='cwd',description='工作目录')
    提供方:str=Field(alias='provider',description='模型提供方')
    模型:str=Field(alias='model',description='模型名')
    限制:限制模式=Field(alias='restrict',description='允许与拒绝名单')


class 会话模式(BaseModel):
    '一条托管会话记录'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    键:str=Field(alias='key',description='聊天键')
    拥有者:str=Field(alias='owner',description='拥有者')
    会话标识:str=Field(alias='sessionId',description='会话标识')
    代次:int=Field(alias='generation',ge=0,description='重置代次')
    组合:组合模式=Field(alias='composition',description='智能体组合')
    绑定表:tuple[绑定模式,...]=Field(alias='bindings',description='聊天绑定')
    输出:str|None=Field(None,alias='output',description='输出目标')
    父:str|None=Field(None,alias='parent',description='父会话')
    临时:bool|None=Field(None,alias='ephemeral',description='是否临时会话')
    元数据:Any=Field(None,alias='meta',description='附加元数据')
    创建时刻:float=Field(alias='createdAt',description='创建时刻的纪元毫秒')
    最近活跃时刻:float=Field(alias='lastActiveAt',description='最近活跃的纪元毫秒')


class 投递记录模式(BaseModel):
    '一条耐久投递记录'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    会话:str=Field(alias='session',description='会话标识')
    投递:Any=Field(alias='delivery',description='投递内容')
    创建时刻:float=Field(alias='createdAt',description='创建时刻的纪元毫秒')
    已准入:bool=Field(alias='admitted',description='是否已准入')

class 重置记录模式(BaseModel):
    '一条会话重置记录'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    替换为:str=Field(alias='replaced',description='被替换的会话')
    起始代次:int=Field(alias='fromGeneration',ge=0,description='重置前的代次')
    创建时刻:float=Field(alias='createdAt',description='创建时刻的纪元毫秒')

会话域声明=域声明(
    名称=会话域名称,
    版本=会话域版本,
    表声明项=(
        ('sessions',域表(会话模式)),
        ('deliveries',域表(投递记录模式)),
        ('resets',域表(重置记录模式)),
    ),
)


def 会话标识之(键:str,代次:int)->str:
    '一代托管会话的会话标识：im-<sha256(键#代次) 前 32 位>。重置推进代次，旧 id 再也不回来'
    摘要=hashlib.sha256((键+'#'+str(代次)).encode('utf-8')).hexdigest()
    return 'im-'+摘要[:32]


def 投递消息标识(会话标识:str,投递标识:str)->str:
    '一次投递装进收件箱时携带的用户消息标识。跨重启稳定，日志去重就认它'
    摘要=hashlib.sha256((会话标识+'|'+投递标识).encode('utf-8')).hexdigest()
    return 'im-'+摘要[:32]


class 会话宿主:
    '会话记录、绑定、耐久投递，以及重置和停止'

    def __init__(自身,上下文:上下文,配置:即时通讯配置,代理:智能体宿主,格式化:可调用):
        '代理是智能体宿主，格式化是 ctx.im.format 的实现'
        自身.上下文=上下文
        自身.配置=配置
        自身.代理=代理
        自身.格式化=格式化
        自身.锁=threading.RLock()
        自身.域=None
        自身.记录表={}
        自身.标识表={}
        自身.投递表={}
        自身.重置表={}
        自身.退役标识=set()
        自身.触发器表={}
        自身.链=键链()
        自身.持有=False
        自身.已拆=False

    def 启动(自身):
        '打开域、装载记录，并开始恢复待投递（除非被挂起）'
        自身.已拆=False
        域=自身.上下文.storageDomain.open(会话域声明)
        自身.域=域
        for 键,记录 in 域.sessions.entries():
            自身.索引(记录)
            for 代次 in range(记录['generation']):
                自身.退役标识.add(会话标识之(记录['key'],代次))
        for 标识,已存 in 域.deliveries.entries():
            自身.投递表[标识]=已存
        for 标识,已存 in 域.resets.entries():
            自身.重置表[标识]=已存
        自身.重试()

    def 挂起(自身):
        '在放行之前不跑恢复，已存投递不会在兄弟插件起来之前打开智能体'
        自身.持有=True

    def 放行(自身):
        '结束挂起并开始恢复，除非已经在拆'
        if not 自身.持有 or 自身.已拆:
            return
        自身.持有=False
        自身.重试()

    def 重试(自身):
        '恢复一遍待投递。从不抛出：准入不了的意图留在记录里等下一遍'
        if 自身.域 is None or 自身.持有:
            return
        with 自身.锁:
            待办=[标识 for 标识,已存 in 自身.投递表.items() if not 已存['admitted']]
        for 标识 in 待办:
            if 自身.持有 or 自身.已拆:
                return
            with 自身.锁:
                已存=自身.投递表.get(标识)
            if 已存 is None:
                continue
            try:
                自身.准入(已存['session'],标识)
            except 即时通讯错误 as 错误:
                #一份准入不了的投递不能饿死其余投递，下一遍从头再试
                自身.上下文.日志.警告(f'即时通讯投递 {标识} 仍未准入：{错误}')
        自身.清扫过期()

    def 清扫过期(自身):
        '丢掉过了保留期的已准入投递与已提交重置收据'
        if 自身.域 is None:
            return
        截止=当前毫秒()-自身.配置.保留毫秒
        with 自身.锁:
            过期投递=[标识 for 标识,已存 in 自身.投递表.items()
                if 已存['admitted'] and 已存['createdAt']<截止]
            过期重置=[]
            for 标识,已存 in 自身.重置表.items():
                #未提交的重置收据永不清扫：它替换掉的那一代还在托管，先丢收据会让那一代的旧投递在下一遍被准入
                if 自身.在托管(已存['replaced']) is not None or 已存['createdAt']>=截止:
                    continue
                过期重置.append(标识)
            if len(过期投递)==0 and len(过期重置)==0:
                return
            投递表=自身.域.deliveries
            for 标识 in 过期投递:
                投递表.pop(标识)
                自身.投递表.pop(标识,None)
            收据表=自身.域.resets
            for 标识 in 过期重置:
                收据表.pop(标识)
                自身.重置表.pop(标识,None)

    def 关闭(自身):
        '关掉域（智能体由宿主拆）'
        自身.已拆=True
        自身.持有=True
        自身.链.排空()
        with 自身.锁:
            域=自身.域
            自身.域=None
        if 域 is not None:
            域.close()

    def 托管(自身,会话标识:str)->dict|None:
        '会话标识当前的精确托管记录，不沿父链走'
        with 自身.锁:
            键=自身.标识表.get(会话标识)
            if 键 is None:
                return None
            return 自身.记录表.get(键)

    def 触发器(自身,会话标识:str)->object:
        '开启这一轮那次投递的触发器消息（渲染器引用它）'
        with 自身.锁:
            return 自身.触发器表.get(会话标识)

    def 待投递数(自身)->int:
        '还没装进收件箱的投递意图条数'
        with 自身.锁:
            条数=0
            for 已存 in 自身.投递表.values():
                if not 已存['admitted']:
                    条数=条数+1
            return 条数

    def 确保(自身,规格:dict)->dict:
        '按键取或建一条记录；已有记录时刷新组合、绑定、输出与元数据'
        #按键查找；键或所有者为空就拒绝
        if len(规格['key'].strip())==0 or len(规格['owner'].strip())==0:
            raise 即时通讯配置错误('即时通讯会话需要一个非空的键与所有者')
        新建=None
        with 自身.锁:
            已知=自身.记录表.get(规格['key'])
            if 已知 is not None:
                if 已知['owner']!=规格['owner']:
                    raise 即时通讯所有权错误(
                        f'即时通讯会话 {规格["key"]} 属于 {已知["owner"]}，不是 {规格["owner"]}')
                #已有：所有者必须是同一个，再刷新组合、绑定、输出和元数据
                更新={
                    'key':规格['key'],
                    'owner':规格['owner'],
                    'sessionId':已知['sessionId'],
                    'generation':已知['generation'],
                    'composition':规格['composition'],
                    'bindings':规格['bindings'],
                    'output':规格.get('output'),
                    'parent':规格.get('parent'),
                    'ephemeral':规格.get('ephemeral'),
                    'meta':规格.get('meta'),
                    'createdAt':已知['createdAt'],
                    'lastActiveAt':已知['lastActiveAt'],
                }
                自身.保存(更新)
                return 更新
            #没有：预留第 0 代标识，落盘后广播 created
            会话标识=会话标识之(规格['key'],0)
            自身.预留(会话标识)
            此刻=当前毫秒()
            新建={
                'key':规格['key'],
                'owner':规格['owner'],
                'sessionId':会话标识,
                'generation':0,
                'composition':规格['composition'],
                'bindings':规格['bindings'],
                'output':规格.get('output'),
                'parent':规格.get('parent'),
                'ephemeral':规格.get('ephemeral'),
                'meta':规格.get('meta'),
                'createdAt':此刻,
                'lastActiveAt':此刻,
            }
            自身.保存(新建)
        自身.上下文.广播('im/session/created',新建)
        return 新建

    @重载运算符('[]')
    def 获取(自身,键或标识:str)->dict|None:
        '按所有者键或会话标识取记录'
        with 自身.锁:
            键=自身.标识表.get(键或标识)
            if 键 is not None:
                return 自身.记录表.get(键)
            return 自身.记录表.get(键或标识)

    def 列出(自身,过滤:dict|None=None)->list:
        '按所有者、绑定聊天或父会话筛选；缺席的字段匹配一切'
        过滤={} if 过滤 is None else 过滤
        with 自身.锁:
            全部=list(自身.记录表.values())
        return [记录 for 记录 in 全部
            if (过滤.get('owner') is None or 记录['owner']==过滤['owner'])
            and (过滤.get('parent') is None or 记录.get('parent')==过滤['parent'])
            and (过滤.get('chat') is None or any(绑定['chat']==过滤['chat'] for 绑定 in 记录['bindings']))]

    def 按聊天(自身,聊天:str)->list:
        '绑定包含这个聊天的全部记录'
        return 自身.列出({'chat':聊天})

    def 已投递到(自身,键:str,投递标识:str)->str|None:
        '键的任意一代（包括被重置退役的）已经准入过这次投递的会话标识；没有就是 None'
        with 自身.锁:
            当前=自身.记录表.get(键)
            if 当前 is None:
                return None
            候选=set()
            for 代次 in range(当前['generation'],-1,-1):
                候选.add(会话标识之(键,代次))
            for 已存 in 自身.投递表.values():
                if not 已存['admitted']:
                    continue
                if 已存['session'] in 候选 and 已存['delivery'].get('id')==投递标识:
                    return 已存['session']
            return None

    def 投递(自身,目标:object,投递:dict):
        '耐久投递：先记下意图，再准入；被重置丢掉时拒绝，让调用方投给替换后的那一代'
        记录=自身.解析目标(目标)
        标识=记录['sessionId']+'|'+投递['id']
        with 自身.锁:
            已知=自身.投递表.get(标识)
        if 已知 is not None:
            if not 已知['admitted']:
                自身.准入(已知['session'],标识)
                with 自身.锁:
                    仍在=标识 in 自身.投递表
                if not 仍在:
                    raise 即时通讯不可用(f'即时通讯投递 {投递["id"]} 已被一次会话重置丢弃')
            return
        已存={'session':记录['sessionId'],'delivery':投递,'createdAt':当前毫秒(),'admitted':False}
        #与入站消息同一套预算，也量在同一份载荷上：意图重复的是它携带的消息，而不是每条再来一份
        if 输入字节数(投递)>自身.配置.最大输入字节:
            raise 即时通讯容量('即时通讯投递超出配置的字节上限',永久=True)
        with 自身.锁:
            if 自身.在托管(记录['sessionId']) is None:
                raise 即时通讯不可用(f'即时通讯投递 {投递["id"]} 已被一次会话重置丢弃')
            自身.域.deliveries[标识]=已存
            自身.投递表[标识]=已存
        自身.准入(记录['sessionId'],标识)
        #重置在这次意图记下期间跑完的，会把它替换掉的那一代未投递意图一并丢掉，这条也算
        with 自身.锁:
            仍在=标识 in 自身.投递表
        if not 仍在:
            raise 即时通讯不可用(f'即时通讯投递 {投递["id"]} 已被一次会话重置丢弃')

    def 准入(自身,会话标识:str,标识:str,刚记下:bool=False)->object:
        '把一条已记录的投递插进会话收件箱，除非日志里已经有它；随后标成已准入'
        记录=自身.托管(会话标识)
        if 记录 is None:
            raise 即时通讯不可用(f'即时通讯投递 {标识} 的会话已经不再托管')
        return 自身.链.运行(记录['key'],自身.准入体之(会话标识,标识,刚记下))

    def 准入体之(自身,会话标识:str,标识:str,刚记下:bool)->可调用:
        '准入的闭包；调用方已按会话键串行'
        def 执行准入():
            '准入的执行体'
            with 自身.锁:
                已存=自身.投递表.get(标识)
                if 已存 is None or 已存['admitted']:
                    return
                当前=自身.托管(会话标识)
                if 当前 is None:
                    #重置换掉了这一代，这份意图永远准入不了：忘掉它，并拒绝让调用方投给替换后的那一代
                    if 会话标识 in 自身.退役标识:
                        自身.丢弃(标识)
                    raise 即时通讯不可用(
                        f'即时通讯会话 {会话标识} 的投递 {标识} 已经不再托管')
                if 自身.有待定重置(会话标识):
                    raise 即时通讯不可用(
                        f'即时通讯会话 {会话标识} 有一次未提交的重置，投递 {标识} 仍然待定')
            投递=已存['delivery']
            智能体=自身.代理.打开(当前)
            消息标识=投递消息标识(会话标识,投递['id'])
            自身.插入(智能体,会话标识,投递,消息标识,刚记下)
            with 自身.锁:
                已准入=dict(已存)
                已准入['admitted']=True
                最新=自身.解析目标(当前['key'])
                自身.域.deliveries[标识]=已准入
                自身.投递表[标识]=已准入
                更新=dict(最新)
                更新['lastActiveAt']=当前毫秒()
                自身.保存(更新)
            if 当前.get('ephemeral') is True and 投递['mode']!='inject':
                自身.代理.空闲后拆除(会话标识)
        return 执行准入

    def 重置(自身,键:str,原因:object,选项:dict|None=None)->str|None:
        '推进代次并拆掉活智能体，下一次 ensure 会建一份全新会话。返回被替换的会话标识'
        选项={} if 选项 is None else 选项
        自身.要求域()
        收据键=None
        if 选项.get('operationId') is not None:
            收据键=键+'|'+选项['operationId']
        with 自身.锁:
            已知=自身.记录表.get(键)
            if 已知 is None:
                if 收据键 is None:
                    return None
                已记=自身.重置表.get(收据键)
                return None if 已记 is None else 已记['replaced']
            if 收据键 is not None:
                已记=自身.重置表.get(收据键)
                if 已记 is not None and 已知['generation']>已记['fromGeneration']:
                    return 已记['replaced']
        结果=自身.链.运行(键,自身.重置体之(键,收据键,选项))
        if 结果['新'] is not None:
            自身.上下文.广播('im/session/reset',结果['旧'],原因)
            自身.上下文.广播('im/session/created',结果['新'])
        return 结果['replaced']

    def 重置体之(自身,键:str,收据键:str|None,选项:dict)->可调用:
        '重置的闭包：整条生命周期作为一个串行操作跑完'
        def 执行重置():
            '重置的执行体'
            #代次已经推进，或期望代次对不上，这次重置不再做
            with 自身.锁:
                当前=自身.解析目标(键)
                已记=None if 收据键 is None else 自身.重置表.get(收据键)
                if 已记 is not None:
                    if 当前['generation']>已记['fromGeneration']:
                        return {'replaced':已记['replaced'],'旧':None,'新':None}
                elif 选项.get('expectedGeneration') is not None:
                    if 当前['generation']!=选项['expectedGeneration']:
                        return {'replaced':None,'旧':None,'新':None}
            #拆掉这一代的活智能体，再在锁里推进代次
            自身.代理.拆除(当前['sessionId'])
            with 自身.锁:
                最新=自身.解析目标(键)
                此刻=当前毫秒()
                #收据先于 sessions 落盘：save 失败或进程退出时，重放会把代次推进到 fromGeneration+1；
                #而 save 已提交之后的重放看见 generation > fromGeneration，直接返回 replaced，不会重置第二次
                if 收据键 is not None and 已记 is None:
                    收据={'replaced':最新['sessionId'],'fromGeneration':最新['generation'],'createdAt':此刻}
                    自身.域.resets[收据键]=收据
                    自身.重置表[收据键]=收据
                代次=最新['generation']+1
                下一=dict(最新)
                下一['sessionId']=会话标识之(键,代次)
                下一['generation']=代次
                下一['createdAt']=此刻
                下一['lastActiveAt']=此刻
                未投递=[标识 for 标识,已存 in 自身.投递表.items()
                    if 已存['session']==最新['sessionId'] and not 已存['admitted']]
                投递表=自身.域.deliveries
                for 标识 in 未投递:
                    投递表.pop(标识)
                    自身.投递表.pop(标识,None)
                自身.保存(下一)
                自身.标识表.pop(最新['sessionId'],None)
                自身.退役标识.add(最新['sessionId'])
                自身.触发器表.pop(最新['sessionId'],None)
            return {'replaced':最新['sessionId'],'旧':最新,'新':下一}
        return 执行重置

    def 绑定(自身,目标:object,绑定列表:list):
        '替换一条记录的绑定'
        记录=自身.解析目标(目标)
        def 执行绑定():
            '绑定的执行体'
            with 自身.锁:
                当前=自身.解析目标(记录['key'])
                下一=dict(当前)
                下一['bindings']=绑定列表
                自身.保存(下一)
        自身.链.运行(记录['key'],执行绑定)

    def 智能体(自身,目标:object)->object:
        '活智能体（按记录的组合建或恢复）。按稳定键串行在途的重置与准入之后重新解析'
        with 自身.锁:
            if isinstance(目标,str) and 目标 in 自身.退役标识:
                raise 即时通讯不可用(f'即时通讯会话 {目标} 已被一次重置替换')
            初始=自身.解析目标(目标)
        return 自身.链.运行(初始['key'],自身.智能体体之(初始,目标))

    def 智能体体之(自身,初始:dict,目标:object)->可调用:
        '取智能体的闭包'
        def 执行取智能体():
            '取智能体的执行体'
            with 自身.锁:
                当前=自身.解析目标(初始['key'])
                if isinstance(目标,str) and 目标!=初始['key'] and 当前['sessionId']!=目标:
                    raise 即时通讯不可用(f'即时通讯会话 {目标} 已被一次重置替换')
                if 自身.有待定重置(当前['sessionId']):
                    raise 即时通讯不可用(
                        f'即时通讯会话 {当前["sessionId"]} 有一次未提交的重置，恢复之后再重试')
            return 自身.代理.打开(当前)
        return 执行取智能体

    def 属于(自身,会话标识:str)->dict|None:
        '沿父链找到最近一条托管记录；只有委派的子智能体才继承创建者的聊天'
        见过=set()
        当前=会话标识
        while 当前 is not None and 当前 not in 见过:
            记录=自身.托管(当前)
            if 记录 is not None:
                return 记录
            见过.add(当前)
            智能体=自身.上下文.agents.获取(当前)
            会话头=智能体.session.header if 智能体 is not None else None
            if 会话头 is None or 会话头.get('origin')!='subagent':
                当前=None
            else:
                当前=会话头.get('parentSession')
        return None

    def 停止(自身,目标:object)->int:
        '清空这个会话耐久排队里的待处理输入，返回清掉的条数；正在跑的那一轮不受影响（本仓没有取消通道）'
        记录=自身.解析目标(目标)
        智能体=自身.代理[记录['sessionId']]
        if 智能体 is None:
            return 0
        条数=len(智能体.inbox.下一步队列)+len(智能体.inbox.下一轮队列)
        智能体.inbox.清空()
        return 条数

    def 插入(自身,智能体:object,会话标识:str,投递:dict,消息标识:str,刚记下:bool):
        '把一次投递装进它的会话收件箱：先冲盘，再按日志查重，最后按模式插入'
        自身.上下文.agents.带发起方(智能体,自身.插入体之(智能体,会话标识,投递,消息标识,刚记下))

    def 插入体之(自身,智能体:object,会话标识:str,投递:dict,消息标识:str,刚记下:bool)->可调用:
        '插入的闭包，跑在发起方边界里'
        def 执行插入():
            '插入的执行体'
            内容=投递['content']
            内容是消息列=是消息列表(内容)
            自身.冲盘(智能体)
            已插入=not 刚记下 and 自身.已插入(会话标识,消息标识)
            if not 已插入:
                块=内容
                if 内容是消息列:
                    选项={'media':投递.get('media') is True}
                    if 投递.get('header') is not None:
                        选项['header']=投递['header']
                    块=自身.格式化(内容,选项)
                触发器=投递.get('trigger')
                if 触发器 is None and 内容是消息列:
                    触发器=内容[-1]
                if 投递['mode']!='inject' and 触发器 is not None:
                    with 自身.锁:
                        自身.触发器表[会话标识]=触发器
                消息={'id':消息标识,'role':'user','content':块,'source':{'kind':'im','form':'relay'}}
                if 投递['mode']=='inject':
                    智能体.注入(消息)
                elif 投递['mode']=='followup':
                    智能体.后续(消息)
                else:
                    智能体.转向(消息)
            自身.冲盘(智能体)
        return 执行插入

    def 冲盘(自身,智能体:object):
        '准入要求一个活动的会话持久化监听'
        if not 自身.上下文.sessions.落盘(智能体.session):
            raise 即时通讯持久化错误('即时通讯准入需要一个活动的会话持久化监听')

    def 已插入(自身,会话标识:str,消息标识:str)->bool:
        '这条会话的耐久日志里是否已经有携带该消息标识的收件箱插入'
        句柄=自身.上下文.sessionPersistence.打开(会话标识,'read')
        with 句柄:
            读回=句柄.读取事件切片(0,None,None)
            for 事件 in 读回['events']:
                if 事件['type']!='agent/inbox/spliced':
                    continue
                for 消息 in 事件['data']['inserted']:
                    if 消息['id']==消息标识:
                        return True
            return False

    def 预留(自身,会话标识:str):
        '拒绝一个在即时通讯存储之外已经存在的会话标识'
        if 自身.上下文.agents.获取(会话标识) is not None:
            raise 即时通讯所有权错误(f'会话 {会话标识} 已经在即时通讯存储之外存在')
        if 自身.上下文.sessionPersistence.观察(会话标识) is not None:
            raise 即时通讯所有权错误(f'会话 {会话标识} 已经在即时通讯存储之外存在')

    def 解析目标(自身,目标:object)->dict:
        '按标识或键取记录；没有就拒绝'
        记录=自身[目标]
        if 记录 is None:
            raise 即时通讯准入错误(f'没有托管 {目标} 这个即时通讯会话')
        return 记录

    def 索引(自身,记录:dict):
        '把记录挂进两张索引表'
        自身.记录表[记录['key']]=记录
        自身.标识表[记录['sessionId']]=记录['key']

    def 保存(自身,记录:dict):
        '落盘一条记录并刷新索引'
        自身.域.sessions[记录['key']]=记录
        自身.索引(记录)

    def 有待定重置(自身,会话标识:str)->bool:
        '这条会话是否有一条未提交的重置收据'
        for 已存 in 自身.重置表.values():
            if 已存['replaced']==会话标识:
                return True
        return False

    def 丢弃(自身,标识:str):
        '忘掉一份已经无处可投的投递意图'
        with 自身.锁:
            自身.域.deliveries.pop(标识)
            自身.投递表.pop(标识,None)

    def 在托管(自身,会话标识:str)->dict|None:
        '这个会话标识是否仍是某条记录的当前代'
        return 自身.托管(会话标识)

    def 要求域(自身):
        '未打开或已关闭时拒绝'
        if 自身.域 is None:
            raise 即时通讯不可用('即时通讯会话存储没有打开')


def 是消息列表(内容:object)->bool:
    '投递内容是已存消息列表还是预先格式化好的内容块'
    if not isinstance(内容,list) or len(内容)==0:
        return False
    return 'type' not in 内容[0]

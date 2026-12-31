'面向模型的只读 Cordis 能力查询的宿主注册表'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 服务
lazy from ...工具.值 import json值工具
lazy from ...类型化远程调用.协议 import 线模式校验
lazy from .异常 import 动态cordis错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '巡检注册表服务','宿主巡检查询上下文','宿主巡检提供方登记',
    '巡检方法','巡检清单',
]


@数据类(frozen=True)
class 巡检方法:
    '一条巡检方法'
    名称:str
    说明:str
    输入模式:object
    输出模式:object

    @classmethod
    def 从原始(类,原始:dict)->巡检方法:
        '从线协议方法字典收成对象'
        return 类(原始['name'],原始['description'],原始['inputSchema'],原始['outputSchema'])

    def 转字典(自身)->dict:
        '写成线协议方法'
        return {
            'name':自身.名称,
            'description':自身.说明,
            'inputSchema':自身.输入模式,
            'outputSchema':自身.输出模式,
        }


@数据类(frozen=True)
class 巡检清单:
    '一个巡检提供方的清单'
    标识:str
    说明:str
    方法们:tuple
    平面:object=None

    @classmethod
    def 从原始(类,原始:dict)->巡检清单:
        '从线协议清单字典收成对象'
        方法们=[]
        for 方法 in 原始['methods']:
            方法们.append(巡检方法.从原始(方法))
        平面=原始['platform'] if 'platform' in 原始 else None
        return 类(原始['id'],原始['description'],tuple(方法们),平面)

    def 转字典(自身)->dict:
        '写成线协议清单'
        结果={
            'id':自身.标识,
            'description':自身.说明,
            'methods':[方法.转字典() for 方法 in 自身.方法们],
        }
        if 自身.平面 is not None:
            结果['platform']=自身.平面
        return 结果


class 巡检工具:
    '巡检清单的视图、校验与方法查找'

    @staticmethod
    def 视图(平面:str,清单:巡检清单)->巡检清单:
        '拼一条带平面的目录行'
        return 巡检清单(清单.标识,清单.说明,清单.方法们,平面)

    @staticmethod
    def 校验清单(清单:object)->巡检清单:
        '校验提供方清单并收成对象'
        清单=巡检清单.从原始(清单)
        if 清单.标识.strip()=='':
            raise 动态cordis错误('Cordis 巡检提供方 id 不能为空')
        if 清单.说明.strip()=='':
            raise 动态cordis错误(f'Cordis 巡检提供方 "{清单.标识}" 需要说明')
        名集=set()
        方法表=[]
        for 方法 in 清单.方法们:
            if 方法.名称.strip()=='':
                raise 动态cordis错误(f'Cordis 巡检提供方 "{清单.标识}" 有空方法名')
            if 方法.名称 in 名集:
                raise 动态cordis错误(f'Cordis 巡检提供方 "{清单.标识}" 重复方法 "{方法.名称}"')
            if 方法.说明.strip()=='':
                raise 动态cordis错误(f'Cordis 巡检方法 {清单.标识}.{方法.名称} 需要说明')
            线模式校验.断言受支持(方法.输入模式)
            线模式校验.断言受支持(方法.输出模式)
            名集.add(方法.名称)
            方法表.append(方法)
        return 巡检清单(清单.标识,清单.说明,tuple(方法表),清单.平面)

    @staticmethod
    def 查找方法(清单:巡检清单,方法名:str)->巡检方法:
        '按名找方法；没有则抛'
        for 候选 in 清单.方法们:
            if 候选.名称==方法名:
                return 候选
        raise 动态cordis错误(f'Cordis 巡检提供方 "{清单.标识}" 没有方法 "{方法名}"')

    @staticmethod
    def 校验输入(平面:str,提供方:str,方法:巡检方法,输入:object):
        '对照输入模式校验；不合则抛'
        候选=输入 if 输入 is not None else {}
        违规=线模式校验.校验值(方法.输入模式,候选,'input')
        if len(违规)>0:
            raise 动态cordis错误(
                f'{平面} Cordis 巡检 {提供方}.{方法.名称} 拒绝了输入: '+'; '.join(违规)
            )

    @staticmethod
    def 校验输出(平面:str,提供方:str,方法:巡检方法,数据:object)->object:
        '快照并对照输出模式校验，返回脱离后的 JSON'
        try:
            快照=json值工具.快照json值(数据)
        except ValueError:
            raise 动态cordis错误(f'{平面} Cordis 巡检 {提供方}.{方法.名称} 返回了非 JSON 值') from None
        违规=线模式校验.校验值(方法.输出模式,快照,'output')
        if len(违规)>0:
            raise 动态cordis错误(
                f'{平面} Cordis 巡检 {提供方}.{方法.名称} 返回了非法输出: '+'; '.join(违规)
            )
        return 快照

class 宿主巡检查询上下文:
    '交给宿主巡检查询的上下文'
    def __init__(自身,信号:object,智能体:object):
        '记下查询信号与智能体'
        自身.信号=信号
        自身.智能体=智能体

class 宿主巡检提供方登记:
    '与可序列化清单配对的本地登记'
    def __init__(自身,清单:object,查询:可调用):
        '清单为巡检清单或线协议字典；查询(方法名,输入,上下文)返回 JSON'
        自身.清单=清单
        自身.查询=查询

class 待巡检查询:
    '一条尚未落定的客户端巡检查询'
    def __init__(自身,请求:dict,方法:巡检方法,落定:可调用):
        '记下请求、方法和唤醒回调'
        自身.请求=请求
        自身.方法=方法
        自身.落定=落定

class 巡检注册表服务(服务):
    '两套面向模型的巡检工具背后的注册表与跨页路由器'
    def __init__(自身,上下文:上下文):
        '以 cordisInspect 键提供进程全局宿主注册表'
        super().__init__(上下文,'cordisInspect')
        自身._提供方={}
        自身._待处理={}
        自身._客户端清单=None
        自身._下一请求=1
        自身._锁=threading.Lock()

    def 登记(自身,提供方登记:宿主巡检提供方登记)->可调用:
        '登记一个宿主提供方，返回幂等拆除器'
        清单=巡检工具.校验清单(提供方登记.清单)
        if 清单.标识 in 自身._提供方:
            raise 动态cordis错误(f'宿主 Cordis 巡检提供方 "{清单.标识}" 已登记')
        登记下的提供方=宿主巡检提供方登记(清单,提供方登记.查询)
        自身._提供方[清单.标识]=登记下的提供方
        def 拆除():
            '仍是本条才拿掉'
            if 清单.标识 in 自身._提供方 and 自身._提供方[清单.标识] is 登记下的提供方:
                del 自身._提供方[清单.标识]
        return 拆除

    def 同步客户端清单(自身,提供方列表:list):
        '替换镜像的客户端提供方目录'
        见过的清单标识=set()
        校验过的清单=[]
        for 提供方 in 提供方列表:
            清单=巡检工具.校验清单(提供方)
            if 清单.标识 in 见过的清单标识:
                raise 动态cordis错误(f'客户端 Cordis 巡检清单重复提供方 "{清单.标识}"')
            见过的清单标识.add(清单.标识)
            校验过的清单.append(清单)
        自身._客户端清单=tuple(校验过的清单)

    def 列出(自身)->list:
        '已知的完整宿主与客户端提供方目录，宿主在前'
        结果=[巡检工具.视图('host',登记.清单).转字典() for 登记 in 自身._提供方.values()]
        if 自身._客户端清单 is not None:
            for 清单 in 自身._客户端清单:
                结果.append(巡检工具.视图('client',清单).转字典())
        return 结果

    def 查询(自身,平面:str,提供方标识:str,方法名:str,输入:object,智能体:object,信号:object)->object:
        '在所属平面上执行一条提供方查询'
        if 平面=='host':
            if 提供方标识 not in 自身._提供方:
                raise 动态cordis错误(f'宿主 Cordis 巡检提供方 "{提供方标识}" 未登记')
            登记=自身._提供方[提供方标识]
            方法=巡检工具.查找方法(登记.清单,方法名)
            巡检工具.校验输入('宿主',提供方标识,方法,输入)
            数据=登记.查询(方法名,输入,宿主巡检查询上下文(信号,智能体))
            return 巡检工具.校验输出('宿主',提供方标识,方法,数据)
        return 自身.查询客户端(提供方标识,方法名,输入,智能体,信号)

    def 结算客户端查询(自身,智能体:object,请求标识:object,决议:dict)->dict:
        '接受待处理查询的第一条合法客户端响应'
        with 自身._锁:
            if 请求标识 not in 自身._待处理:
                return {'accepted':False}
            待处理=自身._待处理[请求标识]
            if 待处理.请求['agentId']!=智能体.id:
                return {'accepted':False}
            if 'ok' not in 决议 or 决议['ok'] is not True:
                return {'accepted':False}
            try:
                数据=巡检工具.校验输出('客户端',待处理.请求['provider'],待处理.方法,决议['data'])
            except 动态cordis错误:
                return {'accepted':False}
            del 自身._待处理[请求标识]
            落定=待处理.落定
            校验结果={'ok':True,'data':数据}
        落定(校验结果)
        自身.所属上下文.广播('cordis/inspect-query-resolved',{'requestId':请求标识})
        return {'accepted':True}

    def 查询客户端(自身,提供方标识:str,方法名:str,输入:object,智能体:object,信号:object)->object:
        '向客户端广播查询并阻塞等到第一条合法回答'
        #清单里没有这个提供方就拒绝，有则先校验输入
        提供方=None
        if 自身._客户端清单 is not None:
            for 候选 in 自身._客户端清单:
                if 候选.标识==提供方标识:
                    提供方=候选
                    break
        if 提供方 is None:
            raise 动态cordis错误(f'客户端 Cordis 巡检提供方 "{提供方标识}" 未登记')
        方法=巡检工具.查找方法(提供方,方法名)
        巡检工具.校验输入('客户端',提供方标识,方法,输入)
        请求标识=f'inspect-{自身._下一请求}'
        自身._下一请求+=1
        请求={
            'requestId':请求标识,
            'agentId':智能体.id,
            'provider':提供方标识,
            'method':方法名,
        }
        if 输入 is not None:
            请求['input']=输入
        #登记待处理；合法响应经落定唤醒这次等待
        完成=threading.Event()
        决议盒=None
        def 落定(决议:object):
            '唤醒等待方'
            nonlocal 决议盒
            决议盒=决议
            完成.set()
        with 自身._锁:
            自身._待处理[请求标识]=待巡检查询(请求,方法,落定)
        #广播后阻塞到落定
        自身.所属上下文.广播('cordis/inspect-query',请求)
        完成.wait()
        决议=决议盒
        if 'ok' not in 决议 or 决议['ok'] is not True:
            raise 动态cordis错误(f'{提供方标识}.{方法名}: {决议["message"]}')
        return 决议['data']

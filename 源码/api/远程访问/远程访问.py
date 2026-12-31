'''按动作查策略表的访问控制。单树里唯一的对等端是本机所有者。

本文件的英文键 kind、reason、principal、action、resources 对应访问判定线协议，只出现在从原始与转字典。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from json import dumps as 编码
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '包名','规范json工具','同一资源','同一动作','远程访问插件',
    '访问资源','访问主体','访问请求','访问判定','策略条目',
]

包名='@deepseek-ai/dsh-api-remote-access'


@数据类(frozen=True)
class 访问资源:
    '一次访问判定里的资源。global 没有标识'
    种类:str
    标识:str|None=None

    @classmethod
    def 从原始(类,数据:object)->访问资源:
        '从线协议字典读出资源'
        if type(数据) is not dict:
            raise TypeError('访问资源必须是对象')
        标识=None
        if 'id' in 数据:
            标识=数据['id']
        return 类(数据['kind'],标识)

    def 转字典(自身)->dict:
        '写成线协议字典。没有标识时省略该键'
        结果={'kind':自身.种类}
        if 自身.标识 is not None:
            结果['id']=自身.标识
        return 结果


@数据类(frozen=True)
class 访问主体:
    '调用方主体。种类缺席按所有者处理'
    种类:str|None=None

    @classmethod
    def 从原始(类,数据:object)->访问主体:
        '从线协议字典读出主体'
        if type(数据) is not dict:
            raise TypeError('访问主体必须是对象')
        种类=None
        if 'kind' in 数据:
            种类=数据['kind']
        return 类(种类)


@数据类(frozen=True)
class 访问请求:
    '一次判定访问的请求'
    主体:访问主体
    动作:str
    资源:tuple
    参数:object=None

    @classmethod
    def 从原始(类,数据:object)->访问请求:
        '从线协议字典读出请求'
        if type(数据) is not dict:
            raise TypeError('访问请求必须是对象')
        资源列表=[]
        for 一项 in 数据['resources']:
            资源列表.append(访问资源.从原始(一项))
        参数=None
        if 'args' in 数据:
            参数=数据['args']
        return 类(访问主体.从原始(数据['principal']),数据['action'],tuple(资源列表),参数)


@数据类(frozen=True)
class 访问判定:
    '一次访问判定的结论'
    种类:str
    原因:str|None=None

    def 转字典(自身)->dict:
        '写成线协议字典。允许时不带原因'
        结果={'kind':自身.种类}
        if 自身.原因 is not None:
            结果['reason']=自身.原因
        return 结果


允许=访问判定('allow')
无允许=访问判定('deny','no-allow')#没有策略或没有绑定允许
策略失败=访问判定('deny','policy-failed')#策略抛错
求值允许=访问判定('allow')#求值内部的允许
求值失败=访问判定('failed')#求值内部的失败


class 策略条目:
    '策略表里的一条登记'
    def __init__(自身,种类:str,策略:object):
        '记下种类与策略对象'
        自身.种类=种类
        自身.策略=策略


class 规范json工具:
    '键序无关的 JSON 文本，用来比较主体'
    @staticmethod
    def 规范json(数据:object)->str:
        '键序无关的 JSON 文本，用来比较主体'
        if isinstance(数据,list):
            return '['+','.join(规范json工具.规范json(元素) for 元素 in 数据)+']'
        if isinstance(数据,dict):
            键列表=sorted(数据)
            return '{'+','.join(编码(键名)+':'+规范json工具.规范json(数据[键名]) for 键名 in 键列表)+'}'
        return 编码(数据)

def 同一资源(资源一:访问资源,资源二:访问资源)->bool:
    '种类相同且标识相同。global 没有标识'
    return 资源一.种类==资源二.种类 and 资源一.标识==资源二.标识

def 同一动作(动作一:object,动作二:object)->bool:
    '动作列表按顺序逐项相同'
    if len(动作一)!=len(动作二):
        return False
    for 下标,动作 in enumerate(动作一):
        if 动作!=动作二[下标]:
            return False
    return True

class 远程访问插件(服务):
    '策略登记表按动作或主体种类查询。同进程调用就是所有者'
    def __init__(自身,上下文:上下文):
        '以 remoteAccess 登记'
        super().__init__(上下文,'remoteAccess')
        自身.策略表={}
        自身.记过的策略=set()

    def 登记策略(自身,种类:str,策略:object)->可调用:
        '登记一条策略。键可以是动作名，也可以是非所有者主体种类。重复登记抛错。返回拆除器，拆除失败则返回，不抛'
        if 种类 in 自身.策略表:
            raise RuntimeError('remote access: principal kind '+编码(种类)+' already has a policy')
        条目=策略条目(种类,策略)
        def 安装()->可调用:
            '进入作用域时登记，离开时撤掉'
            自身.策略表[种类]=条目
            def 撤掉():
                '撤掉这一条'
                自身.策略表.pop(种类,None)
            return 撤掉
        拆除=自身.ctx.副作用(安装,'remoteAccess.registerPolicy('+编码(种类)+')')
        def 拆除器():
            '调用方拆除这一次登记。失败返回，不抛'
            try:
                拆除()
            except Exception:#纤程已经拆过
                return None
            return None
        return 拆除器

    def 判定访问(自身,请求:访问请求)->访问判定:
        '所有者直接允许。动作上挂了策略时按策略评估这一问'
        主体=请求.主体
        动作=请求.动作
        if 主体.种类 in (None,'owner'):
            return 允许
        条目=自身.策略表[动作] if 动作 in 自身.策略表 else None
        if 条目 is None:#动作上没有就改查主体种类
            条目=自身.策略表[主体.种类] if 主体.种类 in 自身.策略表 else None
        if 条目 is None:
            return 无允许
        绑定列表=自身._绑定于(条目,主体,动作)
        if 绑定列表 is None:
            return 策略失败
        for 资源 in 请求.资源:#每一项资源都要允许
            求值=自身._求值(条目,绑定列表,动作,资源,请求.参数)
            if 求值.种类=='allow':
                continue
            if 求值.种类=='failed':
                return 策略失败
            if 求值.原因 is not None:
                return 求值
            return 自身._说明(条目,请求)#没有拒绝原因时再问说明
        return 允许

    def 是否允许(自身,资源:访问资源|dict,动作:object=None)->bool:
        '单树里调用方就是所有者，动作上的限制不再拦本进程'
        return True

    def _绑定于(自身,条目:策略条目,主体:访问主体,用途:str)->object|None:
        '调用一次绑定。失败记一次日志并返回空'
        try:
            return 条目.策略.绑定(主体)
        except Exception as 错误:
            自身._报告(条目,'list bindings for '+用途,错误)
            return None

    def _求值(自身,条目:策略条目,绑定列表:object,动作:str,资源:访问资源,参数:object)->访问判定:
        '找资源匹配且角色列出该动作、条件允许的绑定'
        拒绝=None
        for 绑定 in 绑定列表:
            绑定资源=绑定['resource']
            if type(绑定资源) is not 访问资源:
                绑定资源=访问资源.从原始(绑定资源)
            if not 同一资源(绑定资源,资源) or 动作 not in 绑定['role']['actions']:
                continue
            条件=绑定['condition'] if 'condition' in 绑定 else None
            if 条件 is None:#没有条件就直接允许
                return 求值允许
            try:#条件抛错算策略失败
                条件请求={'action':动作,'resource':资源.转字典()}
                if 参数 is not None:#调用才有参数
                    条件请求['args']=参数
                判定=条件(条件请求)
            except Exception as 错误:
                自身._报告(条目,'evaluate a condition for '+动作,错误)
                return 求值失败
            if 判定['kind']=='allow':
                return 求值允许
            if 拒绝 is None:#只留第一个拒绝，后面的不再盖住
                原因=判定['reason'] if 'reason' in 判定 else None
                拒绝=访问判定(判定['kind'],原因)
        if 拒绝 is None:
            return 访问判定('refuse')
        return 拒绝

    def _说明(自身,条目:策略条目,请求:访问请求)->访问判定:
        '说明给出的原因，没有则 no-allow。说明抛错则 policy-failed'
        说明=getattr(条目.策略,'说明',None)
        原因=None
        try:
            if 说明 is not None:
                原因=说明(请求)
        except Exception as 错误:
            自身._报告(条目,'explain a refusal of '+请求.动作,错误)
            return 策略失败
        if 原因 is None:
            return 无允许
        return 访问判定('deny',原因)

    def _报告(自身,条目:策略条目,动作:str,错误:Exception):
        '每个策略只记一次失败'
        if 条目 in 自身.记过的策略:
            return
        自身.记过的策略.add(条目)
        自身.ctx.logger.warn('remote access: '+编码(条目.种类)+' 策略在执行 '+动作+' 时失败；此后该策略的失败不再记录')
        自身.ctx.logger.warn(错误)

default=远程访问插件#框架槽

'已挂上的插件若自带 TYPERT 清单，就登记进当前上下文的注册表'
from __future__ import annotations
lazy import json
lazy import sys
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator

if 仅类型检查:
    from ...依赖.cordis import 上下文

成员种类=set(('property','method','getter','setter','call','construct','index'))

class 加载器配置(BaseModel):
    '要额外扫描的包名。缺席表示不追加显式包，仍扫描已挂上的插件'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    包名列表:tuple[str,...]=Field((),alias='packages',description='额外扫描的包名，每项非空')

    @field_validator('包名列表')
    @classmethod
    def 核对包名(类,待验:tuple)->tuple:
        '空包名会在扫描时变成无意义的 sys.modules 查找，加载期就拒掉'
        for 名 in 待验:
            if len(名)==0:
                raise ValueError('packages 的每一项必须是非空字符串')
        return 待验

def 校验清单(包名:str,导出:object)->dict:
    '校验插件模块上的 TYPERT。包名必须与清单里的 package 一致，面必须是 host'
    if not isinstance(导出,dict):
        raise TypeError(f'类型化远程调用加载器：{包名} 的 TYPERT 不是对象')
    if 导出.get('package')!=包名:
        写成=json.dumps(导出.get('package'),ensure_ascii=False)
        raise ValueError(f'类型化远程调用加载器：{包名} 的 TYPERT 把 package 写成了 {写成}，清单必须属于导出它的包')
    if 导出.get('face')!='host':
        raise ValueError(f'类型化远程调用加载器：{包名} 的 TYPERT.face 不是 host')
    #每条模式都要有 name 和 create
    模式列表=导出.get('schemas')
    if not isinstance(模式列表,list):
        raise TypeError(f'类型化远程调用加载器：{包名} 的 TYPERT.schemas 必须是数组')
    for 一项 in 模式列表:
        if not isinstance(一项,dict):
            raise TypeError(f'类型化远程调用加载器：{包名} 的 TYPERT.schemas 里有非对象模式')
        清单校验工具.要求字符串(包名,一项,'name','schema')
        if not callable(一项.get('create')):
            raise TypeError(f'类型化远程调用加载器：{包名} 的 TYPERT 模式 "{一项.get("name")}" 没有 create 工厂')
    #服务、事件、对象都要带文档；事件的 mode 只能是字符串
    模型=清单校验工具.要求对象(包名,导出.get('model'),'TYPERT.model')
    服务列表=清单校验工具.要求数组(包名,模型.get('services'),'TYPERT.model.services')
    事件列表=清单校验工具.要求数组(包名,模型.get('events'),'TYPERT.model.events')
    对象列表=清单校验工具.要求数组(包名,模型.get('objects'),'TYPERT.model.objects')
    for 一项 in 服务列表:
        服务项=清单校验工具.要求对象(包名,一项,'service')
        清单校验工具.要求文档(包名,服务项,'service')
        清单校验工具.要求字符串(包名,服务项,'key','service')
        清单校验工具.要求字符串(包名,服务项,'exportName','service')
        清单校验工具.要求成员(包名,服务项.get('members'),f'service "{服务项.get("key")}"')
        清单校验工具.要求类型(包名,服务项.get('types'),f'service "{服务项.get("key")}"')
    for 一项 in 事件列表:
        事件项=清单校验工具.要求对象(包名,一项,'event')
        清单校验工具.要求文档(包名,事件项,'event')
        清单校验工具.要求字符串(包名,事件项,'name','event')
        清单校验工具.要求字符串(包名,事件项,'signature',f'event "{事件项.get("name")}"')
        if 'mode' in 事件项 and 事件项['mode'] is not None and not isinstance(事件项['mode'],str):
            raise TypeError(f'类型化远程调用加载器：{包名} 的事件 "{事件项.get("name")}" 的 mode 必须是字符串')
    for 一项 in 对象列表:
        对象项=清单校验工具.要求对象(包名,一项,'object')
        清单校验工具.要求文档(包名,对象项,'object')
        清单校验工具.要求字符串(包名,对象项,'name','object')
        清单校验工具.要求字符串(包名,对象项,'exportName','object')
        清单校验工具.要求成员(包名,对象项.get('members'),f'object "{对象项.get("name")}"')
        清单校验工具.要求类型(包名,对象项.get('types'),f'object "{对象项.get("name")}"')
    #调用清单按接收者再查一遍
    for 一项 in 清单校验工具.要求数组(包名,导出.get('invocations'),'TYPERT.invocations'):
        要求调用(包名,一项)
    return 导出

class 清单校验工具:
    'TYPERT 清单字段形态校验，以及插件条目名读取'
    @staticmethod
    def 要求对象(包名:str,值:object,主语:str)->dict:
        '要求值为对象。空对象仍然是对象'
        if not isinstance(值,dict):
            raise TypeError(f'类型化远程调用加载器：{包名} 的 {主语} 必须是对象')
        return 值

    @staticmethod
    def 要求数组(包名:str,值:object,主语:str)->list:
        '要求值为数组。空数组仍然是数组'
        if not isinstance(值,list):
            raise TypeError(f'类型化远程调用加载器：{包名} 的 {主语} 必须是数组')
        return 值

    @staticmethod
    def 要求字符串(包名:str,值:dict,键:str,主语:str):
        '要求字段为非空字符串'
        字段=值.get(键)
        if not isinstance(字段,str) or len(字段)==0:
            raise TypeError(f'类型化远程调用加载器：{包名} 的 {主语} 缺少或空着 {键}')

    @staticmethod
    def 要求文档(包名:str,值:dict,主语:str):
        '要求文档字段形态'
        清单校验工具.要求数组(包名,值.get('tags'),f'{主语}.tags')
        for 键 in ('description','summary','jsDoc'):
            if 键 in 值 and 值[键] is not None and not isinstance(值[键],str):
                raise TypeError(f'类型化远程调用加载器：{包名} 的 {主语}.{键} 必须是字符串')

    @staticmethod
    def 要求成员(包名:str,值:object,主语:str):
        '要求成员列表形态'
        for 一项 in 清单校验工具.要求数组(包名,值,f'{主语}.members'):
            成员=清单校验工具.要求对象(包名,一项,f'{主语} member')
            清单校验工具.要求字符串(包名,成员,'name',f'{主语} member')
            清单校验工具.要求字符串(包名,成员,'signature',f'{主语} member')
            if 成员.get('kind') not in 成员种类:
                raise TypeError(f'类型化远程调用加载器：{包名} 的 {主语} 成员 "{成员.get("name")}" 的 kind 无效')

    @staticmethod
    def 要求类型(包名:str,值:object,主语:str):
        '要求类型列表形态'
        for 一项 in 清单校验工具.要求数组(包名,值,f'{主语}.types'):
            类型项=清单校验工具.要求对象(包名,一项,f'{主语} type')
            清单校验工具.要求字符串(包名,类型项,'name',f'{主语} type')
            清单校验工具.要求字符串(包名,类型项,'declaration',f'{主语} type')

    @staticmethod
    def 要求严格编解码(包名:str,值:object,主语:str):
        '要求严格编解码形态'
        编解码=清单校验工具.要求对象(包名,值,主语)
        if 编解码.get('mode')!='strict':
            raise TypeError(f'类型化远程调用加载器：{包名} 的 {主语} 必须使用严格编解码')
        清单校验工具.要求字符串(包名,编解码,'typeSymbol',主语)
        for 方法名 in ('decode','encode'):
            if 方法名 in 编解码 and 编解码[方法名] is not None and not callable(编解码[方法名]):
                raise TypeError(f'类型化远程调用加载器：{包名} 的 {主语} 的 {方法名} 必须是函数')
        if not callable(编解码.get('create')):
            raise TypeError(f'类型化远程调用加载器：{包名} 的 {主语} 没有 create 工厂')

    @staticmethod
    def 条目名属于(条目:object)->str|None:
        '插件配置上的 name。缺键与显式 None 都视为没有名字'
        选项=条目.选项
        if not isinstance(选项,dict) or 'name' not in 选项:
            return None
        return 选项['name']


def 要求调用(包名:str,值:object):
    '要求调用清单形态'
    #四个名字必须非空；接收者只能是 direct 或 context
    调用=清单校验工具.要求对象(包名,值,'invocation')
    for 键 in ('id','service','namespace','method'):
        清单校验工具.要求字符串(包名,调用,键,'invocation')
    标识=调用.get('id')
    接收者=清单校验工具.要求对象(包名,调用.get('invocation'),f'invocation "{标识}" receiver')
    if 接收者.get('kind')=='context':
        清单校验工具.要求字符串(包名,接收者,'context',f'invocation "{标识}" Context receiver')
        清单校验工具.要求字符串(包名,接收者,'wire',f'invocation "{标识}" Context receiver')
        清单校验工具.要求严格编解码(包名,接收者.get('codec'),f'invocation "{标识}" Context codec')
    elif 接收者.get('kind')!='direct':
        raise TypeError(f'类型化远程调用加载器：{包名} 的调用 "{标识}" 的接收者 kind 必须是 direct 或 context')
    #线路不能重复；lookup 要有键，json 不能再带 lookup
    线路集合=set()
    参数映射={}
    查找计数=0
    for 一项 in 清单校验工具.要求数组(包名,调用.get('parameters'),f'invocation "{标识}" parameters'):
        参数=清单校验工具.要求对象(包名,一项,f'invocation "{标识}" parameter')
        清单校验工具.要求字符串(包名,参数,'name',f'invocation "{标识}" parameter')
        清单校验工具.要求字符串(包名,参数,'wire',f'invocation "{标识}" parameter')
        线路=参数.get('wire')
        if 线路 in 线路集合:
            raise ValueError(f'类型化远程调用加载器：{包名} 的调用 "{标识}" 重复了线路字段 "{线路}"')
        线路集合.add(线路)
        if 参数.get('source')=='lookup':
            查找计数+=1
            清单校验工具.要求字符串(包名,参数,'lookup',f'invocation "{标识}" lookup parameter')
        elif 参数.get('source')=='json':
            if 参数.get('lookup') is not None:
                raise ValueError(f'类型化远程调用加载器：{包名} 的调用 "{标识}" 的 JSON 参数声明了 lookup')
        else:
            raise TypeError(f'类型化远程调用加载器：{包名} 的调用 "{标识}" 的参数 source 必须是 json 或 lookup')
        参数映射[线路]=参数
        清单校验工具.要求严格编解码(包名,参数.get('codec'),f'invocation "{标识}" parameter codec')
    #取消、作用域和 Context 线路，再加上结果编解码与源码位置
    if 'cancellation' in 调用 and 调用['cancellation'] is not None:
        取消=清单校验工具.要求对象(包名,调用['cancellation'],f'invocation "{标识}" cancellation')
        if 取消.get('parameter')!='signal':
            raise ValueError(f'类型化远程调用加载器：{包名} 的调用 "{标识}" 的取消参数必须是 signal')
    if 'scope' in 调用 and 调用['scope'] is not None:
        if 接收者.get('kind')!='direct':
            raise ValueError(f'类型化远程调用加载器：{包名} 的调用 "{标识}" 的 Context 接收者不能再声明直接作用域投影')
        作用域=清单校验工具.要求对象(包名,调用['scope'],f'invocation "{标识}" scope')
        清单校验工具.要求字符串(包名,作用域,'context',f'invocation "{标识}" scope')
        清单校验工具.要求字符串(包名,作用域,'wire',f'invocation "{标识}" scope')
        参数=参数映射.get(作用域.get('wire'))
        if 查找计数!=1 or 参数 is None or 参数.get('source')!='lookup' or 参数.get('lookup')!=作用域.get('context'):
            raise ValueError(f'类型化远程调用加载器：{包名} 的调用 "{标识}" 的作用域线路 "{作用域.get("wire")}" 必须选中它唯一的 lookup 参数')
    if 接收者.get('kind')=='context' and 接收者.get('wire') in 线路集合:
        raise ValueError(f'类型化远程调用加载器：{包名} 的调用 "{标识}" 重复了 Context 线路字段 "{接收者.get("wire")}"')
    清单校验工具.要求严格编解码(包名,调用.get('result'),f'invocation "{标识}" result codec')
    if 'sourceLocation' in 调用 and 调用['sourceLocation'] is not None:
        位置=清单校验工具.要求对象(包名,调用['sourceLocation'],f'invocation "{标识}" sourceLocation')
        清单校验工具.要求字符串(包名,位置,'file',f'invocation "{标识}" sourceLocation')
        for 键 in ('line','column'):
            数字=位置.get(键)
            if not isinstance(数字,int) or isinstance(数字,bool) or 数字<1:
                raise TypeError(f'类型化远程调用加载器：{包名} 的调用 "{标识}" 的 sourceLocation.{键} 必须是正整数')

def 插件模块(加载器:object,条目名:str)->object:
    '已挂上的同名插件，其回调所在模块。还没挂上则没有'
    if 加载器 is None:
        return None
    for 条目 in 加载器.列出插件配置():
        if 清单校验工具.条目名属于(条目)!=条目名 or 条目.纤程 is None or 条目.纤程.运行时 is None:
            continue
        模块名=条目.纤程.运行时.回调.__module__
        if 模块名 in sys.modules:
            return sys.modules[模块名]
    return None

def 清单包名(模块:object,条目名:str)->str:
    '模块上的包名优先。没有则用插件配置名，供清单核对 package'
    包名=getattr(模块,'包名',None)
    if isinstance(包名,str) and len(包名)>0:
        return 包名
    return 条目名

class 类型化远程调用加载器插件:
    '扫描已挂上的插件模块。卸载时停收新条目，登记随插件寿命撤销'
    依赖=['typert','加载器']
    Config=加载器配置

    def __init__(自身,上下文:上下文,配置值:加载器配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #活动关掉之后不再收下新的脏名字
        上下文=自身.上下文
        配置中的包=set(自身.配置值.包名列表)
        登记中的包={}
        进行中=set()
        负缓存=set()
        清单缓存={}
        脏名=set()
        正在冲刷=False
        活动=True

        def 登记寿命()->可调用:
            '卸载时停止接收新的脏条目'
            def 停用():
                nonlocal 活动
                活动=False
                脏名.clear()
            return 停用

        def 取模块(条目名:str)->object:
            '先找已挂上的插件，再找已经导入的同名模块'
            模块=插件模块(上下文.获取服务('加载器',False),条目名)
            if 模块 is not None:
                return 模块
            return sys.modules.get(条目名)

        def 读取清单(条目名:str)->dict|None:
            '没有 TYPERT 的包跳过。显式配置却没有清单则报错。失败按包缓存'
            if 条目名 in 负缓存:
                return None
            if 条目名 in 清单缓存:
                缓存=清单缓存[条目名]
                if isinstance(缓存,Exception):
                    raise 缓存
                return 缓存
            模块=取模块(条目名)
            if 模块 is None or not hasattr(模块,'TYPERT'):
                if 条目名 in 配置中的包:
                    raise RuntimeError(f'类型化远程调用加载器：配置里的包 "{条目名}" 没有 TYPERT 清单')
                负缓存.add(条目名)
                return None
            try:
                结果=校验清单(清单包名(模块,条目名),模块.TYPERT)
            except Exception as 错误:
                清单缓存[条目名]=错误
                raise
            清单缓存[条目名]=结果
            return 结果

        def 合格(条目名:str)->bool:
            '显式配置的包始终合格。其余要有未禁用且已挂上纤程的同名条目'
            if 条目名 in 配置中的包:
                return True
            加载器=上下文.获取服务('加载器',False)
            if 加载器 is None:
                return False
            for 条目 in 加载器.列出插件配置():
                if 清单校验工具.条目名属于(条目)==条目名 and 条目.纤程 is not None and not 条目.已禁用:
                    return True
            return False

        def 处理一项(条目名:str):
            '对单个条目做一次调和'
            if not 合格(条目名):
                释放=登记中的包.pop(条目名,None)
                if 释放 is not None:
                    释放()
                return
            if 条目名 in 登记中的包 or 条目名 in 进行中:
                return
            进行中.add(条目名)
            try:
                清单=读取清单(条目名)
                if 清单 is None or not 活动 or not 合格(条目名) or 条目名 in 登记中的包:
                    return
                登记中的包[条目名]=上下文.typert.登记(清单)
            finally:
                进行中.discard(条目名)

        def 冲刷(出错回调:可调用):
            '把脏名字冲掉。冲刷过程中新脏的名字留到下一轮'
            nonlocal 正在冲刷
            if 正在冲刷:
                return
            正在冲刷=True
            try:
                while len(脏名)>0:
                    快照=list(脏名)
                    for 条目名 in 快照:
                        脏名.discard(条目名)
                    for 条目名 in 快照:
                        try:
                            处理一项(条目名)
                        except Exception as 错误:
                            出错回调(错误)
            finally:
                正在冲刷=False

        def 插件事件(纤程:object):
            '纤程挂上插件配置后，把条目名标脏并马上调和'
            条目=纤程.插件配置
            if 条目 is None:
                return
            条目名=清单校验工具.条目名属于(条目)
            if 条目名 is None:
                return
            脏名.add(条目名)
            if 正在冲刷 or not 活动:
                return
            冲刷(上下文.日志.错误)

        #挂上寿命和插件事件，再把配置包与已挂插件冲刷一次
        上下文.副作用(登记寿命,'类型化远程调用加载器寿命')
        上下文.监听('internal/plugin',插件事件)
        for 包名 in 自身.配置值.包名列表:
            脏名.add(包名)
        加载器=上下文.获取服务('加载器',False)
        if 加载器 is not None:
            for 条目 in 加载器.列出插件配置():
                条目名=清单校验工具.条目名属于(条目)
                if 条目名 is not None:
                    脏名.add(条目名)
        失败=[]
        冲刷(失败.append)
        if len(失败)>0:
            文本='\n'.join(f'  - {一项}' for 一项 in 失败)
            raise RuntimeError(f'类型化远程调用加载器：{len(失败)} 个贡献者登记失败:\n{文本}')

__all__=['校验清单','类型化远程调用加载器插件','加载器配置']
default=类型化远程调用加载器插件

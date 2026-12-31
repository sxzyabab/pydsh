'与提供方无关的逻辑会话与事件文本纯谓词'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re
lazy from ....基础设施.通用工具 import 是否有限数
lazy from ....工具.值 import 解析数据类,字段,任意json
lazy from ..异常 import 会话查询过滤非法
if 仅类型检查:
    from ..读取.语料库 import 语料记录
    from ..读取.文档 import 搜索文档
空白切分=re.compile(r'\s+',re.ASCII)
可用性取值=('live','persisted')
面位置取值=('current','shadowed','log-only')


################################ 区间 ################################
@解析数据类(错误=会话查询过滤非法)
class 闭区间:
    '过滤器用的闭区间。缺哪端就是不限哪端'
    下界:任意json|None=字段(键名='from',默认值=None)
    上界:任意json|None=字段(键名='to',默认值=None)

    def __post_init__(自身):
        '端点必须是有限数，下界不得大于上界'
        if 自身.下界 is not None and not 是否有限数(自身.下界):
            raise 会话查询过滤非法('from 必须是有限数')
        if 自身.上界 is not None and not 是否有限数(自身.上界):
            raise 会话查询过滤非法('to 必须是有限数')
        if 自身.下界 is not None and 自身.上界 is not None and 自身.下界>自身.上界:
            raise 会话查询过滤非法('from 必须小于或等于 to')

    @classmethod
    def 从原始(类,名:str,区间:dict)->闭区间:
        '校验一段区间过滤器；端点必须是有限数，下界不得大于上界'
        下界=区间['from'] if 'from' in 区间 else None
        上界=区间['to'] if 'to' in 区间 else None
        if 下界 is not None and not 是否有限数(下界):
            raise 查询过滤.非法区间(名,'from 必须是有限数')
        if 上界 is not None and not 是否有限数(上界):
            raise 查询过滤.非法区间(名,'to 必须是有限数')
        if 下界 is not None and 上界 is not None and 下界>上界:
            raise 查询过滤.非法区间(名,'from 必须小于或等于 to')
        return 类.解析({'from':下界,'to':上界})

    def 落在内(自身,待验值:object)->bool:
        '值是否落在闭区间内'
        if 自身.下界 is not None and 待验值<自身.下界:
            return False
        if 自身.上界 is not None and 待验值>自身.上界:
            return False
        return True


################################ 会话过滤子句 ################################
class 会话子句:
    '一条逻辑会话过滤子句。变体按 kind 区分，未知种类大声失败'

    @classmethod
    def 从原始(类,子句:dict)->会话子句:
        '把一条过滤器字典收成对应变体；值不合法即拒绝'
        种类=子句['kind'] if 'kind' in 子句 else None
        if 种类=='id':
            return 标识子句.解析({'kind':'id','values':子句['values']})
        if 种类=='cwd':
            return 目录子句.解析({'kind':'cwd','values':子句['values']})
        if 种类=='created-at':
            范围=闭区间.从原始('created-at',子句)
            return 创建时间子句.解析({'kind':'created-at','from':范围.下界,'to':范围.上界})
        if 种类=='parent':
            return 父会话子句.解析({'kind':'parent','values':子句['values']})
        if 种类=='availability':
            return 可用性子句.解析({'kind':'availability','values':子句['values']})
        return 查询过滤.未知过滤器(子句)


@解析数据类(错误=会话查询过滤非法)
class 标识子句(会话子句):
    '会话 id 落在给定列表里'
    标识列表:tuple[str,...]=字段(键名='values')
    种类:str=字段(键名='kind',固定为='id')

    def 命中(自身,记录:语料记录)->bool:
        '记录头的 id 在列表里'
        return 记录.会话头['id'] in 自身.标识列表


@解析数据类(错误=会话查询过滤非法)
class 目录子句(会话子句):
    '会话的工作目录落在给定列表里，列表可含 null'
    目录列表:tuple[str|None,...]=字段(键名='values')
    种类:str=字段(键名='kind',固定为='cwd')

    def 命中(自身,记录:语料记录)->bool:
        '头里没有 cwd 时按 null 比'
        会话头=记录.会话头
        目录=会话头['cwd'] if 'cwd' in 会话头 else None
        return 目录 in 自身.目录列表


@解析数据类(错误=会话查询过滤非法)
class 创建时间子句(会话子句):
    '会话创建时刻落在闭区间里'
    下界:任意json|None=字段(键名='from',默认值=None)
    上界:任意json|None=字段(键名='to',默认值=None)
    种类:str=字段(键名='kind',固定为='created-at')

    def __post_init__(自身):
        '端点必须是有限数，下界不得大于上界'
        闭区间(自身.下界,自身.上界)

    @property
    def 区间(自身)->闭区间:
        '把平铺端点收成闭区间'
        return 闭区间(自身.下界,自身.上界)

    def 命中(自身,记录:语料记录)->bool:
        '比较头的创建时刻'
        return 自身.区间.落在内(记录.会话头['createdAt'])


@解析数据类(错误=会话查询过滤非法)
class 父会话子句(会话子句):
    '会话的父标识落在给定列表里，列表可含 null'
    父标识列表:tuple[str|None,...]=字段(键名='values')
    种类:str=字段(键名='kind',固定为='parent')

    def 命中(自身,记录:语料记录)->bool:
        '头里没有 parentSession 时按 null 比'
        会话头=记录.会话头
        父会话=会话头['parentSession'] if 'parentSession' in 会话头 else None
        return 父会话 in 自身.父标识列表


@解析数据类(错误=会话查询过滤非法)
class 可用性子句(会话子句):
    '会话此刻是否活着或已持久，命中任一取值即通过'
    可用性列表:tuple[str,...]=字段(键名='values')
    种类:str=字段(键名='kind',固定为='availability')

    def __post_init__(自身):
        '取值必须落在可用性表'
        查询过滤.校验允许值('availability',自身.可用性列表,可用性取值)

    def 命中(自身,记录:语料记录)->bool:
        '逐项比对当前可用性'
        for 可用性 in 自身.可用性列表:
            if 可用性=='live' and 记录.是否活会话:
                return True
            if 可用性=='persisted' and 记录.已持久:
                return True
        return False


################################ 事件过滤子句 ################################
class 事件子句:
    '一条事件过滤子句。变体按 kind 区分，未知种类大声失败'

    @classmethod
    def 从原始(类,子句:dict)->事件子句:
        '把一条过滤器字典收成对应变体；值不合法即拒绝'
        种类=子句['kind'] if 'kind' in 子句 else None
        if 种类=='seq':
            范围=闭区间.从原始('seq',子句)
            return 序号子句.解析({'kind':'seq','from':范围.下界,'to':范围.上界})
        if 种类=='time':
            范围=闭区间.从原始('time',子句)
            return 事件时间子句.解析({'kind':'time','from':范围.下界,'to':范围.上界})
        if 种类=='type':
            return 类型子句.解析({'kind':'type','values':子句['values']})
        if 种类=='surface':
            return 表面子句.解析({'kind':'surface','values':子句['values']})
        if 种类=='text':
            文本值=子句['text']
            if not isinstance(文本值,str):
                raise 查询过滤.非法过滤('文本过滤器的 text 必须是字符串')
            return 文本子句.解析({'kind':'text','text':文本值})
        return 查询过滤.未知过滤器(子句)


@解析数据类(错误=会话查询过滤非法)
class 序号子句(事件子句):
    '事件序号落在闭区间里'
    下界:任意json|None=字段(键名='from',默认值=None)
    上界:任意json|None=字段(键名='to',默认值=None)
    种类:str=字段(键名='kind',固定为='seq')

    def __post_init__(自身):
        '端点必须是有限数，下界不得大于上界'
        闭区间(自身.下界,自身.上界)

    @property
    def 区间(自身)->闭区间:
        '把平铺端点收成闭区间'
        return 闭区间(自身.下界,自身.上界)

    def 命中(自身,文档:搜索文档)->bool:
        '比较文档序号'
        return 自身.区间.落在内(文档.序号)


@解析数据类(错误=会话查询过滤非法)
class 事件时间子句(事件子句):
    '事件时刻落在闭区间里'
    下界:任意json|None=字段(键名='from',默认值=None)
    上界:任意json|None=字段(键名='to',默认值=None)
    种类:str=字段(键名='kind',固定为='time')

    def __post_init__(自身):
        '端点必须是有限数，下界不得大于上界'
        闭区间(自身.下界,自身.上界)

    @property
    def 区间(自身)->闭区间:
        '把平铺端点收成闭区间'
        return 闭区间(自身.下界,自身.上界)

    def 命中(自身,文档:搜索文档)->bool:
        '比较文档时间'
        return 自身.区间.落在内(文档.时间)


@解析数据类(错误=会话查询过滤非法)
class 类型子句(事件子句):
    '事件类型落在给定列表里'
    类型列表:tuple[str,...]=字段(键名='values')
    种类:str=字段(键名='kind',固定为='type')

    def 命中(自身,文档:搜索文档)->bool:
        '文档类型在列表里'
        return 文档.类型 in 自身.类型列表


@解析数据类(错误=会话查询过滤非法)
class 表面子句(事件子句):
    '事件在折叠面上的位置落在给定列表里'
    面位置列表:tuple[str,...]=字段(键名='values')
    种类:str=字段(键名='kind',固定为='surface')

    def __post_init__(自身):
        '位置必须落在面位置表'
        查询过滤.校验允许值('surface',自身.面位置列表,面位置取值)

    def 命中(自身,文档:搜索文档)->bool:
        '文档表面在列表里'
        return 文档.表面 in 自身.面位置列表


@解析数据类(错误=会话查询过滤非法)
class 文本子句(事件子句):
    '语义文本按字面、大小写不敏感、空白灵活匹配。模式在收成变体时就编译一次'
    文本:str=字段(键名='text')
    种类:str=字段(键名='kind',固定为='text')
    模式=None

    def __post_init__(自身):
        '收成变体时编译一次匹配模式'
        object.__setattr__(自身,'模式',查询过滤.编译文本(自身.文本))

    def 命中(自身,文档:搜索文档)->bool:
        '语义文本里能搜到就是命中'
        return 自身.模式.search(文档.文本) is not None


################################ 过滤器 ################################
class 查询过滤:
    '会话与事件过滤器的校验、物化与套用'

    @staticmethod
    def 物化会话过滤器(过滤器列表:list)->list:
        '在跨过异步边界之前复制并校验逻辑会话过滤器'
        查询过滤.校验数组(过滤器列表)
        return [会话子句.从原始(子句) for 子句 in 过滤器列表]

    @staticmethod
    def 物化事件过滤器(过滤器列表:list)->list:
        '在跨过异步边界之前复制并校验事件过滤器'
        查询过滤.校验数组(过滤器列表)
        return [事件子句.从原始(子句) for 子句 in 过滤器列表]

    @staticmethod
    def 过滤会话(记录列表:list,过滤器列表:list|None=None)->list:
        '套用与运算的逻辑会话过滤器，并保持输入顺序'
        谓词列表=[] if 过滤器列表 is None else 过滤器列表
        结果=[]
        for 记录 in 记录列表:
            if all(谓词.命中(记录) for 谓词 in 谓词列表):
                结果.append(记录)
        return 结果

    @staticmethod
    def 过滤事件文档(文档列表:list,过滤器列表:list|None=None)->list:
        '对语义文档套用与运算的事件过滤器'
        谓词列表=[] if 过滤器列表 is None else 过滤器列表
        结果=[]
        for 文档 in 文档列表:
            if all(谓词.命中(文档) for 谓词 in 谓词列表):
                结果.append(文档)
        return 结果

    @staticmethod
    def 编译文本(文本:str)->object:
        '编译字面、大小写不敏感、空白灵活的语义文本匹配'
        修剪=文本.strip()
        if len(修剪)==0:
            raise 会话查询过滤非法('会话文本过滤器必须包含非空白文本')
        片段=[re.escape(段) for 段 in 空白切分.split(修剪)]
        模式='\\s+'.join(片段)#词与词之间仍按空白匹配
        return re.compile(模式,re.IGNORECASE|re.ASCII)

    @staticmethod
    def 校验数组(待验值:object):
        '过滤器必须是数组'
        if not isinstance(待验值,list):
            raise 查询过滤.非法过滤('filters 必须是数组')

    @staticmethod
    def 校验允许值(名:str,候选列表:tuple|list,允许:tuple):
        '断言过滤器值落在允许表'
        for 过滤值 in 候选列表:
            if 过滤值 not in 允许:
                raise 会话查询过滤非法('会话 '+名+' 过滤器含有未知值「'+str(过滤值)+'」')

    @staticmethod
    def 未知过滤器(子句:dict):
        '未知过滤器种类大声失败'
        种类=子句['kind'] if 'kind' in 子句 else None
        展示='"'+种类+'"' if isinstance(种类,str) else '（缺失）'
        raise 查询过滤.非法过滤('未知的过滤器种类 '+展示)

    @staticmethod
    def 非法区间(名:str,细节:str)->会话查询过滤非法:
        '包装区间错误'
        return 查询过滤.非法过滤(名+' filter '+细节)

    @staticmethod
    def 非法过滤(细节:str)->会话查询过滤非法:
        '包装过滤错误'
        return 会话查询过滤非法('session '+细节)

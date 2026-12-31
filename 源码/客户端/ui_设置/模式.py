'同步的模式内省，以及设置草稿的不可变路径编辑。模式节点与草稿都是外部 JSON，进出都不包装'
from __future__ import annotations
lazy import copy
lazy import json
lazy import re
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from .异常 import 界面设置错误工具,界面设置错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['设置模式服务']

列表下标文本=re.compile(r'[0-9]+')#下一段是不是列表下标。JS 的 \d 只吃 ASCII，这里写死数字区间


class 设置模式服务(服务):
    '设置自有的同步模式与不可变路径操作'
    def __init__(自身,上下文:上下文):
        '服务名 settingsSchema'
        super().__init__(上下文,'settingsSchema')

    ################################ 模式水合与校验 ################################

    def 再水合(自身,序列化:object)->object:
        '把 JSON Schema 的 $defs 与 $ref 展开成自含节点。节点是外部 JSON，进出都不包装'
        if not isinstance(序列化,dict):
            return 序列化
        定义=序列化.get('$defs')
        if not isinstance(定义,dict):
            定义={}
        缓存={}

        def 展开(节点:object,在途:tuple)->object:
            '按 $ref 取定义并递归展开。环引用原样留下，避免无限递归'
            if not isinstance(节点,dict):
                return 节点
            引用=节点.get('$ref')
            if isinstance(引用,str):
                名=引用.rsplit('/',1)[-1]
                if 名 in 在途:
                    return 节点
                if 名 in 缓存:
                    return 缓存[名]
                目标=定义.get(名)
                if not isinstance(目标,dict):
                    return 节点
                展开后=展开(目标,在途+(名,))
                缓存[名]=展开后
                return 展开后
            结果=dict(节点)
            属性表=结果.get('properties')
            if isinstance(属性表,dict):
                结果['properties']={名:展开(子,在途) for 名,子 in 属性表.items()}
            for 键 in ('items','additionalProperties','not'):
                子=结果.get(键)
                if isinstance(子,dict):
                    结果[键]=展开(子,在途)
            for 键 in ('oneOf','anyOf','allOf','prefixItems'):
                表=结果.get(键)
                if isinstance(表,list):
                    结果[键]=[展开(子,在途) for 子 in 表]
            return 结果

        return 展开(序列化,())

    def 校验(自身,模式:object,草稿:object)->str|None:
        '通过返回 None，失败返回一条消息。模式节点是外部 JSON，异常一律不外抛'
        try:
            if callable(模式) and isinstance(模式,dict) is False:
                模式(草稿)
            else:
                自身._解析(模式,草稿,None)
            return None
        except Exception as 错误:#模式可能来自外部，失败种类收不窄
            return str(错误)

    ################################ 路径 ################################

    def 路径节点(自身,根节点:object,路径:list)->object|None:
        '沿 properties 与 items 走到路径。缺席返回 None'
        节点=根节点
        for 键 in 路径:
            if not isinstance(节点,dict):
                return None
            属性=节点.get('properties')
            if isinstance(属性,dict) and 键 in 属性:
                节点=属性[键]
                continue
            附加=节点.get('additionalProperties')
            if isinstance(附加,dict):
                节点=附加
                continue
            元素=节点.get('items')
            if isinstance(元素,dict):
                节点=元素
                continue
            return None
        return 节点

    def 取路径(自身,取值:object,路径:list)->object|None:
        '按键或下标取值。缺席返回 None'
        当前=取值
        for 键 in 路径:
            if isinstance(当前,list):
                下标=自身._列表下标(键)
                if 下标 is None or 下标<0 or 下标>=len(当前):
                    当前=None
                else:
                    当前=当前[下标]
                continue
            if not isinstance(当前,dict):
                return None
            if 键 not in 当前:
                当前=None
            else:
                当前=当前[键]
        return 当前

    def 有路径(自身,取值:object,路径:list)->bool:
        '叶键是否存在，与取值无关'
        if len(路径)==0:
            return 取值 is not None
        父=自身.取路径(取值,路径[:-1])
        键=路径[len(路径)-1]
        if isinstance(父,list):
            下标=自身._列表下标(键)
            return 下标 is not None and 下标<len(父)
        if not isinstance(父,dict):
            return False
        return 键 in 父

    def 设路径(自身,根节点:object,路径:list,取值:object)->object:
        '不可变写入，并补齐缺席的容器。空路径抛出'
        if len(路径)==0:
            raise 界面设置错误('设置路径不能是空路径')
        结果,父,叶=自身._克隆脊(根节点,路径)
        if isinstance(父,list):
            自身._写下标(父,叶,取值)
        else:
            父[叶]=取值
        return 结果

    def 删路径(自身,根节点:object,路径:list)->object:
        '不可变删除。路径不存在时返回原来的根节点。空路径抛出'
        if len(路径)==0:
            raise 界面设置错误('删除路径不能是空路径')
        if 自身.有路径(根节点,路径) is False:
            return 根节点
        结果,父,叶=自身._克隆脊(根节点,路径)
        if isinstance(父,list):
            del 父[自身._折下标(叶)]
        else:
            del 父[叶]
        return 结果

    ################################ 路径实现 ################################

    def _列表下标(自身,键:object)->int|None:
        '路径段折成列表下标。布尔不算，十进制文本与整数浮点算，其余没有下标'
        if isinstance(键,bool):
            return None
        if isinstance(键,int):
            return 键
        if isinstance(键,float):
            return int(键) if 键.is_integer() else None
        if isinstance(键,str) is False:
            return None
        try:
            数=float(键)
        except ValueError:
            return None
        return int(数) if 数.is_integer() else None

    def _折下标(自身,键:object)->int:
        '路径段必须是整数下标。折不出来就抛，不把坏路径当第 0 项'
        下标=自身._列表下标(键)
        if 下标 is None:
            raise 界面设置错误(f'列表路径段 "{键}" 不是整数下标')
        return 下标

    def _写下标(自身,容器:list,键:object,值:object):
        '按下标写入。长度不够时补到该下标'
        下标=自身._折下标(键)
        while len(容器)<=下标:
            容器.append(None)
        容器[下标]=值

    def _克隆脊(自身,根:object,路径:list)->tuple:
        '沿路径浅拷到叶的父级，返回新根、父容器和叶键'
        结果=dict(根)
        目标=结果
        序号=0
        停=len(路径)-1
        #停在叶的父级。下一段是数字时，缺席的容器建成列表
        while 序号<停:
            键=路径[序号]
            下一键=路径[序号+1]
            if isinstance(目标,list):
                旧下标=自身._折下标(键)
                if 旧下标<len(目标):
                    旧=目标[旧下标]
                else:
                    旧=None
            else:
                if 键 in 目标:
                    旧=目标[键]
                else:
                    旧=None
            if isinstance(旧,list):
                子=list(旧)
            elif isinstance(旧,dict):
                子=dict(旧)
            elif isinstance(下一键,str) and 列表下标文本.fullmatch(下一键) is not None:
                子=[]
            else:
                子={}
            if isinstance(目标,list):
                自身._写下标(目标,键,子)
            else:
                目标[键]=子
            目标=子
            序号+=1
        return 结果,目标,路径[len(路径)-1]

    ################################ 节点解析 ################################

    def _解析(自身,节点:object,数据:object,路径:list|None)->object:
        '按 JSON Schema 节点校验一份草稿。失败抛带路径前缀的异常，注解键不参与判定'
        if not isinstance(节点,dict):
            return 数据
        类型列=自身._类型列(节点)
        #空值先看是否允许 null，再套 default 注解
        if 数据 is None:
            if 'null' in 类型列:
                return None
            if 'default' in 节点 and 节点['default'] is not None:
                数据=copy.deepcopy(节点['default'])
            elif len(类型列)==0:
                return None
            else:
                界面设置错误工具.抛校验失败('缺少必填值',路径)
        #枚举、常量与联合先判，它们不受 type 影响
        if 'const' in 节点 and 自身._深相等(数据,节点['const']) is not True:
            界面设置错误工具.抛校验失败('期望 '+自身._转写(节点['const'])+'，实际是 '+自身._转写(数据),路径)
        允许=节点.get('enum')
        if isinstance(允许,list) and not any(自身._深相等(数据,项) for 项 in 允许):
            界面设置错误工具.抛校验失败('期望是 '+json.dumps(允许,ensure_ascii=False)+' 之一，实际是 '+自身._转写(数据),路径)
        分支表=节点.get('oneOf') or 节点.get('anyOf')
        if isinstance(分支表,list) and len(分支表)>0:
            return 自身._走联合(分支表,数据,路径)
        全部=节点.get('allOf')
        if isinstance(全部,list) and len(全部)>0:
            return 自身._走相交(全部,数据,路径)
        #没有 type 的节点只做上面的判定
        if len(类型列)==0:
            return 数据
        实际=自身._数据类别(数据)
        if 实际 not in 类型列:
            界面设置错误工具.抛校验失败('期望 '+('/'.join(类型列))+'，实际是 '+自身._转写(数据),路径)
        if 实际=='string':
            return 自身._走字符串(节点,数据,路径)
        if 实际 in ('number','integer'):
            return 自身._走数字(节点,数据,路径,实际)
        if 实际=='array':
            return 自身._走数组(节点,数据,路径)
        if 实际=='object':
            return 自身._走对象(节点,数据,路径)
        return 数据

    @staticmethod
    def _类型列(节点:dict)->list:
        'JSON Schema 的 type 可以是单个字符串或字符串数组'
        类型=节点.get('type')
        if isinstance(类型,str):
            return [类型]
        if isinstance(类型,list):
            return [项 for 项 in 类型 if isinstance(项,str)]
        return []

    @staticmethod
    def _数据类别(数据:object)->str:
        '草稿值对应的 JSON Schema 类型名。布尔不算数字'
        if 数据 is None:
            return 'null'
        if isinstance(数据,bool):
            return 'boolean'
        if isinstance(数据,str):
            return 'string'
        if isinstance(数据,int):
            return 'integer'
        if isinstance(数据,float):
            return 'number'
        if isinstance(数据,list):
            return 'array'
        if isinstance(数据,dict):
            return 'object'
        return type(数据).__name__

    def _走字符串(自身,节点:dict,数据:str,路径:list|None)->str:
        '长度与正则约束'
        下限=节点.get('minLength')
        if isinstance(下限,int) and len(数据)<下限:
            界面设置错误工具.抛校验失败('期望字符串长度不少于 '+str(下限)+'，实际是 '+str(len(数据)),路径)
        上限=节点.get('maxLength')
        if isinstance(上限,int) and len(数据)>上限:
            界面设置错误工具.抛校验失败('期望字符串长度不超过 '+str(上限)+'，实际是 '+str(len(数据)),路径)
        正则源=节点.get('pattern')
        if isinstance(正则源,str):
            if re.search(正则源,数据) is None:
                界面设置错误工具.抛校验失败('期望字符串匹配正则 '+正则源,路径)
        return 数据

    def _走数字(自身,节点:dict,数据:object,类别:str,路径:list|None)->object:
        '值域与步长约束。整数类型不接受小数'
        if 类别=='integer' and isinstance(数据,float) and not 数据.is_integer():
            界面设置错误工具.抛校验失败('期望整数，实际是 '+自身._转写(数据),路径)
        数值=int(数据) if 类别=='integer' else 数据
        下限=节点.get('minimum')
        if isinstance(下限,(int,float)) and 数值<下限:
            界面设置错误工具.抛校验失败('期望数字不少于 '+str(下限)+'，实际是 '+自身._转写(数据),路径)
        上限=节点.get('maximum')
        if isinstance(上限,(int,float)) and 数值>上限:
            界面设置错误工具.抛校验失败('期望数字不超过 '+str(上限)+'，实际是 '+自身._转写(数据),路径)
        步长=节点.get('multipleOf')
        if isinstance(步长,(int,float)) and 步长!=0:
            起点=下限 if isinstance(下限,(int,float)) else 0
            商=(数值-起点)/步长
            if abs(商-round(商))>1e-8:
                界面设置错误工具.抛校验失败('期望是 '+str(步长)+' 的整数倍，实际是 '+自身._转写(数据),路径)
        return 数值

    def _走数组(自身,节点:dict,数据:list,路径:list|None)->list:
        '数量、prefixItems 与 items 约束'
        下限=节点.get('minItems')
        if isinstance(下限,int) and len(数据)<下限:
            界面设置错误工具.抛校验失败('期望数组长度不少于 '+str(下限)+'，实际是 '+str(len(数据)),路径)
        上限=节点.get('maxItems')
        if isinstance(上限,int) and len(数据)>上限:
            界面设置错误工具.抛校验失败('期望数组长度不超过 '+str(上限)+'，实际是 '+str(len(数据)),路径)
        逐位=节点.get('prefixItems')
        元素=节点.get('items')
        结果=[]
        序号=0
        while 序号<len(数据):
            子节点=None
            if isinstance(逐位,list) and 序号<len(逐位) and isinstance(逐位[序号],dict):
                子节点=逐位[序号]
            elif isinstance(元素,dict):
                子节点=元素
            if 子节点 is None:
                结果.append(数据[序号])
            else:
                结果.append(自身._解析(子节点,数据[序号],自身._接路径(路径,序号)))
            序号+=1
        return 结果

    def _走对象(自身,节点:dict,数据:dict,路径:list|None)->dict:
        '必填、声明属性与额外属性。未声明的键按 additionalProperties 决定去留'
        属性表=节点.get('properties')
        if not isinstance(属性表,dict):
            属性表={}
        必填=节点.get('required')
        必填名=set(必填) if isinstance(必填,list) else set()
        结果={}
        for 键,子 in 属性表.items():
            if 键 in 数据:
                结果[键]=自身._解析(子,数据[键],自身._接路径(路径,键))
                continue
            if 键 in 必填名:
                界面设置错误工具.抛校验失败('缺少必填字段 "'+键+'"',路径)
            子默认=子.get('default') if isinstance(子,dict) else None
            if 子默认 is not None:
                结果[键]=copy.deepcopy(子默认)
        额外=节点.get('additionalProperties')
        for 键,值 in 数据.items():
            if 键 in 属性表:
                continue
            if 额外 is False:
                界面设置错误工具.抛校验失败('"'+键+'" 不是已声明的属性',路径)
            if isinstance(额外,dict):
                结果[键]=自身._解析(额外,值,自身._接路径(路径,键))
            else:
                结果[键]=值
        return 结果

    def _走联合(自身,分支表:list,数据:object,路径:list|None)->object:
        '任一支通过就交出那一支的结果'
        最后一个=None
        for 子 in 分支表:
            try:
                return 自身._解析(子,数据,路径)
            except Exception as 错误:#分支失败种类不固定，这一支不成立就试下一支
                最后一个=错误
        if 最后一个 is not None:
            raise 最后一个
        界面设置错误工具.抛校验失败('期望符合任一联合分支，实际是 '+自身._转写(数据),路径)

    def _走相交(自身,全部:list,数据:object,路径:list|None)->object:
        '每一支都要成立，对象结果逐层合并'
        结果=None
        for 子 in 全部:
            值=自身._解析(子,数据,路径)
            if 值 is None:
                continue
            if 结果 is None:
                结果=值
            elif isinstance(结果,dict) and isinstance(值,dict):
                合并=dict(结果)
                合并.update(值)
                结果=合并
            elif 结果!=值:
                界面设置错误工具.抛校验失败('期望同时符合相交的每一支，实际是 '+自身._转写(数据),路径)
        if isinstance(数据,dict) and isinstance(结果,dict):
            合并=dict(结果)
            for 键,值 in 数据.items():
                if 键 not in 合并:
                    合并[键]=值
            结果=合并
        return 结果

    ################################ 值比较与转写 ################################

    def _深相等(自身,甲:object,乙:object)->bool:
        '常量和对象按值比较'
        if 甲 is 乙:
            return True
        if isinstance(甲,dict) and isinstance(乙,dict):
            if len(甲)!=len(乙):
                return False
            for 键 in 甲:
                if 键 not in 乙 or 自身._深相等(甲[键],乙[键]) is not True:
                    return False
            return True
        if isinstance(甲,list) and isinstance(乙,list):
            if len(甲)!=len(乙):
                return False
            序号=0
            while 序号<len(甲):
                if 自身._深相等(甲[序号],乙[序号]) is not True:
                    return False
                序号+=1
            return True
        if type(甲) is not type(乙):
            return False
        return 甲==乙

    def _转写(自身,数据:object)->str:
        '校验句里按 JavaScript String 的常见结果写出'
        if 数据 is None:
            return 'null'
        if 数据 is True:
            return 'true'
        if 数据 is False:
            return 'false'
        if isinstance(数据,str):
            return 数据
        if isinstance(数据,(int,float)) and isinstance(数据,bool) is False:
            return str(数据)
        if isinstance(数据,list):
            片段=[]
            for 项 in 数据:
                片段.append(自身._转写(项))
            return ','.join(片段)
        if isinstance(数据,dict):
            return '[object Object]'
        return str(数据)

    def _接路径(自身,路径:list|None,段:object)->list:
        '复制路径并接上一段，避免改到调用方的列表'
        if 路径 is None:
            return [段]
        下一=list(路径)
        下一.append(段)
        return 下一

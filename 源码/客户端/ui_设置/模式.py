'同步的模式内省，以及设置草稿的不可变路径编辑。模式节点与草稿都是外部 JSON，进出都不包装'
from __future__ import annotations
import copy
import json
import re
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.cordis import 服务
from .异常 import 抛校验失败,界面设置错误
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
        '把 schema.toJSON() 信封展开成带 type、dict、inner、list 的节点'
        if not isinstance(序列化,dict) or 'refs' not in 序列化:
            return 序列化
        引用=序列化['refs']
        if not isinstance(引用,dict):
            return 序列化
        节点表={}
        for 键,项 in 引用.items():
            if isinstance(项,dict):
                节点表[str(键)]=dict(项)
            else:
                节点表[str(键)]=项

        def 取(标识:object)->object:
            '引用号还原成节点。已经是节点则原样返回'
            if isinstance(标识,dict):
                return 标识
            if 标识 is None:
                return None
            return 节点表.get(str(标识),标识)

        #第二遍把 sKey、inner、list、dict 里的引用号换成节点
        for 节点 in list(节点表.values()):
            if not isinstance(节点,dict):
                continue
            if 'sKey' in 节点:
                节点['sKey']=取(节点.get('sKey'))
            if 'inner' in 节点:
                节点['inner']=取(节点.get('inner'))
            列表=节点.get('list')
            if isinstance(列表,list):
                节点['list']=[取(项) for 项 in 列表]
            字段=节点.get('dict')
            if isinstance(字段,dict):
                新字段={}
                for 字段键,字段值 in 字段.items():
                    新字段[字段键]=取(字段值)
                节点['dict']=新字段
        根=节点表.get(str(序列化.get('uid')))
        if 根 is None:
            return 序列化
        return 根

    def 校验(自身,模式:object,草稿:object)->str|None:
        '通过返回 None。失败返回消息。消息可能来自模式校验器或用户写的 transform 回调，两者都不向外抛'
        try:
            if callable(模式) and isinstance(模式,dict) is False:
                模式(草稿)
            else:
                自身._解析(模式,草稿,None)
            return None
        except Exception as 错误:#transform 回调是外部模式里的任意函数，收不窄
            return str(错误)

    ################################ 路径 ################################

    def 路径节点(自身,根节点:object,路径:list)->object|None:
        '沿 object、dict、array 走到路径。缺席返回 None'
        节点=根节点
        for 键 in 路径:
            if 节点 is None:
                return None
            if not isinstance(节点,dict):
                return None
            类型名=节点.get('type')
            if 类型名=='object':
                表=节点.get('dict')
                if isinstance(表,dict) and 键 in 表:
                    节点=表[键]
                else:
                    节点=None
            elif 类型名=='dict' or 类型名=='array':
                节点=节点.get('inner')
            else:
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
        '按节点类型校验。失败抛带路径前缀的异常。序列化回调不执行'
        #没有 type 节点就原样通过。空值先看必填，再套 meta.default
        if not isinstance(节点,dict):
            return 数据
        类型=节点.get('type')
        元=节点.get('meta')
        if not isinstance(元,dict):
            元={}
        if 数据 is None and 类型!='lazy':
            if 元.get('required') is True:
                抛校验失败('缺少必填值',路径)
            if 'default' not in 元 or 元.get('default') is None:
                return None
            数据=copy.deepcopy(元['default'])
        #标量按 meta 的 pattern、min、max、step 收紧
        if 类型=='any':
            return 数据
        if 类型=='never':
            抛校验失败('期望空值，实际是 '+自身._转写(数据),路径)
        if 类型=='const':
            if 自身._深相等(数据,节点.get('value')) is True:
                return 节点.get('value')
            抛校验失败('期望 '+自身._转写(节点.get('value'))+'，实际是 '+自身._转写(数据),路径)
        if 类型=='string':
            if isinstance(数据,str) is False:
                抛校验失败('期望字符串，实际是 '+自身._转写(数据),路径)
            表达式=元.get('pattern')
            if isinstance(表达式,dict) and isinstance(表达式.get('source'),str):
                标志=0
                标记=表达式.get('flags') or ''
                if 'i' in 标记:
                    标志=标志|re.IGNORECASE
                if 'm' in 标记:
                    标志=标志|re.MULTILINE
                if 's' in 标记:
                    标志=标志|re.DOTALL
                正则=re.compile(表达式['source'],标志)
                if 正则.search(数据) is None:
                    抛校验失败('期望字符串匹配正则 '+表达式['source'],路径)
            if isinstance(元.get('max'),(int,float)) and len(数据)>元['max']:
                抛校验失败('期望字符串长度不超过 '+str(元['max'])+'，实际是 '+str(len(数据)),路径)
            if isinstance(元.get('min'),(int,float)) and len(数据)<元['min']:
                抛校验失败('期望字符串长度不少于 '+str(元['min'])+'，实际是 '+str(len(数据)),路径)
            return 数据
        if 类型=='number':
            if isinstance(数据,bool) or isinstance(数据,(int,float)) is False:
                抛校验失败('期望数字，实际是 '+自身._转写(数据),路径)
            if isinstance(元.get('max'),(int,float)) and 数据>元['max']:
                抛校验失败('期望数字不超过 '+str(元['max'])+'，实际是 '+自身._转写(数据),路径)
            if isinstance(元.get('min'),(int,float)) and 数据<元['min']:
                抛校验失败('期望数字不少于 '+str(元['min'])+'，实际是 '+自身._转写(数据),路径)
            步长=元.get('step')
            if isinstance(步长,(int,float)) and 步长!=0:
                起点=元['min'] if isinstance(元.get('min'),(int,float)) else 0
                商=(数据-起点)/步长
                if abs(商-round(商))>1e-8:
                    抛校验失败('期望是 '+str(步长)+' 的整数倍，实际是 '+自身._转写(数据),路径)
            return 数据
        if 类型=='boolean':
            if isinstance(数据,bool) is False:
                抛校验失败('期望布尔值，实际是 '+自身._转写(数据),路径)
            return 数据
        #数组、字典、元组、对象逐项再校验，对象里多出来的键原样留下
        if 类型=='array':
            if isinstance(数据,list) is False:
                抛校验失败('期望数组，实际是 '+自身._转写(数据),路径)
            if isinstance(元.get('max'),(int,float)) and len(数据)>元['max']:
                抛校验失败('期望数组长度不超过 '+str(元['max'])+'，实际是 '+str(len(数据)),路径)
            if isinstance(元.get('min'),(int,float)) and len(数据)<元['min']:
                抛校验失败('期望数组长度不少于 '+str(元['min'])+'，实际是 '+str(len(数据)),路径)
            内层=节点.get('inner')
            结果=[]
            序号=0
            while 序号<len(数据):
                结果.append(自身._解析(内层,数据[序号],自身._接路径(路径,序号)))
                序号+=1
            return 结果
        if 类型=='dict':
            if isinstance(数据,dict) is False:
                抛校验失败('期望对象，实际是 '+自身._转写(数据),路径)
            键模式=节点.get('sKey')
            内层=节点.get('inner')
            结果={}
            for 键,值 in 数据.items():
                if isinstance(键模式,dict):
                    出键=自身._解析(键模式,键,路径)
                else:
                    出键=键
                结果[出键]=自身._解析(内层,值,自身._接路径(路径,键))
            return 结果
        if 类型=='tuple':
            if isinstance(数据,list) is False:
                抛校验失败('期望数组，实际是 '+自身._转写(数据),路径)
            表=节点.get('list') or []
            结果=[]
            序号=0
            while 序号<len(表):
                if 序号<len(数据):
                    项=数据[序号]
                else:
                    项=None
                结果.append(自身._解析(表[序号],项,自身._接路径(路径,序号)))
                序号+=1
            if len(数据)>len(表):
                结果.extend(数据[len(表):])
            return 结果
        if 类型=='object':
            if isinstance(数据,dict) is False:
                抛校验失败('期望对象，实际是 '+自身._转写(数据),路径)
            字段表=节点.get('dict') or {}
            结果={}
            for 键,子 in 字段表.items():
                if 键 in 数据:
                    子值=数据[键]
                else:
                    子值=None
                值=自身._解析(子,子值,自身._接路径(路径,键))
                if 值 is not None or 键 in 数据:
                    结果[键]=值
            for 键,值 in 数据.items():
                if 键 not in 结果:
                    结果[键]=值
            return 结果
        #联合类型这一支失败就试下一支。相交类型把对象字段叠在一起
        if 类型=='union':
            表=节点.get('list') or []
            for 子 in 表:
                try:
                    return 自身._解析(子,数据,路径)
                except Exception:#分支里可能有 transform 回调，失败种类收不窄；这一支不成立就试下一支
                    continue
            try:
                原文=json.dumps(数据,ensure_ascii=False)
            except TypeError:
                原文=自身._转写(数据)
            抛校验失败('期望符合任一联合分支，实际是 '+原文,路径)
        if 类型=='intersect':
            表=节点.get('list') or []
            if len(表)==0:
                return 数据
            结果=None
            for 子 in 表:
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
                    抛校验失败('期望同时符合相交的每一支，实际是 '+自身._转写(数据),路径)
            if isinstance(数据,dict) and isinstance(结果,dict):
                合并=dict(结果)
                for 键,值 in 数据.items():
                    if 键 not in 合并:
                        合并[键]=值
                结果=合并
            return 结果
        if 类型=='transform':
            内层结果=自身._解析(节点.get('inner'),数据,路径)
            回调=节点.get('callback')
            if callable(回调):
                return 回调(内层结果)
            return 内层结果
        if 类型=='lazy':
            内层=节点.get('inner')
            if isinstance(内层,dict):
                return 自身._解析(内层,数据,路径)
            抛校验失败('不支持的模式类型 "lazy"',路径)
        抛校验失败('不支持的模式类型 "'+str(类型)+'"',路径)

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

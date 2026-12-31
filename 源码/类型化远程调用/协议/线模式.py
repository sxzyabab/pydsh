'''线协议侧的 JSON Schema 校验。外部给的模式就是 JSON Schema，这里只做边界校验。

本包与内核无关：内核内部只认 Python 注解，任何跨进程、跨语言、外部服务器提供的
模式都在各自的边界上用这里的校验器检查，不回流进内核。
'''
from __future__ import annotations
lazy from ...基础设施.通用工具 import 是否有限数,紧凑json编码
lazy from ...工具.值 import json值工具
lazy from .异常 import 协议消息错误

__all__=('线模式校验',)

约束关键字={'type','oneOf','properties','required','additionalProperties','items','enum','const'}
注解关键字={'description','title','default','examples'}
模式类型=('object','array','string','number','integer','boolean','null')
联合旁禁字=('properties','required','additionalProperties','items','enum','const')#这些键不能与 oneOf 并列


class 线模式校验:
    '线协议 JSON Schema 的判定、断言与值校验'
    @staticmethod
    def 是模式记录(值:object)->bool:
        '普通字典且键都是字符串'
        return type(值) is dict and all(isinstance(键,str) for 键 in 值)

    @staticmethod
    def 是数组(值:object)->bool:
        '普通稠密数组'
        return type(值) is list

    @staticmethod
    def 标量匹配(类型名:str,值:object)->bool:
        '标量是否匹配所声明的类型'
        if 类型名=='string':
            return isinstance(值,str)
        if 类型名=='number':
            return 是否有限数(值)
        if 类型名=='integer':
            return 是否有限数(值) and 值==int(值)
        if 类型名=='boolean':
            return isinstance(值,bool)
        if 类型名=='null':
            return 值 is None
        raise ValueError('JSON Schema 类型名不认识：'+repr(类型名))

    @staticmethod
    def 断言受支持(模式:object):
        '断言一份外部模式只用受支持的子集'
        违规=线模式校验._查树(模式,'schema')
        if len(违规)>0:
            raise 协议消息错误('不支持的线协议模式：'+'; '.join(违规))

    @staticmethod
    def 校验值(模式:object,值:object,路径:str='value')->tuple:
        '按一份外部模式校验候选值，交回违规元组'
        return 线模式校验._查值(模式,值,路径)

    @staticmethod
    def 诊断路径(路径:str)->str:
        '空哨兵路径显示为 arguments'
        return 'arguments' if 路径=='' else 路径

    @staticmethod
    def 属性路径(路径:str,键:str)->str:
        '在隐式根上追加属性时不加前导点'
        return 键 if 路径=='' else f'{路径}.{键}'

    @staticmethod
    def _查树(根:object,根路径:str)->tuple:
        '递归检查一棵模式树；成环即拒绝'
        违规=[]
        线模式校验._走进(根,根路径,违规,set())
        return tuple(违规)

    @staticmethod
    def _走进(节点:object,路径:str,违规:list,在途:set):
        '检查一个节点并下钻子节点'
        if not 线模式校验.是模式记录(节点):
            违规.append(路径+' 必须是模式对象')
            return
        身份=id(节点)
        if 身份 in 在途:
            违规.append(路径+' 存在循环引用')
            return
        在途.add(身份)
        for 键 in list(节点.keys()):
            if 键 in 约束关键字:
                continue
            if 键 in 注解关键字:
                if not json值工具.是否json值(节点[键]):
                    违规.append(f'{路径}.{键} 注解必须是无损 JSON 数据')
                continue
            违规.append(f'{路径}.{键} 不是受支持的关键字')
        有类型='type' in 节点
        有联合='oneOf' in 节点
        if 有类型 and 有联合:
            违规.append(路径+' 不能同时声明 type 和 oneOf')
        elif 有联合:
            联合=节点.get('oneOf')
            if not 线模式校验.是数组(联合) or len(联合)<2:
                违规.append(f'{路径}.oneOf 必须是至少包含两个模式的数组')
            else:
                for 键 in 联合旁禁字:
                    if 键 in 节点:
                        违规.append(f'{路径}.{键} 不能与 oneOf 并列')
                for 下标,项 in enumerate(联合):
                    线模式校验._走进(项,f'{路径}.oneOf[{下标}]',违规,在途)
        elif 有类型:
            线模式校验._走进类型(节点,路径,违规,在途)
        在途.discard(身份)

    @staticmethod
    def _走进类型(节点:dict,路径:str,违规:list,在途:set):
        '按声明类型检查宿主键并下钻'
        类型值=节点.get('type')
        if not isinstance(类型值,str) or 类型值 not in 模式类型:
            违规.append(f'{路径}.type 必须是 {"/".join(模式类型)} 之一')
            return
        if 类型值=='object':
            if 'required' in 节点:
                必填=节点['required']
                是字符串数组=线模式校验.是数组(必填) and all(isinstance(项,str) for 项 in 必填)
                if not 是字符串数组:
                    违规.append(f'{路径}.required 必须是字符串数组')
            if 'additionalProperties' in 节点 and not isinstance(节点['additionalProperties'],bool):
                违规.append(f'{路径}.additionalProperties 必须是布尔值')
            属性=节点.get('properties')
            if 属性 is not None:
                if not 线模式校验.是模式记录(属性):
                    违规.append(f'{路径}.properties 必须是模式对象表')
                else:
                    for 键,子 in 属性.items():
                        线模式校验._走进(子,f'{路径}.properties.{键}',违规,在途)
        elif 类型值=='array' and 'items' in 节点:
            线模式校验._走进(节点['items'],f'{路径}.items',违规,在途)

    @staticmethod
    def _查值(模式:object,值:object,路径:str)->tuple:
        '按一份模式校验值'
        if not 线模式校验.是模式记录(模式):
            return ('"'+线模式校验.诊断路径(路径)+'" 的模式不合法',)
        联合=模式.get('oneOf')
        if 联合 is not None:
            命中=0
            for 支 in 联合:
                if len(线模式校验._查值(支,值,路径))==0:
                    命中+=1
            if 命中==1:
                return ()
            return (f'"{线模式校验.诊断路径(路径)}" 必须恰好匹配一个 oneOf 分支（匹配了 {命中} 个）',)
        类型值=模式.get('type')
        if 类型值 is None:
            return () if json值工具.是否json值(值) else ('"'+线模式校验.诊断路径(路径)+'" 必须是无损 JSON 值',)
        if 类型值=='object':
            return 线模式校验._查对象(模式,值,路径)
        if 类型值=='array':
            if not isinstance(值,list):
                return ('"'+线模式校验.诊断路径(路径)+'" 必须是数组',)
            元素=模式.get('items')
            if 元素 is None:
                return ()
            违规=()
            for 下标,项 in enumerate(值):
                违规=违规+线模式校验._查值(元素,项,f'{路径}[{下标}]')
            return 违规
        return 线模式校验._查标量(模式,值,路径,类型值)

    @staticmethod
    def _查对象(模式:dict,值:object,路径:str)->tuple:
        '对象先查必填与额外属性，再逐属性下钻'
        if not 线模式校验.是模式记录(值):
            return ('"'+线模式校验.诊断路径(路径)+'" 必须是对象',)
        属性=模式.get('properties') or {}
        违规=()
        for 键 in 模式.get('required') or ():
            if 键 not in 值:
                违规=违规+('缺少必填属性 "'+线模式校验.属性路径(路径,键)+'"',)
        for 键,项 in 值.items():
            if 键 in 属性:
                违规=违规+线模式校验._查值(属性[键],项,线模式校验.属性路径(路径,键))
            elif 模式.get('additionalProperties') is False:
                违规=违规+(f'"{线模式校验.属性路径(路径,键)}" 不是已声明的属性',)
        return 违规

    @staticmethod
    def _查标量(模式:dict,值:object,路径:str,类型值:str)->tuple:
        '标量查类型、enum 与 const'
        if not 线模式校验.标量匹配(类型值,值):
            文案={'string':'必须是字符串','number':'必须是数字','integer':'必须是整数','boolean':'必须是布尔值','null':'必须是 null'}[类型值]
            return ('"'+线模式校验.诊断路径(路径)+'" '+文案,)
        允许=模式.get('enum')
        if 允许 is not None and 值 not in 允许:
            return ('"'+线模式校验.诊断路径(路径)+'" 必须是 '+紧凑json编码(允许)+' 之一',)
        if 'const' in 模式 and 值!=模式['const']:
            return ('"'+线模式校验.诊断路径(路径)+'" 必须是 '+紧凑json编码(模式['const']),)
        return ()

'插件向分享查看者提供的端点。声明只是提议，不授予权限'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
if 仅类型检查:
    from .....依赖.cordis import 上下文
lazy import re
lazy from operator import itemgetter as 取项
lazy from .....依赖.cordis import 服务
__all__=['查看者声明服务名','查看者声明','获取查看者声明']

查看者声明服务名='liveshareViewerDeclarations'
远程段模式=re.compile(r'^[A-Za-z0-9_$.-]+\Z',re.ASCII)

def 是声明面(候选:object)->bool:
    '四个方法都能调用才算声明面。中文名和上游英文名都认'
    if 候选 is None or isinstance(候选,(str,int,float,bool,list,dict,tuple)):
        return False
    def 有(中文:str,英文:str)->bool:
        return callable(getattr(候选,中文,None)) or callable(getattr(候选,英文,None))
    return 有('登记可读','registerViewerReadable') and 有('登记可写','registerViewerWritable') and 有('变化时','onChanged') and 有('列出已声明能力','declaredCapabilities')

def 是声明端点(动作:str)->bool:
    '恰好两段，每段都是合法端点名'
    分段=动作.split('/')
    if len(分段)!=2:
        return False
    return all(段!='.' and 段!='..' and 远程段模式.match(段) is not None for 段 in 分段)

def 收下端点(动作表:object,种类:str)->list:
    '有一个名字不合法，整份都不登记'
    收下=[]
    见过=set()
    for 动作 in 动作表:
        if not isinstance(动作,str) or not 是声明端点(动作):
            raise TypeError('liveshare: '+种类+' endpoint '+json.dumps(动作)+' must be a <namespace>/<method> Remote endpoint')
        if 动作 not in 见过:
            见过.add(动作)
            收下.append(动作)
    return 收下

def 声明包(调用方:object,标签:str)->str:
    '声明者必须有加载器入口名。没有就整份拒绝'
    配置=getattr(调用方.纤程,'插件配置',None)
    声明名=None if 配置 is None else 配置.选项.get('name')
    if not isinstance(声明名,str):
        raise TypeError(
            'liveshare：'+标签+' 的端点没有声明包：'
            +'该插件没有加载器入口名，程序化的 ctx.plugin() 组合无法提供它'
        )
    return 声明名

def 获取查看者声明(上下文:上下文)->object:
    '没有挂这个组合包时没有声明面'
    找到=上下文.get(查看者声明服务名)
    if 是声明面(找到):
        return 找到
    return None

def viewerDeclarationsOf(上下文:上下文)->object:
    '上游调用名'
    return 获取查看者声明(上下文)

class 查看者声明(服务):
    '按端点和声明包计数。最后一次登记拆掉之后，这个端点不再提供'
    def __init__(自身,上下文:上下文):
        '在这条上下文上提供 liveshareViewerDeclarations'
        super().__init__(上下文,查看者声明服务名)
        自身.可读={}
        自身.可写={}

    def 变化时(自身,监听:可调用)->object:
        '把 liveshare/viewer-declarations-changed 转成无参回调，交回退订'
        def 变化(*_忽略:object):
            监听()
        return 自身.所属上下文.监听('liveshare/viewer-declarations-changed',变化)

    def 通知变化(自身):
        '一次登记或撤回广播一次'
        自身.所属上下文.广播('liveshare/viewer-declarations-changed')

    def 登记可读(自身,动作表:object)->object:
        '提议不改状态的端点。名字不合法时整份拒绝'
        return 自身._声明(自身.可读,'readable',动作表,'viewer-readable')

    def 登记可写(自身,动作表:object)->object:
        '提议会写的端点。只读分享不会因此变成可写'
        return 自身._声明(自身.可写,'writable',动作表,'viewer-writable')

    def 列出已声明能力(自身)->list:
        '按主人包分组、按名字排序。这是提议清单，不是某份分享已经开放的端点'
        插件表={}
        for 种类,已声明 in (('readable',自身.可读),('writable',自身.可写)):
            for 动作,按插件 in 已声明.items():
                for 插件 in 按插件:
                    组=插件表.get(插件)
                    if 组 is None:
                        组={'readable':set(),'writable':set()}
                        插件表[插件]=组
                    组[种类].add(动作)
        结果=[]
        for 插件,组 in 插件表.items():
            结果.append({'plugin':插件,'readable':sorted(组['readable']),'writable':sorted(组['writable'])})
        结果.sort(key=取项('plugin'))
        return 结果

    def _声明(自身,已声明:dict,种类:str,动作表:object,标签:str)->object:
        '效果挂在调用方纤程上。空名单没有要登记的端点'
        调用方=自身.所属上下文
        收下=收下端点(动作表,标签)
        if len(收下)==0:
            return None
        插件=声明包(调用方,标签)
        def 装():
            '计数加一，并在拆除时减回去'
            for 动作 in 收下:
                按插件=已声明.get(动作)
                if 按插件 is None:
                    按插件={}
                    已声明[动作]=按插件
                按插件[插件]=按插件.get(插件,0)+1
            自身.通知变化()
            def 卸下这次登记():
                '减掉这一次。计数到零就从提供清单里拿掉'
                for 动作 in 收下:
                    按插件=已声明.get(动作)
                    if 按插件 is None:
                        continue
                    剩余=按插件.get(插件,1)-1
                    if 剩余>0:
                        按插件[插件]=剩余
                    else:
                        按插件.pop(插件,None)
                    if len(按插件)==0:
                        已声明.pop(动作,None)
                自身.通知变化()
            return 卸下这次登记
        拆除=调用方.副作用(装,'liveshare.viewer-'+种类+'('+json.dumps(收下)+')')
        def 拆掉():
            '调用方也可以提前撤回'
            if callable(拆除):
                拆除()
        return 拆掉

查看者声明.registerViewerReadable=查看者声明.登记可读
查看者声明.registerViewerWritable=查看者声明.登记可写
查看者声明.onChanged=查看者声明.变化时
查看者声明.declaredCapabilities=查看者声明.列出已声明能力

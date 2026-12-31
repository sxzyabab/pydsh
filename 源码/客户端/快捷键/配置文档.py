'已校验偏好文档与确定性冲突解析；无浏览器依赖'
from __future__ import annotations
lazy import json,re

lazy from .绑定 import 规范化绑定,绑定键,Web绑定是否准入
lazy from .异常 import (
    快捷键错误,
    抛出非法快捷键绑定,
    抛出非法快捷键编辑,
    抛出非法快捷键定义,
    抛出冲突或预留默认,
)

__all__=[
    '命令标识模式','解析绑定','解析快捷键文档','绑定问题','解析快捷键默认',
    '有效快捷键','绑定重叠','编辑快捷键文档','解析快捷键编辑','解析快捷键定义',
]

命令标识模式=re.compile(r'^[a-z][a-zA-Z0-9-]*(?:\.[a-zA-Z][a-zA-Z0-9-]*)+$')#点分标识，首段小写
配置模式=re.compile(r'^(desktop|web):(macos|windows|linux)$')
合法修饰=frozenset(['primary','control','alt','shift','meta'])
预留导航码=frozenset([#系统导航预留
    'Escape','Tab','Space','Backspace','Delete',
    'ArrowUp','ArrowDown','ArrowLeft','ArrowRight',
])
主修饰剪贴码=frozenset(['KeyC','KeyV','KeyX','KeyZ','KeyY','KeyQ','KeyH'])#主修饰下的剪贴、退出、隐藏

def 是记录(值:object)->bool:
    '非空对象且非数组'
    return isinstance(值,dict)

def 解析绑定(值:object)->dict|None:
    '规范化前校验 JSON 绑定字段；拒绝未知字段以防有损重写'
    if 值 is None:#显式移除
        return None
    if not 是记录(值):
        抛出非法快捷键绑定()
    for 键 in 值:
        if 键 not in ('code','secondCode','modifiers'):
            抛出非法快捷键绑定()
    if not isinstance(值.get('code'),str) or not isinstance(值.get('modifiers'),list):
        抛出非法快捷键绑定()
    if 'secondCode' in 值 and not isinstance(值['secondCode'],str):
        抛出非法快捷键绑定()
    for 修饰 in 值['modifiers']:
        if not isinstance(修饰,str) or 修饰 not in 合法修饰:
            抛出非法快捷键绑定()
    绑定={'code':值['code'],'modifiers':list(值['modifiers'])}
    if isinstance(值.get('secondCode'),str):
        绑定['secondCode']=值['secondCode']
    规范化绑定(绑定,'windows')#用 Windows 校验物理码，物理码本身不随平台变
    return 绑定

def 解析快捷键文档(原始:object)->dict|str:
    '解码完整文档，保留休眠命令覆盖。失败返回 invalid 或 future'
    if 原始 is None:
        return {'schemaVersion':1,'profiles':{}}
    try:
        值=json.loads(原始)
        if not 是记录(值):
            return 'invalid'
        版本=值.get('schemaVersion')
        if (type(版本) is int or type(版本) is float) and 版本>2:
            return 'future'
        if 版本 not in (1,2) or not 是记录(值.get('profiles')):
            return 'invalid'
        for 键 in 值:
            if 键 not in ('schemaVersion','profiles'):
                return 'invalid'
        #未知字段或 v1 和弦整份作废，不改写调用方手里的原文
        配置表={}
        for 配置名,覆盖 in 值['profiles'].items():
            if 配置模式.match(配置名) is None or not 是记录(覆盖):
                return 'invalid'
            绑定表={}
            for 标识,候选项 in 覆盖.items():
                if 命令标识模式.match(标识) is None:
                    return 'invalid'
                已解析=解析绑定(候选项)
                if 版本==1 and 已解析 is not None and 已解析.get('secondCode') is not None:#v1 不收和弦
                    return 'invalid'
                绑定表[标识]=已解析
            配置表[配置名]=绑定表
        return {'schemaVersion':版本,'profiles':配置表}
    except Exception:#非法 JSON 或绑定字段都保留原文档
        return 'invalid'

def 绑定问题(绑定:dict,运行时:str,平台:str)->str|None:
    '用展开后的物理修饰键检查系统、编辑器和浏览器预留。允许时为 None'
    码=绑定['code']
    修饰=绑定['modifiers']
    if 运行时=='desktop' and (平台=='windows' or 平台=='macos'):
        return None
    if 绑定.get('secondCode') is not None:
        return 'unsupported-key'
    if len(修饰)==0 or all(项=='shift' for 项 in 修饰):
        return 'modifier-required'
    if (平台=='windows' or 平台=='macos') and len(修饰)>=3:
        return None
    if 运行时=='web' and (平台=='windows' or 平台=='macos') and Web绑定是否准入(绑定,平台):
        return None
    #剩下的按导航、剪贴和系统键拒绝
    含主='meta' in 修饰 if 平台=='macos' else 'control' in 修饰
    if 码 in 预留导航码:
        return 'reserved'
    if 码=='Enter' and 'alt' not in 修饰:
        return 'reserved'
    if 含主 and 码 in 主修饰剪贴码:
        return 'reserved'
    if 含主 and 码=='KeyA' and 'shift' not in 修饰:
        return 'reserved'
    if 平台!='macos' and ('meta' in 修饰 or ('alt' in 修饰 and 码 in ('F4','F2'))):
        return 'reserved'
    if 平台=='macos' and 'control' in 修饰 and 'meta' in 修饰:
        return 'reserved'
    if 平台=='macos' and 'alt' in 修饰 and not 含主:
        return 'reserved'
    if 运行时=='web' and not Web绑定是否准入(绑定,平台):
        return 'unsupported-browser'
    return None

def 解析快捷键默认(定义:dict,运行时:str,平台:str)->dict|None:
    '选取命令所有者对某一设备配置的显式默认'
    return 定义['defaults'].get(运行时+':'+平台)

def 绑定重叠(左:dict,右:dict)->bool:
    '检测相同组合，或单键是否落在双键和弦内'
    if '+'.join(左['modifiers'])!='+'.join(右['modifiers']):
        return False
    if 左.get('secondCode') is not None and 右.get('secondCode') is not None:
        return 绑定键(左)==绑定键(右)
    for 码 in (左['code'],左.get('secondCode')):
        if 码 is not None and (码==右['code'] or 码==右.get('secondCode')):
            return True
    return False

def 有效快捷键(定义表:list,文档:dict,运行时:str,平台:str)->list:
    '与注册顺序无关地解析覆盖与冲突。显式覆盖挤掉默认'
    已有覆盖=文档['profiles'].get(运行时+':'+平台)
    覆盖=已有覆盖 if isinstance(已有覆盖,dict) else {}
    固定行=[]
    for 行 in 定义表:
        固定=行.get('fixed')
        if 固定 is None:
            continue
        for 候选项 in 固定:
            固定行.append({'id':行['id'],'binding':规范化绑定(候选项,平台)})
    行表=[]
    for 行 in 定义表:
        if 行.get('fixed') is not None:
            continue
        标识=行['id']
        已改=标识 in 覆盖
        if 已改:
            候选=覆盖[标识]
        else:
            候选=解析快捷键默认({'id':标识,'defaults':行['defaults']},运行时,平台)
        if 候选 is None:
            绑定=None
        else:
            绑定=规范化绑定(候选,平台)
        问题=None if 绑定 is None else 绑定问题(绑定,运行时,平台)
        行表.append({'id':标识,'binding':绑定,'modified':已改,'issue':问题})
    #未改的行把已改行算成冲突；已改的行不再把未改行算进去
    结果=[]
    for 行 in 行表:
        绑定=行['binding']
        if 绑定 is None:
            冲突=[]
        else:
            冲突=[]
            已见=set()
            for 他 in 行表:
                if 他['id']==行['id'] or 他['binding'] is None or 他['issue'] is not None:
                    continue
                if not 绑定重叠(他['binding'],绑定):
                    continue
                if (not 行['modified']) or 他['modified']:
                    if 他['id'] not in 已见:
                        已见.add(他['id'])
                        冲突.append(他['id'])
            for 他 in 固定行:
                if 绑定重叠(他['binding'],绑定) and 他['id'] not in 已见:
                    已见.add(他['id'])
                    冲突.append(他['id'])
        结果.append({
            'id':行['id'],
            'binding':绑定,
            'modified':行['modified'],
            'conflicts':冲突,
            'issue':行['issue'],
        })
    return 结果

def 编辑快捷键文档(文档:dict,编辑:dict,运行时:str,平台:str)->dict:
    '应用编辑，不改其他配置或休眠覆盖'
    if 运行时=='desktop' and (平台=='macos' or 平台=='windows'):#桌面宽平台升到 schema 2
        版本=2
    else:
        版本=文档['schemaVersion']
    配置名=运行时+':'+平台
    已有覆盖=文档['profiles'].get(配置名)
    覆盖=dict(已有覆盖) if isinstance(已有覆盖,dict) else {}
    类型=编辑['type']
    if 类型=='set':
        覆盖[编辑['id']]=编辑['binding']
    elif 类型=='reset':#清掉这一条覆盖，默认重新生效
        覆盖.pop(编辑['id'],None)
    elif 类型=='reset-all':
        覆盖={}
    else:
        raise ValueError('快捷键编辑动作不认识：'+repr(编辑))
    配置表=dict(文档['profiles'])
    配置表[配置名]=覆盖
    return {'schemaVersion':版本,'profiles':配置表}

def 解析快捷键编辑(值:object)->dict:
    '在 Desktop IPC 边界校验偏好编辑'
    if not 是记录(值):
        抛出非法快捷键编辑()
    if 值.get('type')=='reset-all' and len(值)==1:
        return {'type':'reset-all'}
    if not isinstance(值.get('id'),str) or 命令标识模式.match(值['id']) is None:
        raise 快捷键错误('快捷键命令无效')
    if 值.get('type')=='reset' and len(值)==2:
        return {'type':'reset','id':值['id']}
    if 值.get('type')=='set' and len(值)==3:
        return {'type':'set','id':值['id'],'binding':解析绑定(值.get('binding'))}
    抛出非法快捷键编辑()

def 解析快捷键定义(值:object)->list:
    '在 IPC 入口校验受信产品可序列化命令目录'
    if not isinstance(值,list):
        raise 快捷键错误('快捷键目录无效')
    标识集=set()
    for 条目 in 值:
        if not 是记录(条目):
            抛出非法快捷键定义()
        标识=条目.get('id')
        if not isinstance(标识,str) or 命令标识模式.match(标识) is None or 标识 in 标识集:
            抛出非法快捷键定义()
        if not 是记录(条目.get('defaults')):
            抛出非法快捷键定义()
        for 键 in 条目:
            if 键 not in ('id','defaults','fixed'):
                抛出非法快捷键定义()
        标识集.add(标识)
        if 'fixed' in 条目:
            固定=条目['fixed']
            if not isinstance(固定,list) or len(固定)==0 or len(条目['defaults'])>0:
                raise 快捷键错误('固定快捷键定义无效')
            for 候选项 in 固定:
                if 解析绑定(候选项) is None:#固定绑定不能是显式移除
                    raise 快捷键错误('固定快捷键绑定无效')
        for 配置名,候选 in 条目['defaults'].items():
            if 配置模式.match(配置名) is None:
                raise 快捷键错误('快捷键配置档无效')
            if 解析绑定(候选) is None:#默认也不能是显式移除
                raise 快捷键错误('快捷键默认值无效')
    #每个壳和平台的默认都不能重叠，也不能落在预留上
    for 运行时 in ('desktop','web'):
        for 平台 in ('macos','windows','linux'):
            已绑=[]
            for 条目 in 值:
                候选项=解析快捷键默认(条目,运行时,平台)
                if 候选项 is None:
                    continue
                规范=规范化绑定(候选项,平台)
                for 他 in 已绑:
                    if 绑定重叠(他,规范):
                        抛出冲突或预留默认()
                if 绑定问题(规范,运行时,平台) is not None:
                    抛出冲突或预留默认()
                已绑.append(规范)
    return 值

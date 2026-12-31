'版本区间与插件兼容：区间判断、运行时版本，以及 Requires-Dist 里的 pydsh 要求'
from __future__ import annotations
lazy import os,re
lazy import tomllib
lazy from ..异常 import 启动错误

__all__=['版本段模式','解析语义版本','满足版本区间','获取dsh运行时版本','评估插件兼容']

版本段模式=re.compile(r'^(\d+)\.(\d+)\.(\d+)(?:[-.]?([0-9A-Za-z.]+))?(?:\+[0-9A-Za-z.-]+)?\Z')#语义版本轮廓，也认 a.b.c.devN
要求名形态=re.compile(r'^([A-Za-z0-9][A-Za-z0-9._-]*)\s*(.*)$',re.ASCII)
兼容发行名='pydsh'#插件用 Requires-Dist 声明对这个运行时的要求

def 解析语义版本(文本:object)->tuple|None:
    '把 x.y.z[-pre] 拆成 (主,次,补,预发布)。不合语法返回 None'
    if not isinstance(文本,str):
        return None
    匹配=版本段模式.match(文本.strip())
    if 匹配 is None:
        return None
    预发布=匹配.group(4) or ''
    return (int(匹配.group(1)),int(匹配.group(2)),int(匹配.group(3)),预发布)

def 满足版本区间(版本:object,区间:object)->bool:
    '"x.y.z" 是否落在区间内。支持 >= > <= < = 与空格并置，以及 ^ 和 ~'
    if not isinstance(区间,str) or 区间.strip()=='':
        return False
    当前=解析语义版本(版本)
    if 当前 is None:
        return False
    剩余=区间.strip()
    #从左往右吃运算符，^ ~ 与比较符都可以并置。
    while 剩余!='':
        剩余=剩余.lstrip()
        if 剩余=='':
            break
        if 剩余[0] in '^~':#插入符与波浪号
            符号=剩余[0]
            剩余=剩余[1:].lstrip()
            片段,剩余=_取版本片段(剩余)
            下界=解析语义版本(片段)
            if 下界 is None:
                return False
            序当前=_版本序(当前)
            序下界=_版本序(下界)
            if 序当前<序下界:
                return False
            if 符号=='^':#主版本不升，0.x 时看次版本
                if 下界[0]!=0:
                    上界=(下界[0]+1,0,0,'')
                elif 下界[1]!=0:
                    上界=(0,下界[1]+1,0,'')
                else:
                    上界=(0,0,下界[2]+1,'')
            else:#~ 只锁次版本
                上界=(下界[0],下界[1]+1,0,'')
            if 序当前>=_版本序(上界):
                return False
            continue
        #比较符按最长匹配；认不出的符号视为无效区间。
        符号=''
        for 候选 in ('>=','<=','==','!=','~=','>','<','='):#最长优先
            if 剩余.startswith(候选):
                符号=候选
                剩余=剩余[len(候选):].lstrip()
                break
        片段,剩余=_取版本片段(剩余)
        目标=解析语义版本(片段)
        if 目标 is None:
            return False
        序当前=_版本序(当前)
        序目标=_版本序(目标)
        if 符号 in ('>=','') and 序当前<序目标:
            return False
        if 符号 in ('>',) and 序当前<=序目标:
            return False
        if 符号 in ('<=',) and 序当前>序目标:
            return False
        if 符号 in ('<',) and 序当前>=序目标:
            return False
        if 符号 in ('==','=') and 序当前!=序目标:
            return False
        if 符号=='!=' and 序当前==序目标:
            return False
        if 符号=='~=':#末段不升
            if 序当前<序目标:
                return False
            if 目标[0]!=0:
                上界=(目标[0]+1,0,0,'')
            else:
                上界=(0,目标[1]+1,0,'')
            if 序当前>=_版本序(上界):
                return False
        if 符号 not in ('>=','<=','>','<','==','=','!=','~=',''):
            return False#区间里混入无法识别的东西
    return True

def _取版本片段(文本:str)->tuple:
    '取开头的版本数字段，返回 (片段,余下)'
    匹配=re.match(r'[0-9][0-9A-Za-z.+-]*',文本)
    if 匹配 is None:
        return '',文本
    return 匹配.group(0),文本[匹配.end():]

def _版本序(版本元组:tuple)->tuple:
    '排序键。预发布版本排在正式版本之前'
    主,次,补,预发布=版本元组
    return (主,次,补,0 if 预发布!='' else 1,预发布)

def 获取dsh运行时版本()->str:
    '读本包 pyproject.toml 的 version。读不到就抛'
    根=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))#源码 的上一级
    清单路径=os.path.join(根,'pyproject.toml')
    文件=open(清单路径,'rb')
    try:
        解析=tomllib.loads(文件.read().decode('utf-8'))
    finally:
        文件.close()
    项目=解析.get('project')
    值=项目.get('version') if isinstance(项目,dict) else None
    if not isinstance(值,str) or 解析语义版本(值) is None:
        raise 启动错误('pyproject.toml 的 version 不是语义版本：'+str(值))
    return 值

def 兼容要求(要求表:object)->dict:
    '从依赖要求里挑出对本运行时的要求。键是发行名，值是范围'
    if not isinstance(要求表,list):
        return {}
    未满足={}
    for 要求 in 要求表:
        if not isinstance(要求,str):
            continue
        匹配=要求名形态.match(要求.strip())
        if 匹配 is None:
            continue
        名=匹配.group(1).lower().replace('_','-')
        if 名!=兼容发行名:
            continue
        未满足[匹配.group(1)]=匹配.group(2).strip()
    return 未满足

def 评估插件兼容(清单:object,豁免:dict|None=None,运行时版本:str|None=None)->dict|None:
    """按 Requires-Dist 里的 pydsh 要求判断插件是否满足本运行时。全部满足返回 None。
    清单是 dict，键 requires 是 PEP 508 要求列表"""
    if 豁免 is None:
        豁免={}
    if 运行时版本 is None:
        运行时版本=获取dsh运行时版本()
    if 解析语义版本(运行时版本) is None:
        raise 启动错误(f'无效的 dsh 运行时版本：{运行时版本}')
    要求=兼容要求(清单.get('requires') if isinstance(清单,dict) else None)
    未满足={}
    for 名,区间 in 要求.items():
        if not 满足版本区间(运行时版本,区间):
            未满足[名]=区间
    if len(未满足)==0:
        return None
    名称=清单['name'] if isinstance(清单,dict) and isinstance(清单.get('name'),str) else None
    版本=清单['version'] if isinstance(清单,dict) and isinstance(清单.get('version'),str) else None
    if 名称 is None or 版本 is None:
        raise 启动错误('插件清单在要求未满足时必须给出 name 与 version')
    键=名称+'@'+版本
    免除列表=豁免.get(键) or []
    return {
        'name':名称,'version':版本,'runtimeVersion':运行时版本,
        'requirements':未满足,'exempted':运行时版本 in 免除列表,
    }

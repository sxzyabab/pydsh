'一个文件差异画出来的行、左右配对，以及块之间折叠的未变更行'
from __future__ import annotations
__all__=['展开块行','配对分栏行','切开文本行','判断块吻合','切出差异段','统计画出的行数']


def 去掉行尾回车(文本:str)->str:
    'CRLF 的回车不画出来'
    if 文本.endswith('\r'):
        return 文本[:-1]
    return 文本


def 展开块行(差异块:dict)->list:
    '给块里的行编号。缺换行标记不是一行'
    旧号=差异块['oldStart']
    新号=差异块['newStart']
    行表=[]
    for 文本 in 差异块['lines']:
        记号=文本[:1]
        内容=去掉行尾回车(文本[1:])
        if 记号=='+':
            行表.append({'kind':'add','old':None,'new':新号,'text':内容})
            新号=新号+1
        elif 记号=='-':
            行表.append({'kind':'del','old':旧号,'new':None,'text':内容})
            旧号=旧号+1
        elif 记号!='\\':
            行表.append({'kind':'context','old':旧号,'new':新号,'text':内容})
            旧号=旧号+1
            新号=新号+1
    return 行表


def 配对分栏行(行表:list)->list:
    '一段删除旁边排上紧跟的新增。上下文两侧都有'
    配对=[]
    删除=[]
    新增=[]

    def 冲掉():
        '把攒下的删除和新增并成行'
        长度=max(len(删除),len(新增))
        下标=0
        while 下标<长度:
            左侧=删除[下标] if 下标<len(删除) else None
            右侧=新增[下标] if 下标<len(新增) else None
            配对.append({'left':左侧,'right':右侧})
            下标=下标+1
        删除.clear()
        新增.clear()

    for 当前行 in 行表:
        if 当前行['kind']=='del':
            if len(新增)>0:
                冲掉()
            删除.append({'kind':'del','no':当前行['old'],'text':当前行['text']})
        elif 当前行['kind']=='add':
            新增.append({'kind':'add','no':当前行['new'],'text':当前行['text']})
        else:
            冲掉()
            配对.append({
                'left':{'kind':'context','no':当前行['old'],'text':当前行['text']},
                'right':{'kind':'context','no':当前行['new'],'text':当前行['text']},
            })
    冲掉()
    return 配对


def 切开文本行(文本:str)->list:
    '按补丁的行号切开。末尾换行不再多出一行'
    行表=文本.split('\n')
    if len(行表)>0 and 行表[-1]=='':
        行表.pop()
    return 行表


def 判断块吻合(行表:list,块表:list)->bool:
    '上下文和新增行都在它的行号上，才算还是这份差异的新侧'
    for 差异块 in 块表:
        位置=差异块['newStart']-1
        for 行文本 in 差异块['lines']:
            记号=行文本[:1]
            if 记号 in ('-','\\'):
                continue
            if 位置>=len(行表) or 行表[位置]!=行文本[1:]:
                return False
            位置=位置+1
    return True


def 判断新侧到尾(差异块:dict)->bool:
    '缺换行标记跟在新侧行后面，说明块已经到文件尾'
    先前='-'
    for 行文本 in 差异块['lines']:
        if 行文本.startswith('\\') and not 先前.startswith('-'):
            return True
        先前=行文本
    return False


def 切出差异段(文件:dict,行表:list|None,展开:set)->list:
    '块之间的未变更行收成一条。展开之后从新侧文本画出来'
    段表=[]
    累计行=[]

    def 冲掉():
        '有行才收成一段'
        if len(累计行)>0:
            段表.append({'kind':'rows','rows':list(累计行)})
            累计行.clear()

    def 间隙(序号:int,起始行:int,结束行:int|None,偏移:int):
        '未变更的新侧行。长度还不知道时结束行是 None'
        if 行表 is not None and 结束行 is not None and 序号 in 展开:
            下标=0
            for 文本 in 行表[起始行-1:结束行]:
                累计行.append({'kind':'context','old':起始行+下标+偏移,'new':起始行+下标,'text':去掉行尾回车(文本)})
                下标=下标+1
            return
        冲掉()
        段表.append({'kind':'gap','index':序号,'count':None if 结束行 is None else 结束行-起始行+1})

    新尾=0
    旧尾=0
    序号=0
    for 差异块 in 文件['hunks']:
        if 差异块['newStart']-1>新尾:
            间隙(序号,新尾+1,差异块['newStart']-1,差异块['oldStart']-差异块['newStart'])
        累计行.extend(展开块行(差异块))
        新尾=差异块['newStart']+差异块['newLines']-1
        旧尾=差异块['oldStart']+差异块['oldLines']-1
        序号=序号+1
    if len(文件['hunks'])>0 and 文件['status'] not in ('added','deleted') and not 判断新侧到尾(文件['hunks'][-1]):
        if 行表 is None:
            间隙(len(文件['hunks']),新尾+1,None,旧尾-新尾)
        elif len(行表)>新尾:
            间隙(len(文件['hunks']),新尾+1,len(行表),旧尾-新尾)
    冲掉()
    return 段表


def 统计画出的行数(文件:dict)->int:
    '块里要画的上下文、新增和删除行数'
    计数=0
    for 差异块 in 文件['hunks']:
        for 行文本 in 差异块['lines']:
            if not 行文本.startswith('\\'):
                计数=计数+1
    return 计数

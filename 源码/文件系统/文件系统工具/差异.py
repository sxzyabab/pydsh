'写与编辑的结果时上下文 diff 呈现'
import difflib
from dataclasses import dataclass as 数据类

@数据类(frozen=True)
class 文件差异:
    '一个 hunk 的展示差异。纯插入时旧文本是 None'
    路径:str
    旧文本:object
    新文本:str

差异上下文=3#每个已应用 hunk 两侧展示的上下文行数

def 计算块差异(路径,之前,之后):
    '每个 hunk 一张差异，两侧带上下文行。纯插入时 oldText 为 None，文本相同则返回空列表。'
    旧行=之前.splitlines()
    新行=之后.splitlines()
    匹配=difflib.SequenceMatcher(a=旧行,b=新行,autojunk=False)
    差异列表=[]
    for 组 in 匹配.get_grouped_opcodes(差异上下文):
        旧侧=[]
        新侧=[]
        for 标记,旧起,旧止,新起,新止 in 组:
            if 标记=='equal':
                旧侧.extend(旧行[旧起:旧止])
                新侧.extend(新行[新起:新止])
            elif 标记=='replace':
                旧侧.extend(旧行[旧起:旧止])
                新侧.extend(新行[新起:新止])
            elif 标记=='delete':
                旧侧.extend(旧行[旧起:旧止])
            elif 标记=='insert':
                新侧.extend(新行[新起:新止])
        差异列表.append(文件差异(
            路径,
            '\n'.join(旧侧) if len(旧侧)>0 else None,#纯插入时 oldText 为 None
            '\n'.join(新侧),
        ))
    return 差异列表

def 是否文件差异(差异记录):
    '从不透明 meta 收窄：path 与 newText 必须是字符串，oldText 可以缺席。'
    if not isinstance(差异记录,dict):
        return False
    路径=差异记录['path'] if 'path' in 差异记录 else None
    旧文本=差异记录['oldText'] if 'oldText' in 差异记录 else None
    新文本=差异记录['newText'] if 'newText' in 差异记录 else None
    return isinstance(路径,str) and (旧文本 is None or isinstance(旧文本,str)) and isinstance(新文本,str)

def 从元数据获取差异(元数据):
    '把现场或回放元数据收窄为非空 diff。畸形时返回 None，回放不抛错。'
    if not isinstance(元数据,dict):
        return None
    差异列表=元数据['diffs'] if 'diffs' in 元数据 else None
    if (not isinstance(差异列表,list)) or len(差异列表)==0:
        return None
    for 差异项 in 差异列表:
        if not 是否文件差异(差异项):
            return None
    return 差异列表

def 从元数据获取路径(元数据):
    '即使没有 diff hunk，也读出这次操作记下的路径'
    if not isinstance(元数据,dict):#旧数据或畸形
        return None
    路径=元数据['path'] if 'path' in 元数据 else None
    if not isinstance(路径,str) or len(路径)==0:
        return None
    return 路径

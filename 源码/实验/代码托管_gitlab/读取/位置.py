'差异注释在文件补丁上的行位'
from __future__ import annotations
import hashlib,re

__all__=['文本位置']

块头=re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')

def 解析块(差异:str)->list:
    '从统一差异拆出 hunk 列表；解析失败返回 None'
    行表=差异.splitlines()
    块表=[]
    序号=0
    while 序号<len(行表):
        匹配=块头.match(行表[序号])
        if 匹配 is None:
            序号+=1
            continue
        旧起=int(匹配.group(1))
        旧数=int(匹配.group(2) or '1')
        新起=int(匹配.group(3))
        新数=int(匹配.group(4) or '1')
        序号+=1
        块行=[]
        while 序号<len(行表) and not 行表[序号].startswith('@@ '):
            块行.append(行表[序号])
            序号+=1
        块表.append({'oldStart':旧起,'oldLines':旧数,'newStart':新起,'newLines':新数,'lines':块行})
    return 块表

def 找行(差异:str,侧:str,行号:int,摘要:str)->dict|None:
    '在补丁一侧找到行号对应的两边行号'
    #行号非法或拆不出 hunk 就没有位置
    if 行号<1:
        return None
    块表=解析块(差异)
    if 块表 is None:
        return None
    def 做成(种类:str|None,旧位:int,新位:int)->dict:
        return {
            'type':种类,
            'old_line':None if 种类=='new' else 旧位,
            'new_line':None if 种类=='old' else 新位,
            'line_code':摘要+'_'+str(旧位)+'_'+str(新位),
        }
    #在每个 hunk 里按加减号走到目标行
    偏移=0
    for 块 in 块表:
        旧位=块['oldStart']-1 if 块['oldLines']==0 else 块['oldStart']
        新位=块['newStart']-1 if 块['newLines']==0 else 块['newStart']
        起点=新位 if 侧=='R' else 旧位
        if 行号<起点:
            break
        for 文本 in 块['lines']:
            if 文本.startswith('+'):
                if 侧=='R' and 新位==行号:
                    return 做成('new',旧位,新位)
                新位+=1
            elif 文本.startswith('-'):
                if 侧=='L' and 旧位==行号:
                    return 做成('old',旧位,新位)
                旧位+=1
            elif not 文本.startswith('\\'):
                if (新位 if 侧=='R' else 旧位)==行号:
                    return 做成(None,旧位,新位)
                旧位+=1
                新位+=1
        偏移=新位-旧位
    #块外的行按最后一块留下的偏移推
    if 侧=='R':
        return 做成(None,行号-偏移,行号)
    return 做成(None,行号,行号+偏移)

def 文本位置(版本:dict,文件:dict,评论:dict)->dict|None:
    '评论行位收成 GitLab position；对不上返回 None'
    摘要=hashlib.sha1(文件['newPath'].encode('utf-8')).hexdigest()
    终点=找行(文件['diff'],评论['side'],评论['endLine'],摘要)
    if 评论['startLine']==评论['endLine']:
        起点=终点
    else:
        起点=找行(文件['diff'],评论['side'],评论['startLine'],摘要)
    if 终点 is None or 起点 is None:
        return None
    结果={
        'position_type':'text',
        'base_sha':版本['base'],
        'start_sha':版本['start'],
        'head_sha':版本['head'],
        'old_path':文件['oldPath'],
        'new_path':文件['newPath'],
        'old_line':终点['old_line'],
        'new_line':终点['new_line'],
    }
    if 评论['startLine']!=评论['endLine']:
        结果['line_range']={'start':起点,'end':终点}
    return 结果

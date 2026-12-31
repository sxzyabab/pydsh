'差异注释在文件补丁上的行位'
from __future__ import annotations
lazy import re

__all__=['位置工具']

块头=re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')


class 位置工具:
    '在统一差异一侧按行号找两边行号'

    @staticmethod
    def 找行(差异:str,侧:str,行号:int,摘要:str)->dict|None:
        '在补丁一侧找到行号对应的两边行号'
        if 行号<1:
            return None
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
        def 做成(种类:str|None,旧位:int,新位:int)->dict:
            return {
                'type':种类,
                'old_line':None if 种类=='new' else 旧位,
                'new_line':None if 种类=='old' else 新位,
                'line_code':摘要+'_'+str(旧位)+'_'+str(新位),
            }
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
        if 侧=='R':
            return 做成(None,行号-偏移,行号)
        return 做成(None,行号,行号+偏移)

'两侧整文件文本的逐行对比；超时后退化为整文件替换'
from __future__ import annotations
lazy import difflib
lazy from dataclasses import dataclass
lazy from concurrent.futures import ThreadPoolExecutor as 线程池,TimeoutError as 期货超时#带超时的对比线程
lazy from ..支撑.类型 import 差异块
__all__=['对比工具']

上下文行数=3#统一差异默认上下文行数

@dataclass(frozen=True)
class 文本对比:
    '差异块、是否因超时改成整文件替换，以及增减行数'
    块表:tuple
    粗糙:bool
    增加:int
    删除:int

class 对比工具:
    '两侧整文件文本的换行补齐、分行与逐行对比'

    @staticmethod
    def 补末换行(文本:str)->str:
        '补上末尾换行，使末行只按内容比较；空文本为零行'
        return 文本 if 文本=='' or 文本.endswith('\n') else 文本+'\n'

    @staticmethod
    def 行列表(文本:str)->list:
        '已终止文本的内容行；空文本为零行'
        return [] if 文本=='' else 文本[0:-1].split('\n')

    @staticmethod
    def 对比文本(之前:str|None,之后:str|None,超时毫秒:int)->文本对比:
        '逐行对比两侧文本；某侧 None 表示文件不存在；超时则粗糙替换'
        旧文本=对比工具.补末换行('' if 之前 is None else 之前)
        新文本=对比工具.补末换行('' if 之后 is None else 之后)
        粗糙=False
        try:
            with 线程池(max_workers=1) as 池:
                未来=池.submit(计算补丁,旧文本,新文本)
                块表=未来.result(timeout=超时毫秒/1000.0)
        except 期货超时:
            粗糙=True
            旧行=对比工具.行列表(旧文本)
            新行=对比工具.行列表(新文本)
            正文=['-'+文本行 for 文本行 in 旧行]+['+'+文本行 for 文本行 in 新行]
            块表=(差异块(1,len(旧行),1,len(新行),tuple(正文)),)
        新增=0
        删除=0
        for 一块 in 块表:
            for 文本行 in 一块.行表:
                if 文本行.startswith('+'):
                    新增+=1
                elif 文本行.startswith('-'):
                    删除+=1
        return 文本对比(块表,粗糙,新增,删除)

def 计算补丁(旧文本:str,新文本:str)->tuple:
    '按行生成带三行上下文的统一差异块；两侧相同则空表'
    #两侧行相同就没有差异块
    旧行=对比工具.行列表(旧文本)
    新行=对比工具.行列表(新文本)
    if 旧行==新行:
        return ()
    #按三行上下文分组，前缀用空格、减号或加号
    匹配=difflib.SequenceMatcher(a=旧行,b=新行,autojunk=False)
    块表=[]
    for 组 in 匹配.get_grouped_opcodes(上下文行数):
        正文=[]
        旧计数=0
        新计数=0
        for 标记,旧起,旧止,新起,新止 in 组:
            if 标记=='equal':
                for 文本行 in 旧行[旧起:旧止]:
                    正文.append(' '+文本行)
                旧计数+=旧止-旧起
                新计数+=新止-新起
            elif 标记=='replace':
                for 文本行 in 旧行[旧起:旧止]:
                    正文.append('-'+文本行)
                for 文本行 in 新行[新起:新止]:
                    正文.append('+'+文本行)
                旧计数+=旧止-旧起
                新计数+=新止-新起
            elif 标记=='delete':
                for 文本行 in 旧行[旧起:旧止]:
                    正文.append('-'+文本行)
                旧计数+=旧止-旧起
            elif 标记=='insert':
                for 文本行 in 新行[新起:新止]:
                    正文.append('+'+文本行)
                新计数+=新止-新起
        #统一差异行号从 1 起，空的一侧不前移
        旧起始下标=组[0][1]
        新起始下标=组[0][3]
        旧起始=旧起始下标+1 if 旧计数>0 else (1 if 旧起始下标==0 else 旧起始下标)
        新起始=新起始下标+1 if 新计数>0 else (1 if 新起始下标==0 else 新起始下标)
        块表.append(差异块(旧起始,旧计数,新起始,新计数,tuple(正文)))
    return tuple(块表)


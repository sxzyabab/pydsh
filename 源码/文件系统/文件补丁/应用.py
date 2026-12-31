'把已解析的 hunk 应用到 LF 文本。不改输入，失败不抛异常'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from operator import attrgetter as 取属性
lazy from .解析 import 修改块,文本规范工具

@数据类(frozen=True)
class 补丁失败:
    '一处没对上的 hunk'
    修改块行号:int
    阶段:str
    搜索起点:int
    模式:tuple

@数据类(frozen=True)
class 补丁结果:
    '应用结局。成功带之后，失败带补丁失败。离开本包时组回字典'
    成功:bool
    之后:object=None
    失败:object=None

    def 转字典(自身)->dict:
        '调度按成功、之后、失败读'
        if 自身.成功:
            return {'成功':True,'之后':自身.之后}
        return {'成功':False,'失败':自身.失败.转字典()}

@数据类(frozen=True)
class 文本替换:
    '原文上的一处替换。起点是行下标'
    起点:int
    旧长:int
    新行:tuple

################################ 应用 ################################

class 补丁应用工具:
    '把有序 hunk 落到已按 LF 规范化的文本上。全部搜索都用原文，失败不交半截文本'

    @staticmethod
    def 寻找序列(行表:list,模式:tuple,起点:int,文件结束:bool)->int|None:
        '四级匹配返回第一个命中。空模式命中起点；文件结束时只看尾部那一个候选。'
        if len(模式)==0:
            return 起点
        if len(模式)>len(行表):
            return None
        最后=len(行表)-len(模式)
        第一=最后 if 文件结束 else 起点#EOF 只搜尾部
        遍次=(#四级：精确、去尾空白、去首尾空白、标点规范化。一级走完才进下一级
            None,
            文本规范工具.去尾空白,
            文本规范工具.去首尾空白,
            文本规范工具.规范标点,
        )
        for 规范 in 遍次:
            期望=模式 if 规范 is None else tuple(规范(行) for 行 in 模式)
            下标=第一
            while 下标<=最后:
                偏移=0
                命中=True
                while 偏移<len(期望):
                    原文=行表[下标+偏移]
                    if (原文 if 规范 is None else 规范(原文))!=期望[偏移]:
                        命中=False
                        break
                    偏移=偏移+1
                if 命中:
                    return 下标
                下标=下标+1
        return None

    @staticmethod
    def 应用(原文:str,修改块表:tuple)->补丁结果:
        '把有序 hunk 应用到已按 LF 规范化的文本。失败不含半截文本；非空成功结果以 LF 结尾。'
        原行=原文.split('\n')#按 LF 切，CR 是普通字符
        if len(原行)>0 and 原行[-1]=='':
            原行.pop()#丢掉 split 产生的末尾空元素
        替换表=[]
        行下标=0
        for 块 in 修改块表:
            if len(块.上下文行)>0:
                模式=块.上下文行
                找到=补丁应用工具.寻找序列(原行,模式,行下标,False)#锚点不走 EOF
                if 找到 is None:
                    return 补丁结果(False,失败=补丁失败(块.行号,'context',行下标,模式))
                行下标=找到+1
            if len(块.旧行)==0:
                if len(原行)>0 and 原行[-1]=='':
                    插入点=len(原行)-1
                else:
                    插入点=len(原行)
                替换表.append(文本替换(插入点,0,块.新行))
                continue#纯插入不推进游标
            模式=块.旧行
            新行=块.新行
            找到=补丁应用工具.寻找序列(原行,模式,行下标,块.文件结束)
            if 找到 is None and len(模式)>0 and 模式[-1]=='':#末行空哨兵可丢掉再试
                模式=模式[:-1]
                if len(新行)>0 and 新行[-1]=='':
                    新行=新行[:-1]
                找到=补丁应用工具.寻找序列(原行,模式,行下标,块.文件结束)
            if 找到 is None:
                return 补丁结果(False,失败=补丁失败(块.行号,'oldLines',行下标,块.旧行))#报告原始模式
            替换表.append(文本替换(找到,len(模式),新行))
            行下标=找到+len(模式)
        替换表.sort(key=取属性('起点'))#起点相同时保持补丁顺序
        行=原行
        for 替换 in reversed(替换表):#从后往前，前面的下标不变
            行=行[:替换.起点]+list(替换.新行)+行[替换.起点+替换.旧长:]
        if len(行)==0 or 行[-1]!='':
            行.append('')#连接后以 LF 结尾
        return 补丁结果(True,之后='\n'.join(行))

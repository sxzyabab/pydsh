'把已解析的 hunk 应用到 LF 文本。不改输入，失败不抛异常'
from dataclasses import dataclass as 数据类
from operator import attrgetter as 取属性

@数据类(frozen=True)
class 补丁失败:
    '一处没对上的 hunk。交给别的包时再组回原键'
    修改块行号:int
    阶段:str
    搜索起点:int
    模式:list

    def 成字典(自身):
        '调度仍按这些键读失败'
        return {
            '修改块行号':自身.修改块行号,
            '阶段':自身.阶段,
            '搜索起点':自身.搜索起点,
            '模式':自身.模式,
        }

@数据类(frozen=True)
class 补丁结果:
    '应用结局。成功带之后，失败带补丁失败。离开本包时组回字典'
    成功:bool
    之后:object=None
    失败:object=None

    def 成字典(自身):
        '调度按成功、之后、失败读'
        if 自身.成功:
            return {'成功':True,'之后':自身.之后}
        return {'成功':False,'失败':自身.失败.成字典()}

@数据类(frozen=True)
class 文本替换:
    '原文上的一处替换。起点是行下标'
    起点:int
    旧长:int
    新行:list

def 是空白(字符):
    'Unicode White_Space。不含 BOM'
    return 字符.isspace()

def 去空白(文本,去开头):
    '按需要去掉开头空白，始终去掉结尾空白'
    起点=0
    终点=len(文本)
    if 去开头:
        while 起点<终点 and 是空白(文本[起点]):
            起点=起点+1
    while 终点>起点 and 是空白(文本[终点-1]):
        终点=终点-1
    return 文本[起点:终点]

def 规范标点(文本):
    '去首尾空白后，把若干 Unicode 标点换成 ASCII'
    文本=去空白(文本,True)
    结果=[]
    for 字符 in 文本:
        码点=ord(字符)
        if 0x2010<=码点<=0x2015 or 码点==0x2212:#各种横线
            结果.append('-')
        elif 0x2018<=码点<=0x201B:#单引号
            结果.append("'")
        elif 0x201C<=码点<=0x201F:#双引号
            结果.append('"')
        elif 码点==0x00A0 or 0x2002<=码点<=0x200A or 码点 in (0x202F,0x205F,0x3000):#各种空格
            结果.append(' ')
        else:
            结果.append(字符)
    return ''.join(结果)

def 寻找序列(行表,模式,起点,文件结束):
    '四级匹配返回第一个命中。空模式命中起点；文件结束时只看尾部那一个候选。'
    if len(模式)==0:
        return 起点
    if len(模式)>len(行表):
        return None
    最后=len(行表)-len(模式)
    第一=最后 if 文件结束 else 起点#EOF 只搜尾部
    遍次=(#四级：精确、去尾空白、去首尾空白、标点规范化。一级走完才进下一级
        (None,()),
        (去空白,(False,)),
        (去空白,(True,)),
        (规范标点,()),
    )
    for 规范,参数 in 遍次:
        期望=[行 if 规范 is None else 规范(行,*参数) for 行 in 模式]
        下标=第一
        while 下标<=最后:
            偏移=0
            命中=True
            while 偏移<len(期望):
                原文=行表[下标+偏移]
                if (原文 if 规范 is None else 规范(原文,*参数))!=期望[偏移]:
                    命中=False
                    break
                偏移=偏移+1
            if 命中:
                return 下标
            下标=下标+1
    return None

def 应用修改块(原文,修改块表):
    '把有序 hunk 应用到已按 LF 规范化的文本。失败不含半截文本；非空成功结果以 LF 结尾。'
    原行=原文.split('\n')#按 LF 切，CR 是普通字符
    if len(原行)>0 and 原行[-1]=='':
        原行.pop()#丢掉 split 产生的末尾空元素
    替换表=[]
    行下标=0
    for 修改块 in 修改块表:
        if '上下文' in 修改块:
            模式=[修改块['上下文']]
            找到=寻找序列(原行,模式,行下标,False)#锚点不走 EOF
            if 找到 is None:
                return 补丁结果(False,失败=补丁失败(修改块['行号'],'context',行下标,模式)).成字典()
            行下标=找到+1
        if len(修改块['旧行'])==0:
            if len(原行)>0 and 原行[-1]=='':
                插入点=len(原行)-1
            else:
                插入点=len(原行)
            替换表.append(文本替换(插入点,0,修改块['新行']))
            continue#纯插入不推进游标
        模式=list(修改块['旧行'])
        新行=list(修改块['新行'])
        找到=寻找序列(原行,模式,行下标,修改块['文件结束'])
        if 找到 is None and len(模式)>0 and 模式[-1]=='':#末行空哨兵可丢掉再试
            模式=模式[:-1]
            if len(新行)>0 and 新行[-1]=='':
                新行=新行[:-1]
            找到=寻找序列(原行,模式,行下标,修改块['文件结束'])
        if 找到 is None:
            return 补丁结果(False,失败=补丁失败(
                修改块['行号'],'oldLines',行下标,list(修改块['旧行']),
            )).成字典()#报告原始模式
        替换表.append(文本替换(找到,len(模式),新行))
        行下标=找到+len(模式)
    替换表.sort(key=取属性('起点'))#起点相同时保持补丁顺序
    行=原行
    for 替换 in reversed(替换表):#从后往前，前面的下标不变
        行=行[:替换.起点]+list(替换.新行)+行[替换.起点+替换.旧长:]
    if len(行)==0 or 行[-1]!='':
        行.append('')#连接后以 LF 结尾
    return 补丁结果(True,之后='\n'.join(行)).成字典()

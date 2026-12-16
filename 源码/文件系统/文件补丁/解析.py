'Codex 风格补丁解析。只看字符串，不碰文件系统'
import re
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from .异常 import 补丁解析错误

@数据类(frozen=True)
class 源行:
    '补丁里的一行。行号按原始输入，含被剥掉的包装'

@数据类(frozen=True)
class 源行:
    '补丁里的一行。行号按原始输入，含被剥掉的包装'
    文本:str
    行号:int

@数据类(frozen=True)
class 修改块:
    '一个 hunk。上下文缺席时是 None'
    行号:int
    旧行:list
    新行:list
    文件结束:bool
    上下文:object=None

@数据类(frozen=True)
class 补丁操作:
    '一个文件操作。删除没有内容；更新的移动到缺席时是 None'
    种类:str
    路径:str
    行号:int
    内容:object=None
    修改块:object=None
    移动到:object=None

开始标记='*** Begin Patch'
结束标记='*** End Patch'
文件结束标记='*** End of File'
移动标记='*** Move to: '
新增标记='*** Add File: '
删除标记='*** Delete File: '
更新标记='*** Update File: '

def 是空白(字符):
    'Unicode White_Space。不含 BOM'
    return 字符.isspace()

def 去尾空白(文本):
    '去掉末尾空白，保留内容空白'
    终点=len(文本)
    while 终点>0 and 是空白(文本[终点-1]):
        终点=终点-1
    return 文本[:终点]

def 去首尾空白(文本):
    '去掉两端空白'
    起点=0
    while 起点<len(文本) and 是空白(文本[起点]):
        起点=起点+1
    return 去尾空白(文本[起点:])

def 补丁行(补丁):
    '按原始输入行号列出有效行。字面量 EOF 包装会剥掉；缺 Begin 或 End 时抛补丁解析错误。'
    前导长=0
    while 前导长<len(补丁) and 是空白(补丁[前导长]):
        前导长=前导长+1
    偏移=补丁[:前导长].count('\n')#前导空白里的换行，行号要算上
    正文=去首尾空白(补丁)
    行表=[]
    序号=0
    for 文本 in re.split(r'\r?\n',正文):
        行表.append(源行(文本,偏移+序号+1))
        序号=序号+1
    首行=行表[0]
    末行=行表[-1]
    if 首行.文本 in ("<<EOF","<<'EOF'",'<<"EOF"') and 末行.文本.endswith('EOF') and len(行表)>=4:
        行表=行表[1:-1]
    起点=行表[0]
    终点=行表[-1]
    if 去首尾空白(起点.文本)!=开始标记:
        raise 补丁解析错误(起点.行号,"Expected '"+开始标记+"'")
    if 去首尾空白(终点.文本)!=结束标记:
        raise 补丁解析错误(终点.行号,"Expected '"+结束标记+"'")
    结果=[]
    下标=0
    总数=len(行表)
    #Codex 会再剥一次行尾 CR，最后一行除外
    for 行 in 行表:
        if 下标<总数-1:
            结果.append(源行(re.sub(r'\r$','',行.文本),行.行号))
        else:
            结果.append(行)
        下标=下标+1
    return 结果

def 修改块为空(修改块):
    '旧行和新行都没有'
    return len(修改块.旧行)==0 and len(修改块.新行)==0

def 保证更新完整(操作,行号):
    '更新必须至少有一个非空 hunk。不是更新则放过'
    if 操作 is None or 操作.种类!='更新':
        return
    if len(操作.修改块)==0:
        raise 补丁解析错误(操作.行号,"Update for '"+操作.路径+"' requires at least one hunk")
    if 修改块为空(操作.修改块[-1]):
        raise 补丁解析错误(行号,'Update hunk must contain context, added, or removed lines')

def 新修改块(行号):
    '空 hunk，行号是标记或第一行隐式内容所在行'
    return 修改块(行号,[],[],False)

def 读更新(操作,行):
    '把一行填进当前更新。Move 只允许出现在第一个 hunk 之前。'
    文本=去尾空白(行.文本)
    当前块=操作.修改块[-1] if len(操作.修改块)>0 else None
    是标记=文本=='@@' or 文本.startswith('@@ ')
    if 当前块 is not None and 当前块.文件结束:
        if 文本=='':
            return 操作
        if not 是标记:
            raise 补丁解析错误(行.行号,"Expected '@@' after '*** End of File'")
    if 当前块 is None and 操作.移动到 is None and 文本.startswith(移动标记):
        return 替换(操作,移动到=文本[len(移动标记):])
    if 是标记:
        if 当前块 is not None and 修改块为空(当前块):
            raise 补丁解析错误(行.行号,'Update hunk must contain context, added, or removed lines')
        块=新修改块(行.行号)
        if 文本.startswith('@@ '):
            块=替换(块,上下文=文本[3:])
        操作.修改块.append(块)
        return 操作
    if 文本==文件结束标记:
        if 当前块 is not None:
            if 修改块为空(当前块):
                raise 补丁解析错误(行.行号,'Update hunk must contain context, added, or removed lines')
            操作.修改块[-1]=替换(当前块,文件结束=True)#此后只搜文件尾
        return 操作
    前缀=行.文本[0] if 行.文本!='' else ''
    if 行.文本!='' and 前缀 not in (' ','+','-'):
        raise 补丁解析错误(行.行号,"Expected a context (' '), added ('+'), removed ('-') line, or '@@'")
    块=当前块 if 当前块 is not None else 新修改块(行.行号)
    if 当前块 is None:
        操作.修改块.append(块)
    内容=行.文本[1:]#空行没有前缀，视为上下文
    if 前缀=='+':
        块.新行.append(内容)
    elif 前缀=='-':
        块.旧行.append(内容)
    else:
        块.旧行.append(内容)
        块.新行.append(内容)
    return 操作

def 解析补丁(补丁):
    '解析完整补丁为有序操作。空补丁给空列表，语法错误抛补丁解析错误。'
    行表=补丁行(补丁)
    操作表=[]
    已结束=False
    for 行 in 行表[1:]:#跳过 Begin
        操作=操作表[-1] if len(操作表)>0 else None
        if 操作 is not None and 操作.种类=='更新' and 行 is not 行表[-1]:#更新正文只去尾，避免吃掉行首上下文空格
            标记文本=去尾空白(行.文本)
        else:
            标记文本=去首尾空白(行.文本)
        if 已结束 and 行 is not 行表[-1]:
            if 去首尾空白(行.文本)!='':
                raise 补丁解析错误(行.行号,"Unexpected content after '"+结束标记+"'")
            continue
        if 标记文本==结束标记:
            保证更新完整(操作,行.行号)
            已结束=True
        elif 标记文本.startswith(新增标记):
            保证更新完整(操作,行.行号)
            操作表.append(补丁操作('新增',标记文本[len(新增标记):],行.行号,内容=''))
        elif 标记文本.startswith(删除标记):
            保证更新完整(操作,行.行号)
            操作表.append(补丁操作('删除',标记文本[len(删除标记):],行.行号))
        elif 标记文本.startswith(更新标记):
            保证更新完整(操作,行.行号)
            操作表.append(补丁操作('更新',标记文本[len(更新标记):],行.行号,修改块=[]))
        elif len(操作表)==0 and 标记文本.startswith('*** Environment ID:'):
            raise 补丁解析错误(行.行号,'Environment ID headers are unsupported; the caller selects the filesystem provider')
        elif 操作 is not None and 操作.种类=='新增' and 行.文本.startswith('+'):
            操作表[-1]=替换(操作,内容=操作.内容+行.文本[1:]+'\n')#新增行一律补 LF
        elif 操作 is not None and 操作.种类=='更新':
            操作表[-1]=读更新(操作,行)
        else:
            raise 补丁解析错误(行.行号,'Expected an Add File, Delete File, or Update File header; added content must start with +')
    #别的包仍读原来的键
    交出=[]
    for 操作 in 操作表:
        if 操作.种类=='新增':
            交出.append({'种类':'新增','路径':操作.路径,'行号':操作.行号,'内容':操作.内容})
        elif 操作.种类=='删除':
            交出.append({'种类':'删除','路径':操作.路径,'行号':操作.行号})
        else:
            块表=[]
            for 块 in 操作.修改块:
                一项={'行号':块.行号,'旧行':块.旧行,'新行':块.新行,'文件结束':块.文件结束}
                if 块.上下文 is not None:
                    一项['上下文']=块.上下文
                块表.append(一项)
            记录={'种类':'更新','路径':操作.路径,'行号':操作.行号,'修改块':块表}
            if 操作.移动到 is not None:
                记录['移动到']=操作.移动到
            交出.append(记录)
    return 交出

'Codex 风格补丁解析。只看字符串，不碰文件系统'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from dataclasses import replace as 替换
lazy from .异常 import 补丁解析错误

开始标记='*** Begin Patch'
结束标记='*** End Patch'
文件结束标记='*** End of File'
移动标记='*** Move to: '
新增标记='*** Add File: '
删除标记='*** Delete File: '
更新标记='*** Update File: '
字面量包装开头=('<<EOF',"<<'EOF'",'<<"EOF"')#模型常把整段补丁包进字面量 heredoc，包装行不算补丁内容
空修改块提示='Update hunk must contain context, added, or removed lines'
环境标识提示='Environment ID headers are unsupported; the caller selects the filesystem provider'
未知头部提示='Expected an Add File, Delete File, or Update File header; added content must start with +'

################################ 空白与标点 ################################

class 文本规范工具:
    '补丁解析与匹配共用的空白与标点判据'

    @staticmethod
    def 是空白(字符:str)->bool:
        'Unicode White_Space。不含 BOM'
        return 字符.isspace()

    @staticmethod
    def 去尾空白(文本:str)->str:
        '去掉末尾空白，保留内容空白'
        终点=len(文本)
        while 终点>0 and 文本规范工具.是空白(文本[终点-1]):
            终点=终点-1
        return 文本[:终点]

    @staticmethod
    def 去首尾空白(文本:str)->str:
        '去掉两端空白'
        起点=0
        while 起点<len(文本) and 文本规范工具.是空白(文本[起点]):
            起点=起点+1
        return 文本规范工具.去尾空白(文本[起点:])

    @staticmethod
    def 规范标点(文本:str)->str:
        '去首尾空白后，把若干 Unicode 标点换成 ASCII'
        文本=文本规范工具.去首尾空白(文本)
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

################################ 值对象 ################################

@数据类(frozen=True)
class 源行:
    '补丁里的一行。行号按原始输入，含被剥掉的包装'
    文本:str
    行号:int

@数据类(frozen=True)
class 修改块:
    '一个 hunk。上下文行是 0 或 1 行的锚点，空 tuple 表示这处没有锚点'
    行号:int
    旧行:tuple
    新行:tuple
    文件结束:bool
    上下文行:tuple=()

    def 转字典(自身)->dict:
        '交给别的包时组回原来的键。没有锚点就不写这个键'
        一项={'行号':自身.行号,'旧行':list(自身.旧行),
            '新行':list(自身.新行),'文件结束':自身.文件结束}
        if len(自身.上下文行)>0:
            一项['上下文']=自身.上下文行[0]
        return 一项

    @classmethod
    def 从原始(类,原始:dict)->修改块:
        '从别的包传来的 hunk 字典构造。锚点键在就收成一行锚点'
        旧行=tuple(原始['旧行'])
        新行=tuple(原始['新行'])
        上下文行=(原始['上下文'],) if '上下文' in 原始 else ()
        return 类(原始['行号'],旧行,新行,原始['文件结束'],上下文行)

@数据类(frozen=True)
class 新增操作:
    '新增一个文件。内容是已拼好的整段文本'
    路径:str
    行号:int
    内容:str
    种类:str='新增'

    def 转字典(自身)->dict:
        '交给仍按字典读的消费方'
        return {'路径':自身.路径,'行号':自身.行号,'内容':自身.内容,'种类':自身.种类}

@数据类(frozen=True)
class 删除操作:
    '删除一个文件，没有内容'
    路径:str
    行号:int
    种类:str='删除'

    def 转字典(自身)->dict:
        '交给仍按字典读的消费方'
        return {'路径':自身.路径,'行号':自身.行号,'种类':自身.种类}

@数据类(frozen=True)
class 更新操作:
    '更新一个文件。移动到只在改名的补丁里出现'
    路径:str
    行号:int
    修改块表:tuple=()
    移动到:object=None
    种类:str='更新'

    def 转字典(自身)->dict:
        '交给别的包时组回原来的键。移动到缺席就不写这个键'
        记录={'种类':'更新','路径':自身.路径,'行号':自身.行号,
            '修改块':[块.转字典() for 块 in 自身.修改块表]}
        if 自身.移动到 is not None:
            记录['移动到']=自身.移动到
        return 记录

################################ 解析 ################################

class 修改块草稿:
    '解析途中的 hunk。行表逐行追加，收束时才冻成不可变的 修改块'

    def __init__(自身,行号:int):
        '空 hunk，行号是标记或第一行隐式内容所在行'
        自身.行号=行号
        自身.旧行=[]
        自身.新行=[]
        自身.文件结束=False
        自身.上下文行=()

    def 为空(自身)->bool:
        '旧行和新行都没有'
        return len(自身.旧行)==0 and len(自身.新行)==0

    def 收下(自身,前缀:str,内容:str):
        '按行前缀把内容收进旧行或新行。空行没有前缀，按上下文处理'
        if 前缀=='+':
            自身.新行.append(内容)
        elif 前缀=='-':
            自身.旧行.append(内容)
        else:
            自身.旧行.append(内容)
            自身.新行.append(内容)

    def 冻结(自身)->修改块:
        '冻成可交出的 hunk。行表在这里才成 tuple'
        return 修改块(自身.行号,tuple(自身.旧行),tuple(自身.新行),自身.文件结束,自身.上下文行)

class 补丁解析器:
    '一份补丁的解析状态：行表、已完成的操作，以及在写的 hunk'

    def __init__(自身,补丁:str):
        '列出行，并把操作表、在写的 hunk、结束标志置空'
        自身.行表=补丁解析器.列出行(补丁)
        自身.操作表=[]
        自身.当前块=None
        自身.已结束=False

    @classmethod
    def 解析(类,补丁:str)->list:
        '解析完整补丁为有序操作。空补丁给空列表，语法错误抛补丁解析错误。'
        return 类(补丁).执行()

    @staticmethod
    def 列出行(补丁:str)->list:
        '按原始输入行号列出有效行。字面量 EOF 包装会剥掉；缺 Begin 或 End 时抛补丁解析错误。'
        前导长=0
        while 前导长<len(补丁) and 文本规范工具.是空白(补丁[前导长]):
            前导长=前导长+1
        偏移=补丁[:前导长].count('\n')#前导空白里的换行，行号要算上
        正文=文本规范工具.去首尾空白(补丁)
        行表=[]
        序号=0
        for 文本 in re.split(r'\r?\n',正文):
            行表.append(源行(文本,偏移+序号+1))
            序号=序号+1
        首行=行表[0]
        末行=行表[-1]
        if 首行.文本 in 字面量包装开头 and 末行.文本.endswith('EOF') and len(行表)>=4:
            行表=行表[1:-1]
        起点=行表[0]
        终点=行表[-1]
        if 文本规范工具.去首尾空白(起点.文本)!=开始标记:
            raise 补丁解析错误(起点.行号,"Expected '"+开始标记+"'")
        if 文本规范工具.去首尾空白(终点.文本)!=结束标记:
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

    def 收束当前块(自身):
        '把在写的 hunk 冻进最后一个更新操作。没有在写的就什么也不做'
        if 自身.当前块 is None:
            return
        操作=自身.操作表[-1]
        自身.操作表[-1]=替换(操作,修改块表=操作.修改块表+(自身.当前块.冻结(),))
        自身.当前块=None

    def 保证更新完整(自身,行号:int):
        '上一个更新操作必须至少有一个非空 hunk。别的种类放过'
        if len(自身.操作表)==0 or not isinstance(自身.操作表[-1],更新操作):
            return
        操作=自身.操作表[-1]
        if len(操作.修改块表)==0 and 自身.当前块 is None:#在写的块也算这一处 hunk
            raise 补丁解析错误(操作.行号,"Update for '"+操作.路径+"' requires at least one hunk")
        if 自身.当前块 is not None and 自身.当前块.为空():
            raise 补丁解析错误(行号,空修改块提示)
        自身.收束当前块()

    def 读更新(自身,行:源行):
        '把一行填进当前更新。Move 只允许出现在第一个 hunk 之前'
        操作=自身.操作表[-1]
        文本=文本规范工具.去尾空白(行.文本)
        当前块=自身.当前块
        是标记=文本=='@@' or 文本.startswith('@@ ')
        if 当前块 is not None and 当前块.文件结束:
            if 文本=='':
                return
            if not 是标记:
                raise 补丁解析错误(行.行号,"Expected '@@' after '*** End of File'")
        #Move 只允许出现在第一个 hunk 之前
        if 当前块 is None and len(操作.修改块表)==0 and 操作.移动到 is None and 文本.startswith(移动标记):
            自身.操作表[-1]=替换(操作,移动到=文本[len(移动标记):])
            return
        if 是标记:
            if 当前块 is not None and 当前块.为空():
                raise 补丁解析错误(行.行号,空修改块提示)
            自身.收束当前块()
            自身.当前块=修改块草稿(行.行号)
            if 文本.startswith('@@ '):
                自身.当前块.上下文行=(文本[3:],)
            return
        if 文本==文件结束标记:
            if 当前块 is not None:
                if 当前块.为空():
                    raise 补丁解析错误(行.行号,空修改块提示)
                当前块.文件结束=True#此后只搜文件尾
            return
        前缀=行.文本[0] if 行.文本!='' else ''
        if 行.文本!='' and 前缀 not in (' ','+','-'):
            raise 补丁解析错误(行.行号,"Expected a context (' '), added ('+'), removed ('-') line, or '@@'")
        if 自身.当前块 is None:
            自身.当前块=修改块草稿(行.行号)
        自身.当前块.收下(前缀,行.文本[1:])

    def 执行(自身)->list:
        '逐行走完补丁，最后把操作表按原键名交出去'
        行表=自身.行表
        for 行 in 行表[1:]:#跳过 Begin
            操作=自身.操作表[-1] if len(自身.操作表)>0 else None
            #更新正文只去尾，避免吃掉行首上下文空格
            if isinstance(操作,更新操作) and 行 is not 行表[-1]:
                标记文本=文本规范工具.去尾空白(行.文本)
            else:
                标记文本=文本规范工具.去首尾空白(行.文本)
            if 自身.已结束 and 行 is not 行表[-1]:
                if 文本规范工具.去首尾空白(行.文本)!='':
                    raise 补丁解析错误(行.行号,"Unexpected content after '"+结束标记+"'")
                continue
            if 标记文本==结束标记:
                自身.保证更新完整(行.行号)
                自身.已结束=True
            elif 标记文本.startswith(新增标记):
                自身.保证更新完整(行.行号)
                自身.操作表.append(新增操作(标记文本[len(新增标记):],行.行号,''))
            elif 标记文本.startswith(删除标记):
                自身.保证更新完整(行.行号)
                自身.操作表.append(删除操作(标记文本[len(删除标记):],行.行号))
            elif 标记文本.startswith(更新标记):
                自身.保证更新完整(行.行号)
                自身.操作表.append(更新操作(标记文本[len(更新标记):],行.行号))
            elif len(自身.操作表)==0 and 标记文本.startswith('*** Environment ID:'):
                raise 补丁解析错误(行.行号,环境标识提示)
            elif isinstance(操作,新增操作) and 行.文本.startswith('+'):
                自身.操作表[-1]=替换(操作,内容=操作.内容+行.文本[1:]+'\n')#新增行一律补 LF
            elif isinstance(操作,更新操作):
                自身.读更新(行)
            else:
                raise 补丁解析错误(行.行号,未知头部提示)
        return list(自身.操作表)


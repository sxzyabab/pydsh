'登记面向模型的字符串替换编辑工具'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import os
import sys
from dataclasses import dataclass
from ...依赖.schemastery import 数字字段,字符串字段
from ...内核.工具 import 工具定义工具
from ..文件系统 import (
    文件系统错误,路径不存在,不是普通文件,编辑未找到,编辑不唯一,
    存在观察载荷,缺失观察载荷,
)
from .异常 import 错误,收成字符串替换失败
from .变更政策 import 变更政策
from ...基础设施.通用工具 import 截断utf8字节
from ...基础设施.通用工具 import 是否整值数
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ..文件系统 import 文件系统目标,文件元数据

__all__=(
    '截断消息','默认描述','配置',
    '或许截断','匹配下标','行号列表','变更政策',
    '解析目标','要求目标可用','必填参数','格式化文件视图','列举目录',
    '查看路径','创建文件','文件内替换','文件内插入',
    '呈现编辑器调用','登记字符串替换编辑器','解析配置',
)

截断消息='<response clipped><NOTE>为节省上下文，这里只向你展示了该文件的一部分。请先用 `grep -n` 在文件内搜索，找到所需内容的行号后，再重试此工具。</NOTE>'

默认描述=(
    '用于查看、创建和编辑文件的编辑工具\n'
    '* 状态在多次命令调用以及与用户的讨论之间保持\n'
    '* 若 `path` 是文件，`view` 显示相当于 `cat -n` 的结果。若 `path` 是目录，`view` 列出最多 2 层深的非隐藏文件和目录\n'
    '* 若指定的 `path` 已经作为文件存在，则不能使用 `create` 命令\n'
    '* 若某条 `command` 产生很长的输出，输出会被截断，并标上 `<response clipped>`\n'
    '\n'
    '使用 `str_replace` 命令的说明：\n'
    '* `old_str` 参数必须与原文件中连续的一行或多行完全一致。请注意空白！\n'
    '* 若 `old_str` 在文件中不唯一，则不会执行替换。请在 `old_str` 中包含足够上下文，使它唯一\n'
    '* `new_str` 参数应包含用来替换 `old_str` 的编辑后各行'
)

配置={
    'maxOutputChars':数字字段(默认值=16_000),
    'description':字符串字段(默认值=默认描述),
}

@dataclass(frozen=True)
class 编辑器配置:
    '登记工具时用的输出上限和描述。maxOutputChars、description 在解析配置时读入'
    最大输出字符:int
    描述:str

def 或许截断(内容:str,最大输出字节:int)->str:
    '''超长输出按 UTF-8 字节截到上限，并接上截断提示。

    截断utf8字节 在未超预算时原样返回入参对象，所以用身份比较判断是否需要加提示，
    不必自己再编码一遍量长度
    '''
    截断后=截断utf8字节(内容,最大输出字节)
    return 内容 if 截断后 is 内容 else 截断后+截断消息

def 匹配下标(内容:str,搜索:str)->list:
    '搜索串每一处字面量出现的起始下标'
    下标列表=[]
    起点=0
    while (命中:=内容.find(搜索,起点))>=0:
        下标列表.append(命中)
        起点=命中+len(搜索)
    return 下标列表

def 行号列表(内容:str,下标列表:list)->list:
    '把字符下标换成 1 基行号。一次扫完，不按下标重复数'
    结果=[]
    行号=1
    游标=0
    for 下标 in 下标列表:
        行号+=内容.count('\n',游标,下标)
        游标=下标
        结果.append(行号)
    return 结果

def 解析目标(上下文:上下文,路径:str)->文件系统目标:
    '绝对路径交给文件系统解析'
    if len(路径.strip())==0:
        raise 错误('path 必须是非空字符串')
    if not os.path.isabs(路径):
        raise 错误(f'路径 {路径} 不是绝对路径，应以 / 开头。是否想写 /{路径}？')
    return 上下文.fs.解析(路径)

def 要求目标可用(上下文:上下文,目标:文件系统目标,命令:str,执行上下文:工具执行)->文件元数据:
    '''目标必须存在，且目录只允许 view。

    失败前先广播一次「不存在」的观察，让变更跟踪知道这次探测的结果
    '''
    信息=上下文.fs.状态(目标)
    if 信息 is None:
        上下文.广播('fs/observed',目标,缺失观察载荷(),执行上下文)
        raise 路径不存在(f'路径 {目标.展示路径} 不存在')
    if 信息.类型=='directory' and 命令!='view':
        raise 不是普通文件(f'路径 {目标.展示路径} 是目录，只有 view 可以用于目录')
    return 信息

def 必填参数(参数值:str|None,参数名:str,命令:str,允许空:bool=True)->str:
    '缺参数就拒绝。不允许空时，空字符串也拒绝'
    if 参数值 is None:
        raise 错误(f'命令 {命令} 缺少参数 {参数名}')
    if not 允许空 and len(参数值)==0:
        raise 错误(f'命令 {命令} 的参数 {参数名} 是空的')
    return 参数值

def 格式化文件视图(路径:str,内容:str,最大输出字符:int,视图范围:list|None=None)->str:
    '带行号的文件视图。view_range 是 1 基闭区间。'
    全部行=内容.split('\n')
    总行数=len(全部行)
    起始行,结束行=1,总行数
    if 视图范围 is not None:
        if len(视图范围)!=2 or any(isinstance(项,bool) or not isinstance(项,int) for 项 in 视图范围):
            raise 错误('view_range 必须是两个整数')
        起始行,结束行=视图范围
        #结束行为 -1 表示到文件末尾；其余情况必须落在文件范围内且不倒序
        if 起始行<1 or 起始行>总行数:
            raise 错误(f'view_range {视图范围} 的起始行 {起始行} 超出文件行范围 [1, {总行数}]')
        if 结束行!=-1 and (结束行>总行数 or 结束行<起始行):
            raise 错误(f'view_range {视图范围} 的结束行 {结束行} 无效：应在 {起始行} 到 {总行数} 之间，或 -1')
        if 结束行==-1:
            结束行=总行数
    行列表=全部行[起始行-1:结束行]
    导语=f"以下是 {路径} 的内容，带行号（共 {总行数} 行）"
    if 视图范围 is not None:
        导语+=f'，view_range=[{起始行}, {结束行}]'
    正文='\n'.join(f'{起始行+序号:>6}  {行}' for 序号,行 in enumerate(行列表))
    return 或许截断(导语+':\n'+正文+'\n',最大输出字符)

def 列举目录(上下文:上下文,目标:文件系统目标,最大输出字符:int,执行上下文:工具执行)->str:
    '''最多两层。跳过隐藏项、node_modules 和 __pycache__。

    每项先存成 (展示路径, 标记) 元组，排序按路径、输出时再拼行，
    不必先拼成字符串再切开取路径
    '''
    def 访问(目录:文件系统目标,深度:int)->list:
        条目=上下文.fs.列目录(目录)
        项列表=[]
        for 候选项 in 条目:
            名=候选项.名称
            if 名.startswith('.') or 名=='node_modules' or 名=='__pycache__':
                continue
            类型=候选项.类型
            标记='d' if 类型=='directory' else ('f' if 类型=='file' else '?')
            子目标=候选项.目标
            项列表.append((子目标.展示路径,标记))
            if 类型=='directory' and 深度<2:
                项列表.extend(访问(子目标,深度+1))
        return 项列表
    项列表=sorted([(目标.展示路径,'d')]+访问(目标,1))
    列举=或许截断('\n'.join(标记+'\t'+路径 for 路径,标记 in 项列表)+'\n',最大输出字符)
    return "以下是 "+目标.展示路径+" 中最多 2 层深的文件和目录，已排除隐藏项、node_modules 和 Python 缓存目录：\n"+列举+'\n'

def 查看路径(上下文:上下文,路径:str,视图范围:list|None,最大输出字符:int,执行上下文:工具执行)->str:
    '目录做列举，文件做带行号视图。文件会广播 kind 为 present 的观察'
    目标=解析目标(上下文,路径)
    信息=要求目标可用(上下文,目标,'view',执行上下文)
    if 信息.类型=='directory':
        if 视图范围 is not None:
            raise 错误('path 指向目录时不能使用 view_range')
        return 列举目录(上下文,目标,最大输出字符,执行上下文)
    if 信息.类型!='file':
        raise 不是普通文件(f'不能查看「{目标.展示路径}」：既不是普通文件也不是目录')
    内容=上下文.fs.读取文本(目标)
    上下文.广播('fs/observed',目标,存在观察载荷(信息.版本),执行上下文)
    return 格式化文件视图(目标.展示路径,内容,最大输出字符,视图范围)

def 创建文件(上下文:上下文,政策:变更政策,路径:str,文件文本:str|None,执行上下文:工具执行)->str:
    '目标已存在就拒绝。写入意图先问 fs/write-intent，没有监听器时只允许新建'
    内容=必填参数(文件文本,'file_text','create')
    沙箱政策=政策.解析(执行上下文)
    目标=解析目标(上下文,路径)
    if 上下文.fs.状态(目标) is not None:
        raise 错误(f'文件已存在：{目标.展示路径}。create 不能覆盖已有文件')
    return 政策.创建(上下文,目标,内容,沙箱政策,执行上下文)

def 文件内替换(上下文:上下文,政策:变更政策,路径:str,旧串:str|None,新串:str|None,执行上下文:工具执行)->str:
    'old_str 必须恰好出现一处。没有 new_str 时把那一处删掉'
    沙箱政策=政策.解析(执行上下文)
    目标=解析目标(上下文,路径)
    def 默认编辑意图(*_位置参数:object):
        return None
    意图=上下文.链式拦截('fs/edit-intent',目标,执行上下文,默认编辑意图)
    旧值=必填参数(旧串,'old_str','str_replace',False)
    新值='' if 新串 is None else 新串
    信息=要求目标可用(上下文,目标,'str_replace',执行上下文)
    if 信息.类型!='file':
        raise 不是普通文件(f'不能编辑「{目标.展示路径}」：不是普通文件')
    之前=上下文.fs.读取文本(目标)
    出现次数=之前.count(旧值)
    if 出现次数==0:
        raise 编辑未找到(f'没有替换。old_str「{旧值}」没有逐字出现在 {目标.展示路径}')
    if 出现次数>1:
        #只在确实多处时才付出扫描全文算行号的代价
        行号文=', '.join(str(项) for 项 in 行号列表(之前,匹配下标(之前,旧值)))
        raise 编辑不唯一(f'没有替换。old_str「{旧值}」在第 [{行号文}] 行出现了多处，需要唯一')
    下标=之前.find(旧值)
    之后=之前[:下标]+新值+之前[下标+len(旧值):]
    版本=信息.版本 if 意图 is None else 意图.版本
    return 政策.写回(上下文,目标,之后,版本,沙箱政策,执行上下文)

def 文件内插入(上下文:上下文,政策:变更政策,路径:str,插入行:object,新串:str|None,执行上下文:工具执行)->str:
    '把 new_str 插在 insert_line 那一行后面。insert_line 从 0 计，可以等于行数，表示加在末尾'
    if 插入行 is None:
        raise 错误('命令 insert 缺少参数 insert_line')
    插入文本=必填参数(新串,'new_str','insert')
    沙箱政策=政策.解析(执行上下文)
    目标=解析目标(上下文,路径)
    def 默认编辑意图(*_位置参数:object):
        return None
    意图=上下文.链式拦截('fs/edit-intent',目标,执行上下文,默认编辑意图)
    信息=要求目标可用(上下文,目标,'insert',执行上下文)
    if 信息.类型!='file':
        raise 不是普通文件(f'不能向「{目标.展示路径}」插入：不是普通文件')
    行列表=上下文.fs.读取文本(目标).split('\n')
    if isinstance(插入行,bool) or not isinstance(插入行,int) or 插入行<0 or 插入行>len(行列表):
        raise 错误(f'insert_line {插入行} 超出文件行范围 [0, {len(行列表)}]')
    之后='\n'.join(行列表[:插入行]+插入文本.split('\n')+行列表[插入行:])
    版本=信息.版本 if 意图 is None else 意图.版本
    return 政策.写回(上下文,目标,之后,版本,沙箱政策,执行上下文)

def 呈现编辑器调用(参数:dict)->dict:
    'view 和 insert 用通用卡片，create 和 str_replace 用 diff 卡片。command、path 及各命令参数只在这里读'
    命令=参数['command']
    路径=参数['path']
    if 命令=='view':
        return {'card':'generic','title':'view '+路径,'kind':'read','locations':[{'path':路径}]}
    if 命令=='create':
        文件文本=参数['file_text'] if 'file_text' in 参数 else None
        return {
            'card':'diff',
            'title':'create '+路径,
            'diffs':[{'path':路径,'oldText':None,'newText':'' if 文件文本 is None else 文件文本}],
            'locations':[{'path':路径}],
        }
    if 命令=='str_replace':
        旧串=参数['old_str'] if 'old_str' in 参数 else None
        新串=参数['new_str'] if 'new_str' in 参数 else None
        return {
            'card':'diff',
            'title':'str_replace '+路径,
            'diffs':[{'path':路径,'oldText':None if 旧串 is None else 旧串,'newText':'' if 新串 is None else 新串}],
            'locations':[{'path':路径}],
        }
    if 命令=='insert':
        插入行=参数['insert_line'] if 'insert_line' in 参数 else None
        定位={'path':路径}
        if 插入行 is not None:
            定位['line']=max(1,插入行+1)
        return {'card':'generic','title':'insert '+路径,'kind':'edit','locations':[定位]}
    raise 错误(f'不支持的 str_replace_editor 命令：{命令}')

def 登记字符串替换编辑器(上下文:上下文,编辑器配置值:编辑器配置):
    '注册 str_replace_editor。参数说明是模型看到的原文'
    政策=变更政策(上下文)
    def 渲染输出(参数:dict,输出文本:str)->list:
        return [{'type':'text','text':输出文本}]
    def 执行(参数:dict,执行上下文:工具执行)->str:
        try:
            命令=参数['command']
            路径=参数['path']
            if 命令=='view':
                范围=参数['view_range'] if 'view_range' in 参数 else None
                return 查看路径(上下文,路径,范围,编辑器配置值.最大输出字符,执行上下文)
            if 命令=='create':
                文件文本=参数['file_text'] if 'file_text' in 参数 else None
                return 创建文件(上下文,政策,路径,文件文本,执行上下文)
            if 命令=='str_replace':
                旧串=参数['old_str'] if 'old_str' in 参数 else None
                新串=参数['new_str'] if 'new_str' in 参数 else None
                return 文件内替换(上下文,政策,路径,旧串,新串,执行上下文)
            if 命令=='insert':
                插入行=参数['insert_line'] if 'insert_line' in 参数 else None
                新串=参数['new_str'] if 'new_str' in 参数 else None
                return 文件内插入(上下文,政策,路径,插入行,新串,执行上下文)
            raise 错误(f'不支持的 str_replace_editor 命令：{命令}')
        except (文件系统错误,错误) as 失败:
            收成字符串替换失败(失败)
    #参数说明保持给模型的原文
    上下文.tools.登记(工具定义工具.定义工具({
        'name':'str_replace_editor',
        'description':编辑器配置值.描述,
        'parameters':{
            'command':{
                'type':'string',
                'required':True,
                'enum':['view','create','str_replace','insert'],
                'description':'要运行的命令。允许的选项：`view`、`create`、`str_replace`、`insert`。',
            },
            'path':{
                'type':'string',
                'required':True,
                'description':'文件或目录的绝对路径，例如 `/repo/file.py` 或 `/repo`。',
            },
            'file_text':{
                'type':'string',
                'description':'`create` 命令的必填参数，内容是要创建的文件正文。',
            },
            'insert_line':{
                'type':'integer',
                'description':'`insert` 命令的必填参数。`new_str` 会插入到 `path` 的第 `insert_line` 行之后。',
            },
            'new_str':{
                'type':'string',
                'description':'`str_replace` 命令的可选参数，内容是新字符串（未给出则不添加字符串）。也是 `insert` 命令的必填参数，内容是要插入的字符串。',
            },
            'old_str':{
                'type':'string',
                'description':'`str_replace` 命令的必填参数，内容是 `path` 中要替换的字符串。',
            },
            'view_range':{
                'type':'array',
                'items':{'type':'integer'},
                'description':'当 `path` 指向文件时，`view` 命令的可选参数。未给出则显示整个文件。若给出，则按所指行号范围显示文件，例如 [11, 12] 显示第 11 和 12 行。行号从 1 开始。`[start_line, -1]` 表示从 `start_line` 显示到文件末尾。',
            },
        },
        'output':{
            'schema':{'type':'string'},
            'render':渲染输出,
        },
        'execute':执行,
        'presentCall':呈现编辑器调用,
    }))

def 解析配置(配置值:dict|None)->编辑器配置:
    'maxOutputChars 必须是不超过这个进程 sys.maxsize 的正整数。description 不能是空白'
    if 配置值 is None:
        配置值={}
    最大=配置值.get('maxOutputChars')
    if 最大 is None:
        最大=16_000
    elif not 是否整值数(最大) or 最大<=0 or 最大>sys.maxsize:
        raise 错误('tool-str-replace-editor：maxOutputChars 必须是正整数')
    描述=配置值.get('description')
    if 描述 is None:
        描述=默认描述
    elif len(描述.strip())==0:
        raise 错误('tool-str-replace-editor：description 不能是空白')
    return 编辑器配置(int(最大),描述)

'面向模型的 grep：用 ripgrep 正则搜索文件内容；打包 ripgrep 缺失时走 Python 本地回退'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from collections.abc import Callable as 可调用
lazy import json,os,re
lazy from dataclasses import dataclass
lazy from ...内核.工具 import 线上键
lazy from ...工具.输出保留 import 条目保留器,文本保留器
lazy from .异常 import 搜索失败,搜索参数非法,搜索模式非法,搜索工具错误,搜索失败投影工具
lazy from .呈现 import 搜索卡片工具
lazy from .搜索管道 import 搜索管道工具,版本库目录
lazy from .直接调用 import 直调校验工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ...工具输出.溢出 import 溢出引用

检索最大命中数=250
检索最大行字节=2000

@dataclass(frozen=True)
class 检索上限:
    '一次 grep 的条数、字节和超时'
    最大命中数:int
    最大行字节:int
    最大元字节:int
    原始输出最大字节:int
    宽限毫秒:int
    标准错误最大字节:int
    超时毫秒:int

@dataclass(frozen=True)
class 检索参数:
    '已接受的 grep 入参。模式、路径、包含对应线上的 pattern、path、include'
    模式:str
    路径:str|None=None
    包含:str|None=None

@dataclass(frozen=True)
class 检索命中:
    '一条命中。路径是展示路径，行号从 1 开始'
    路径:str
    行号:int
    行文本:str

@dataclass(frozen=True)
class 检索保留:
    '内联页：留下的命中、是否截断、看见的条数、留下的条数'
    条目:list
    已截断:bool
    看见条数:int
    留下:int


class 检索工具:
    'grep 的入参解析、命中收集、保留与排版'

    @staticmethod
    def 解析检索参数(模式:str,路径:str|None,包含:str|None)->检索参数:
        '模式必须非空，空白仍是合法正则。包含必须是一条正向 glob：不得空白、不得以 ! 开头，花括号外不得有逗号'
        if len(模式)==0:
            raise 搜索参数非法('pattern 必须是非空字符串')
        if 路径 is not None and len(路径.strip())==0:
            raise 搜索参数非法('给出 path 时必须是非空字符串')
        if 包含 is not None:
            if len(包含.strip())==0:
                raise 搜索参数非法('给出 include 时必须是非空通配')
            if 包含.startswith('!'):
                raise 搜索参数非法('include 必须是正向通配，不支持以 ! 开头的排除')
            花括号深度=0
            for 字符 in 包含:
                if 字符=='{':
                    花括号深度+=1
                elif 字符=='}':
                    花括号深度=max(0,花括号深度-1)
                elif 字符==',' and 花括号深度==0:
                    raise 搜索参数非法('include 只能是一条通配，不能用逗号分开写。多个名字请写成 {a,b}')
        return 检索参数(模式,路径,包含)

    @staticmethod
    def 构造检索命令(参数:检索参数)->list:
        """固定的 rg --json argv。--regexp 与 --glob 用 --flag=value，path 放在 -- 之后，避免被当成旗标。没有 shell。
        """
        部件=['--json','--regexp='+参数.模式]
        if 参数.包含 is not None:
            部件.append('--glob='+参数.包含)
        if 参数.路径 is not None:
            部件.append('--')
            部件.append(参数.路径)
        return 部件

    @staticmethod
    def 解析检索命中(标准输出:str)->list:
        '按 rg --json 的 NDJSON 收成命中，只留 type=match。畸形输出抛搜索失败。'
        命中列表=[]
        for 行 in 标准输出.split('\n'):
            if len(行)==0:
                continue
            try:
                记录=json.loads(行)
            except json.JSONDecodeError as 错误:
                raise 搜索失败('grep 收到了畸形的 ripgrep --json 输出（有一行不是 JSON）') from 错误
            if not isinstance(记录,dict):
                raise 搜索失败('grep 收到了畸形的 ripgrep --json 输出（有一条记录不是对象）')
            #只收 type=match；缺 data、path.text、line_number 或 lines 时抛搜索失败
            if 记录.get('type')!='match':
                continue
            数据=记录.get('data')
            if not isinstance(数据,dict):
                raise 搜索失败('grep 收到了畸形的 ripgrep --json 输出（一条匹配记录没有 data）')
            路径对象=数据.get('path')
            if not isinstance(路径对象,dict) or not isinstance(路径对象.get('text'),str):
                raise 搜索失败('grep 收到了畸形的 ripgrep --json 输出（一条匹配记录没有路径文本）')
            行号=数据.get('line_number')
            if isinstance(行号,bool):
                raise 搜索失败('grep 收到了畸形的 ripgrep --json 输出（一条匹配记录没有行号）')
            if isinstance(行号,float) and 行号.is_integer():
                行号=int(行号)
            if not isinstance(行号,int):
                raise 搜索失败('grep 收到了畸形的 ripgrep --json 输出（一条匹配记录没有行号）')
            行内容=数据.get('lines')
            if not isinstance(行内容,dict):
                raise 搜索失败('grep 收到了畸形的 ripgrep --json 输出（一条匹配记录没有行内容）')
            文本=行内容.get('text')
            if isinstance(文本,str):
                if 文本.endswith('\r\n'):
                    文本=文本[:-2]
                elif 文本.endswith('\n'):
                    文本=文本[:-1]
                命中列表.append(检索命中(路径对象['text'],行号,文本))
                continue
            if isinstance(行内容.get('bytes'),str):#没有 text 时这一行不是 UTF-8，搜索继续
                命中列表.append(检索命中(路径对象['text'],行号,'（行不是有效的 UTF-8）'))
                continue
            raise 搜索失败('grep 收到了畸形的 ripgrep --json 输出（一条匹配记录既没有行文本也没有 bytes）')
        return 命中列表

    @staticmethod
    def 本地收集检索命中(上下文:上下文,执行上下文:工具执行,参数:检索参数)->list:
        '没有打包 ripgrep 时用 Python re 搜索本地文件，保持单行命中、二进制跳过和相对路径展示'
        工作目录=搜索管道工具.当前工作目录(上下文,执行上下文)
        目标文本='.' if 参数.路径 is None else 参数.路径
        根=目标文本 if os.path.isabs(目标文本) else os.path.join(工作目录,目标文本)
        if not os.path.exists(根):
            raise 搜索失败('grep 无法搜索「'+目标文本+'」：不存在')
        try:
            表达式=re.compile(参数.模式)
        except re.error as 错误:
            raise 搜索模式非法('grep 的模式被拒绝：'+str(错误)) from 错误
        目标列表=[]
        if 参数.包含 is not None:
            #模式非法时即使目标为空目录也要报搜索模式非法
            搜索管道工具.路径匹配通配(参数.包含,'')
        if os.path.isfile(根):
            目标列表=[根]
        elif os.path.isdir(根):
            for 当前目录,子目录列表,文件列表 in os.walk(根,followlinks=False):
                子目录列表[:]=sorted(名 for 名 in 子目录列表 if not 名.startswith('.') and 名 not in 版本库目录)
                for 名 in sorted(文件列表):
                    if 名.startswith('.'):
                        continue
                    目标列表.append(os.path.join(当前目录,名))
        else:
            raise 搜索失败('grep 无法搜索「'+目标文本+'」：不是普通文件或目录')
        命中列表=[]
        for 绝对 in 目标列表:
            #跨盘时没有相对路径，改成工作目录相对会原样返回绝对路径
            相对工作目录=搜索管道工具.改成工作目录相对(绝对,工作目录).replace(os.sep,'/').replace('\\','/')
            if 参数.包含 is not None and not 搜索管道工具.路径匹配通配(参数.包含,相对工作目录):
                continue
            try:
                with open(绝对,'rb') as 文件:
                    原始=文件.read()
            except OSError:
                continue
            if 0 in 原始:
                continue
            文本=原始.decode('utf-8','replace')
            if os.path.isabs(目标文本):
                显示=搜索管道工具.改成工作目录相对(绝对,工作目录)
            elif os.path.isfile(根):
                显示=os.path.relpath(绝对,工作目录) if 参数.路径 is None else 参数.路径
            elif 参数.路径 is None:
                显示=os.path.relpath(绝对,工作目录)
            else:
                显示=os.path.join(参数.路径,os.path.relpath(绝对,根))
            行号=1
            for 行 in 文本.split('\n'):
                if 行.endswith('\r'):
                    行=行[:-1]
                if 表达式.search(行) is not None:
                    命中列表.append(检索命中(显示,行号,行))
                行号+=1
        return 命中列表

    @staticmethod
    def 收集检索命中(上下文:上下文,执行上下文:工具执行,参数:检索参数,上限:检索上限)->list:
        """拉起打包的 rg --json。退出码 0 表示有命中，1 表示零命中，都算成功；其余退出码由执行ripgrep抛出。
        打包程序不存在时走 Python 本地回退。命中路径改成工作目录相对。
        """
        if not 搜索管道工具.打包ripgrep可用():
            return 检索工具.本地收集检索命中(上下文,执行上下文,参数)
        运行=搜索管道工具.执行ripgrep(
            上下文,
            执行上下文,
            'grep',
            检索工具.构造检索命令(参数),
            上限.原始输出最大字节,
            上限.宽限毫秒,
            上限.标准错误最大字节,
        )
        if 运行.零命中:
            return []
        return [
            检索命中(搜索管道工具.改成工作目录相对(原始.路径,运行.工作目录),原始.行号,原始.行文本)
            for 原始 in 检索工具.解析检索命中(运行.标准输出)
        ]

    @staticmethod
    def 预览行(行:str,最大字节:int)->str:
        """把一行预览限制到 maxBytes 个 UTF-8 字节。截断时在末尾加上 (line truncated)。完整行仍在被搜索的文件里。
        """
        保留器=文本保留器(前缀字节=最大字节)
        保留器 << 行
        留下=保留器.收尾()
        if 留下.已截断:
            return 留下.文本+'（行已截断）'
        return 留下.文本

    @staticmethod
    def 保留检索命中(命中列表:list,最大命中数:int,最大行字节:int)->检索保留:
        """留下前 maxMatches 条，每行先收成预览。渲染和卡片用同一份保留。
        """
        保留器=条目保留器(最大命中数)
        for 命中 in 命中列表:
            保留器 << 检索命中(命中.路径,命中.行号,检索工具.预览行(命中.行文本,最大行字节))
        快照=保留器.收尾()
        return 检索保留(list(快照.条目),快照.已截断,快照.看见条数,快照.留下条数)

    @staticmethod
    def 按文件排版(命中列表:list)->str:
        """按文件首次出现的顺序排版：一行路径，然后每条命中一行 Line N: text。文件之间空一行。
        """
        按文件={}
        顺序=[]
        for 命中 in 命中列表:
            if 命中.路径 in 按文件:
                按文件[命中.路径].append(命中)
            else:
                按文件[命中.路径]=[命中]
                顺序.append(命中.路径)
        段列表=[]
        for 路径 in 顺序:
            行列表=['第 '+str(命中项.行号)+' 行：'+命中项.行文本 for 命中项 in 按文件[路径]]
            段列表.append(路径+'\n'+'\n'.join(行列表))
        return '\n\n'.join(段列表)

    @staticmethod
    def 排版检索(保留:检索保留,溢出引用:溢出引用|None=None)->str:
        """零命中写 No matches found。未截断写 Found N match 或 matches。截断写 Found 留下 of 看见 matches，并附溢出定位或收窄说明。
        """
        if 保留.看见条数==0:
            return '未找到匹配'
        if 保留.已截断:
            标题='找到 '+str(保留.看见条数)+' 条匹配中的 '+str(保留.留下)+' 条'
        else:
            标题='找到 '+str(保留.看见条数)+' 条匹配'
        正文=检索工具.按文件排版(保留.条目)
        if not 保留.已截断:
            return 标题+'\n\n'+正文
        if 溢出引用 is not None:
            恢复='完整 grep 结果已存于：'+str(溢出引用.定位器)+'。'+str(溢出引用.检索提示)
        else:
            恢复='完整结果未能保存；请收窄 pattern、path 或 include 以查看更多。'
        return 标题+'\n\n'+正文+'\n\n('+恢复+')'

    @staticmethod
    def 应用检索工具(上下文:上下文,上限:检索上限,启用:bool=True):
        """登记 grep 工具、系统提示，以及超额时把完整结果溢出保存。
        matches、path、lineNumber、line、type、text 只在本函数里进出工具协议。禁用时仍登记工具，调用返回明确错误。
        """
        def 读命中(结果值:dict)->list:
            'matches 缺席或为 null 时当空列表'
            if 'matches' not in 结果值 or 结果值['matches'] is None:
                return []
            return [检索命中(命中项['path'],命中项['lineNumber'],命中项['line']) for 命中项 in 结果值['matches']]

        def 段落文本(上下文元:dict)->str:
            '当前作用域看不见 grep 或已禁用时不写这段提示'
            作用域=上下文元['scope'] if 'scope' in 上下文元 else None
            if not 启用 or 上下文.tools.获取('grep',作用域) is None:
                return ''
            提示文='用 grep 工具搜索文件内容，不要用 shell 里的 grep 或 rg。'
            if 上下文.tools.获取('read',作用域) is not None:
                提示文+=' 需要周围上下文时，对命中文件使用 read。'
            return 提示文

        def 渲染(模式:str,结果值:dict,路径:str|None=None,包含:str|None=None)->list:
            '按上限把命中排成模型看见的文本'
            return [{'type':'text','text':检索工具.排版检索(检索工具.保留检索命中(读命中(结果值),上限.最大命中数,上限.最大行字节))}]

        def 呈现元(模式:str,结果值:dict,路径:str|None=None,包含:str|None=None)->dict:
            '按文件分组投影搜索卡片，再把序列化大小压进 maxMetaBytes'
            保留=检索工具.保留检索命中(读命中(结果值),上限.最大命中数,上限.最大行字节)
            按文件={}
            顺序=[]
            for 命中 in 保留.条目:
                行记录={'lineNumber':命中.行号,'line':命中.行文本}
                if 命中.路径 in 按文件:
                    按文件[命中.路径].append(行记录)
                else:
                    按文件[命中.路径]=[行记录]
                    顺序.append(命中.路径)
            return 搜索卡片工具.限制元字节({
                'shape':'matches',
                'files':[{'path':路径项,'matches':按文件[路径项]} for 路径项 in 顺序],
                'truncated':bool(保留.已截断),
                'total':保留.看见条数,
            },上限.最大元字节)

        def 呈现检索调用(模式:str,路径:str|None=None,包含:str|None=None)->dict:
            '调用中的搜索卡片，标题带上 pattern、path 和 include'
            何处=('，位于 '+路径) if 路径 is not None else ''
            过滤=(' ('+包含+')') if 包含 is not None else ''
            return {
                'card':'generic',
                'title':'grep '+模式+何处+过滤,
                'kind':'search',
                'rawInput':模式,
            }

        def 呈现检索结果(模式:str,结果:dict,路径:str|None=None,包含:str|None=None)->dict|None:
            '完成后从 meta 投影搜索卡片。不是 matches 形态则不投影'
            if 'isError' in 结果 and 结果['isError']:
                return None
            视图=搜索卡片工具.搜索视图自元(结果['meta'] if 'meta' in 结果 else None)
            if 视图 is None or 视图['shape']!='matches':
                return None
            return 视图

        @上下文.tools.登记(
            名称='grep',
            描述='用 ripgrep 正则表达式搜索文件内容。返回带行号的匹配行，并按文件分组。'
                +'内联返回前 '+str(上限.最大命中数)+' 条匹配；达到上限时会说明完整匹配列表存在何处。'
                +'需要周围上下文时，对命中文件使用 read。',
            渲染=渲染,
            呈现元数据=呈现元,
            呈现调用=呈现检索调用,
            呈现结果=呈现检索结果,
            最长耗时=上限.超时毫秒,
        )
        def 检索(
            模式:Annotated[str,线上键('pattern'),'要搜索的正则表达式（ripgrep 语法）。'],
            路径:Annotated[str|None,线上键('path'),'要搜索的文件或目录。默认是会话工作区；相对路径相对它解析。']=None,
            包含:Annotated[str|None,线上键('include'),'一条用来筛选要搜索文件的 glob（例如 "*.ts"、"*.{js,jsx}"）。不是列表；不支持排除。']=None,
            *,
            执行:工具执行,
        )->dict:
            '校验入参后收集命中，再写成工具结果'
            try:
                if not 启用:
                    raise 搜索参数非法('grep 工具已被禁用')
                命中列表=检索工具.收集检索命中(上下文,执行,检索工具.解析检索参数(模式,路径,包含),上限)
                return {'matches':[{'path':命中项.路径,'lineNumber':命中项.行号,'line':命中项.行文本} for 命中项 in 命中列表]}
            except 搜索工具错误 as 错误:
                搜索失败投影工具.收成搜索失败(错误)

        工具=检索

        def 事后溢出(派发对象:object,执行:工具执行,结果:dict,下一步:可调用)->dict:
            '命中超过内联上限时，把全部预览存出去，并换成带定位的内联页'
            决策=下一步()
            结果值=直调校验工具.已接受直调值(上下文,工具,执行,结果,决策)
            if 结果值 is None:
                return 决策
            命中列表=读命中(结果值)
            if len(命中列表)<=上限.最大命中数:
                return 决策
            预览命中=[检索命中(命中项.路径,命中项.行号,检索工具.预览行(命中项.行文本,上限.最大行字节)) for 命中项 in 命中列表]
            溢出引用=搜索管道工具.尽力保存格式化结果(
                上下文,
                执行,
                'grep-results.txt',
                '找到 '+str(len(命中列表))+' 条匹配\n\n'+检索工具.按文件排版(预览命中),
            )
            接受={
                'kind':'accept',
                'content':[{
                    'type':'text',
                    'text':检索工具.排版检索(检索工具.保留检索命中(命中列表,上限.最大命中数,上限.最大行字节),溢出引用),
                }],
            }
            if 'additionalContexts' in 决策 and 决策['additionalContexts'] is not None:
                接受['additionalContexts']=决策['additionalContexts']
            return 接受

        #提示词、工具定义，以及超额时改写模型所见文本的事后监听
        上下文.systemPrompt.段落(
            'tool:grep',
            上下文.systemPrompt.获取段落顺序('TOOL_GREP'),
            段落文本,
        )
        上下文.监听('tools/post-execute',事后溢出)

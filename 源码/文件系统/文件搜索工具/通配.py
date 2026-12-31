'面向模型的 glob：发现路径匹配 glob 的文件，按修改时间排序'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass
lazy import os
lazy from pathlib import PurePath
lazy from ...内核.工具 import 线上键
lazy from .异常 import 搜索参数非法,搜索失败,搜索工具错误,搜索失败投影工具
lazy from .呈现 import 搜索卡片工具
lazy from .搜索管道 import (
    搜索管道工具,
    版本库目录,
)
lazy from .直接调用 import 直调校验工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ...工具输出.溢出 import 溢出引用

通配最大结果数=100

@dataclass(frozen=True)
class 通配上限:
    '一次 glob 的条数、抽样和超时'
    超额抽样:bool
    最大结果数:int
    最大元字节:int
    原始输出最大字节:int
    宽限毫秒:int
    标准错误最大字节:int
    超时毫秒:int

@dataclass(frozen=True)
class 通配参数:
    '已接受的 glob 入参。模式、路径对应线上的 pattern、path'
    模式:str
    路径:str|None=None

@dataclass(frozen=True)
class 抽样组:
    '轮询时还没抽完的一个顶层'
    顶层键:str
    条目:list
    下标:int

@dataclass(frozen=True)
class 抽样页:
    '跨顶层抽出来的路径，以及抽到的组数和总组数'
    条目:list
    覆盖组数:int
    组数:int

@dataclass(frozen=True)
class 通配页:
    '内联路径页。依据是截断页脚里、条数和恢复说明之间的那一段'
    条目:list
    已截断:bool
    依据:str


class 通配工具:
    'glob 的入参解析、路径收集、抽样分页与结果排版'

    @staticmethod
    def 解析通配参数(模式:str,路径:str|None)->通配参数:
        '模式去掉空白后不得为空。给出的路径不得为空白'
        if len(模式.strip())==0:
            raise 搜索参数非法('pattern 必须是非空字符串')
        if 路径 is not None and len(路径.strip())==0:
            raise 搜索参数非法('给出 path 时必须是非空字符串')
        return 通配参数(模式,路径)

    @staticmethod
    def 构造通配命令(参数:通配参数)->list:
        """固定的 rg --files argv。--sort=modified 按修改时间，--no-ignore 与 --hidden 包含隐藏和忽略文件。
        .git、.svn、.hg、.bzr、.jj、.sl 各写两条排除：任意深度的目录，以及目录里的内容。path 放在 -- 之后。没有 shell。
        """
        段列表=[
            '--files',
            '--glob='+参数.模式,
            '--sort=modified',
            '--no-ignore',
            '--hidden',
        ]
        for 名 in 版本库目录:
            段列表.append('--glob=!**/'+名)
            段列表.append('--glob=!**/'+名+'/**')
        if 参数.路径 is not None:
            段列表.append('--')
            段列表.append(参数.路径)
        return 段列表

    @staticmethod
    def 本地收集通配路径(上下文:上下文,执行上下文:工具执行,参数:通配参数,上限:通配上限)->tuple:
        '没有打包 ripgrep 时用 os.walk 在当前工作区发现文件，保持相同匹配、排除与修改时间排序'
        工作目录=搜索管道工具.当前工作目录(上下文,执行上下文)
        if 参数.路径 is None:
            根=工作目录
            搜索根='.'
        else:
            根=参数.路径 if os.path.isabs(参数.路径) else os.path.join(工作目录,参数.路径)
            搜索根=搜索管道工具.改成工作目录相对(参数.路径,工作目录)
        #空路径先验一次，模式非法时即使目录为空也要报搜索模式非法
        搜索管道工具.路径匹配通配(参数.模式,'')
        if not os.path.exists(根):
            raise 搜索失败('glob 无法搜索「'+(参数.路径 if 参数.路径 is not None else '.')+'」：不存在')
        if not os.path.isdir(根):
            raise 搜索失败('glob 的搜索根不是目录：'+(参数.路径 if 参数.路径 is not None else '.'))
        候选=[]
        for 当前目录,子目录列表,文件列表 in os.walk(根,followlinks=False):
            #VCS 元数据目录整棵跳过
            子目录列表[:]=[名 for 名 in 子目录列表 if 名 not in 版本库目录]
            for 名 in 文件列表:
                绝对=os.path.join(当前目录,名)
                #跨盘时没有相对路径，改成工作目录相对会原样返回绝对路径
                相对工作目录=搜索管道工具.改成工作目录相对(绝对,工作目录).replace(os.sep,'/')
                if any(段 in 版本库目录 for 段 in 相对工作目录.split('/')):
                    continue
                相对根=os.path.relpath(绝对,根).replace(os.sep,'/')
                if not 搜索管道工具.路径匹配通配(参数.模式,相对根):
                    continue
                if 参数.路径 is None:
                    显示=相对工作目录
                elif os.path.isabs(参数.路径):
                    显示=搜索管道工具.改成工作目录相对(绝对,工作目录)
                else:
                    显示=os.path.join(参数.路径,相对根)
                候选.append((显示,绝对))
        #rg --sort=modified 按修改时间升序；同时间按路径稳定排序
        def 排序键(条目:tuple)->tuple:
            try:
                时刻=os.stat(条目[1]).st_mtime_ns
            except OSError:
                时刻=0
            return (时刻,条目[0])
        候选.sort(key=排序键)
        return 搜索根,[显示 for 显示,绝对 in 候选]

    @staticmethod
    def 收集通配路径(上下文:上下文,执行上下文:工具执行,参数:通配参数,上限:通配上限)->tuple:
        """拉起打包的 rg --files。退出码 0 表示有文件，1 表示零文件，都算成功；其余退出码由执行ripgrep抛出。
        打包程序不存在时走本地 os.walk 回退。返回展示用的搜索根，以及工作目录相对的路径。
        """
        if not 搜索管道工具.打包ripgrep可用():
            return 通配工具.本地收集通配路径(上下文,执行上下文,参数,上限)
        运行=搜索管道工具.执行ripgrep(
            上下文,
            执行上下文,
            'glob',
            通配工具.构造通配命令(参数),
            上限.原始输出最大字节,
            上限.宽限毫秒,
            上限.标准错误最大字节,
        )
        if 参数.路径 is None:
            搜索根='.'
        else:
            搜索根=搜索管道工具.改成工作目录相对(参数.路径,运行.工作目录)
        if 运行.零命中:
            return 搜索根,[]
        全部=[]
        for 输出行 in 运行.标准输出.split('\n'):
            if len(输出行)==0:
                continue
            全部.append(搜索管道工具.改成工作目录相对(输出行,运行.工作目录))
        return 搜索根,全部

    @staticmethod
    def 跨顶层抽样(路径列表:list,最大条数:int,搜索根:str='.')->抽样页:
        '分组前用 pathlib 去掉搜索根。根是 . 时只去掉开头的 ./；不在根下则原样。'
        #顶层段是去掉根之后的第一段，锚点和单独的 . 不算
        组表={}
        活跃=[]
        for 路径 in 路径列表:
            纯路径=PurePath(路径)
            if 搜索根=='.':
                if len(纯路径.parts)>=2 and 纯路径.parts[0]=='.':
                    相对=str(PurePath(*纯路径.parts[1:]))
                else:
                    相对=路径
            else:
                try:
                    相对路径=纯路径.relative_to(搜索根)
                except ValueError:
                    相对=路径
                else:
                    if 相对路径==PurePath('.'):
                        相对=''
                    else:
                        相对=str(相对路径)
            纯相对=PurePath(相对)
            顶层段=''
            for 段 in 纯相对.parts:
                if 段!=纯相对.anchor and 段!='.':
                    顶层段=段
                    break
            if 顶层段 not in 组表:
                条目列表=[路径]
                组表[顶层段]=条目列表
                活跃.append(抽样组(顶层段,条目列表,0))
            else:
                组表[顶层段].append(路径)
        #每个顶层轮流取一条，抽空的组退出
        取样表={}
        计数=0
        while len(活跃)>0 and 计数<最大条数:
            下一活跃=[]
            for 组 in 活跃:
                if 计数>=最大条数:
                    break
                计数+=1
                当前=组.条目[组.下标]
                if 组.顶层键 not in 取样表:
                    取样表[组.顶层键]=[当前]
                else:
                    取样表[组.顶层键].append(当前)
                下标=组.下标+1
                if 下标<len(组.条目):
                    下一活跃.append(抽样组(组.顶层键,组.条目,下标))
            活跃=下一活跃
        页=[]
        for 顶层段 in 取样表:
            页.extend(取样表[顶层段])
        return 抽样页(页,len(取样表),len(组表))

    @staticmethod
    def 选取通配页(路径列表:list,上限:通配上限,搜索根:str)->通配页:
        """未超额则整份。超额且不抽样则取修改时间头部。否则跨顶层轮询。依据只在截断页脚里使用。
        """
        if len(路径列表)<=上限.最大结果数:
            return 通配页(list(路径列表),False,'')
        if not 上限.超额抽样:
            return 通配页(list(路径列表[0:上限.最大结果数]),True,'.')
        抽样=通配工具.跨顶层抽样(路径列表,上限.最大结果数,搜索根)
        if 抽样.组数==len(路径列表):
            依据='.'
        else:
            依据='，这次没有按修改时间取头部，而是在该模式命中的 '+str(抽样.组数)+' 个顶层条目中抽样了 '+str(抽样.覆盖组数)+' 个。'
            if 抽样.覆盖组数<抽样.组数:
                依据=依据+' 请收窄 path 以查看某个子树。'
        return 通配页(抽样.条目,True,依据)

    @staticmethod
    def 排版通配(路径列表:list,上限:通配上限,搜索根:str,溢出引用:溢出引用|None=None)->str:
        """零文件写 No files found。未超额按修改时间逐行列出。超额页脚写明展示条数，并附溢出定位或收窄说明。
        """
        if len(路径列表)==0:
            return '未找到文件'
        页=通配工具.选取通配页(路径列表,上限,搜索根)
        if not 页.已截断:
            return '\n'.join(页.条目)
        if 溢出引用 is not None:
            恢复='完整排序结果已存于：'+溢出引用.定位器+'。'+溢出引用.检索提示
        else:
            恢复='完整结果未能保存；请收窄 pattern 或 path 以查看更多。'
        return '\n'.join(页.条目)+'\n\n（正在显示 '+str(len(路径列表))+' 条路径中的 '+str(len(页.条目))+' 条'+页.依据+' '+恢复+'）'

    @staticmethod
    def 应用通配工具(上下文:上下文,上限:通配上限,启用:bool=True):
        """登记 glob 工具、系统提示，以及超额时把完整排序结果溢出保存。
        root、paths、type、text 只在本函数里进出工具协议。禁用时仍登记工具，调用返回明确错误。
        """
        if 上限.超额抽样:
            超额指引='更大的结果会在顶层条目之间抽样，从而覆盖整棵树而不是单个子树。'
            超额描述='更大的结果改为返回在顶层条目之间抽样的 '+str(上限.最大结果数)+' 条路径'
        else:
            超额指引='更大的结果则保留按修改时间排序的头部。'
            超额描述='更大的结果返回按修改时间排序的前 '+str(上限.最大结果数)+' 条路径'

        def 段落文本(上下文元:dict)->str:
            '当前作用域看不见 glob 或已禁用时不写这段提示'
            作用域=上下文元['scope'] if 'scope' in 上下文元 else None
            if not 启用 or 上下文.tools.获取('glob',作用域) is None:
                return ''
            return '用 glob 工具按路径模式发现文件，不要用 shell 的 find。不含 "/" 的模式会在任意深度匹配基名，因此 "*" 匹配的是整棵树里的每个文件，而不是只匹配顶层。'+'结果只有文件、从不是目录，并且包含隐藏文件和被忽略的文件：能放进上限的结果按修改时间返回，'+超额指引

        def 渲染(模式:str,结果值:dict,路径:str|None=None)->list:
            '按上限把路径排成模型看见的文本'
            return [{'type':'text','text':通配工具.排版通配(结果值['paths'],上限,结果值['root'])}]

        def 呈现元(模式:str,结果值:dict,路径:str|None=None)->dict:
            '与文本同一页路径，再把序列化大小压进 maxMetaBytes'
            页=通配工具.选取通配页(结果值['paths'],上限,结果值['root'])
            return 搜索卡片工具.限制元字节({
                'shape':'paths',
                'paths':list(页.条目),
                'truncated':页.已截断,
                'total':len(结果值['paths']),
            },上限.最大元字节)

        def 呈现通配调用(模式:str,路径:str|None=None)->dict:
            '调用中的搜索卡片，标题带上 pattern 和 path'
            何处=('，位于 '+路径) if 路径 is not None else ''
            return {'card':'generic','title':'glob '+模式+何处,'kind':'search','rawInput':模式}

        def 呈现通配结果(模式:str,结果:dict,路径:str|None=None)->dict|None:
            '完成后从 meta 投影搜索卡片。不是 paths 形态则不投影'
            if 'isError' in 结果 and 结果['isError']:
                return None
            视图=搜索卡片工具.搜索视图自元(结果['meta'] if 'meta' in 结果 else None)
            if 视图 is None or 视图['shape']!='paths':
                return None
            return 视图

        @上下文.tools.登记(
            名称='glob',
            描述='查找路径匹配 glob 模式的文件。返回匹配的文件路径，从不是目录，'
                +'并且包含隐藏文件和被忽略的文件（会排除版本控制元数据目录）。'
                +'最多 '+str(上限.最大结果数)+' 条路径按修改时间返回；'+超额描述+'，'
                +'会说明这一点，并报告完整排序列表存在何处。此工具不枚举目录项。',
            渲染=渲染,
            呈现元数据=呈现元,
            呈现调用=呈现通配调用,
            呈现结果=呈现通配结果,
            最长耗时=上限.超时毫秒,
        )
        def 通配(
            模式:Annotated[str,线上键('pattern'),'用来匹配文件路径的 glob 模式（例如 "**/*.ts"、"src/**/*.test.js"）。'
                +'不含 "/" 的模式会在任意深度匹配基名，因此 "*" 和 "*.ts" 都会搜索整棵树；要限定深度请带上分隔符。'],
            路径:Annotated[str|None,线上键('path'),'要搜索的目录。默认是会话工作区；相对路径相对它解析。']=None,
            *,
            执行:工具执行,
        )->dict:
            '校验入参后收集路径，再写成工具结果'
            try:
                if not 启用:
                    raise 搜索参数非法('glob 工具已被禁用')
                搜索根,路径列表=通配工具.收集通配路径(上下文,执行,通配工具.解析通配参数(模式,路径),上限)
                return {'root':搜索根,'paths':路径列表}
            except 搜索工具错误 as 错误:
                搜索失败投影工具.收成搜索失败(错误)

        工具=通配

        def 事后臂(派发对象:object,执行上下文:工具执行,结果:dict,下一步:可调用)->dict:
            '路径超过内联上限时，把完整排序列表存出去，并换成带定位的内联页'
            决策=下一步()
            结果值=直调校验工具.已接受直调值(上下文,工具,执行上下文,结果,决策)
            if 结果值 is None:
                return 决策
            路径列表=结果值['paths']
            if len(路径列表)<=上限.最大结果数:
                return 决策
            溢出引用=搜索管道工具.尽力保存格式化结果(上下文,执行上下文,'glob-results.txt','\n'.join(路径列表))
            接受={
                'kind':'accept',
                'content':[{'type':'text','text':通配工具.排版通配(路径列表,上限,结果值['root'],溢出引用)}],
            }
            if 'additionalContexts' in 决策 and 决策['additionalContexts'] is not None:
                接受['additionalContexts']=决策['additionalContexts']
            return 接受

        #提示词、工具定义，以及超额时改写模型所见文本的事后监听
        上下文.systemPrompt.段落(
            'tool:glob',
            上下文.systemPrompt.获取段落顺序('TOOL_GLOB'),
            段落文本,
        )
        上下文.监听('tools/post-execute',事后臂)

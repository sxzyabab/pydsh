'工具行的只读材料。工具名、调用块与已结算结果读成一份，不碰页面'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from enum import StrEnum
lazy from ....文件系统 import 文件补丁
lazy from ....工具 import 工作区路径
lazy from .工具块 import 工具块读取
if 仅类型检查:
    from 工具.值 import 部分参数

__all__=[
    '行变体','行状态','文件目标','摘要材料','工具行材料','补丁材料',
    '工具行材料读取',
]


class 行状态(StrEnum):
    '一行工具的生命周期。成员值就是上游的阶段字符串'
    准备中='preparing'
    运行中='running'
    成功='ok'
    失败='error'
    已停止='stopped'


class 行变体(StrEnum):
    '一行的呈现种类。成员值就是上游的变体字符串'
    搜索='search'
    读取='read'
    命令='bash'
    写入='write'
    编辑='edit'
    代码='code'
    其他='others'


变体标题=frozendict({
    行变体.搜索:'搜索',
    行变体.读取:'读取',
    行变体.命令:'运行命令',
    行变体.写入:'写入',
    行变体.编辑:'编辑',
    行变体.代码:'代码',
    行变体.其他:'工具调用',
})

#工具名到行变体。缺席的落到 其他，通用行仍然画得出来
工具变体=frozendict({
    'bash':行变体.命令,
    'pwsh':行变体.命令,
    'read':行变体.读取,
    'read_image':行变体.读取,
    'web_fetch':行变体.读取,
    'web_search':行变体.搜索,
    'grep':行变体.搜索,
    'glob':行变体.搜索,
    'write':行变体.写入,
    'edit':行变体.编辑,
    'apply_patch':行变体.编辑,
    'str_replace_editor':行变体.编辑,
    'document_render':行变体.编辑,
    'document_convert':行变体.编辑,
    'document_recalculate':行变体.编辑,
    'office_render':行变体.编辑,
    'office_convert':行变体.编辑,
    'office_recalculate':行变体.编辑,
    'run_code':行变体.代码,
    'cua_run_code':行变体.代码,
    'cordis_package_inspect':行变体.读取,
    'cordis_runtime_inspect':行变体.读取,
    'cordis_run':行变体.其他,
    'cordis_stop':行变体.其他,
    'cordis_undefine':行变体.其他,
})

#工具自有标题。缺席时退回变体标题
工具标题表=frozendict({
    'apply_patch':'应用补丁',
    'cordis_package_inspect':'查询 Cordis 环境',
    'cordis_runtime_inspect':'查询 Cordis 环境',
    'cordis_run':'运行 Cordis 插件',
    'cordis_stop':'停止 Cordis 插件',
    'cordis_undefine':'移除 Cordis 插件',
    'pwsh':'运行命令',
    'read_image':'读取图片',
    'grep':'搜索文件内容',
    'glob':'查找文件',
    'web_search':'网页搜索',
    'web_fetch':'网页获取',
    'todo_write':'更新任务清单',
    'ask_user_question':'提问',
    'create_goal':'创建目标',
    'get_goal':'查看目标',
    'update_goal':'更新目标',
    'schedule_create':'创建定时任务',
    'schedule_list':'查看定时任务',
    'schedule_view':'查看定时任务',
    'schedule_edit':'修改定时任务',
    'schedule_delete':'删除定时任务',
    'schedule_update':'修改定时任务',
    'cordis_inspect':'检查运行时',
    'cordis_inspect_list':'检查提供方',
    'cordis_inspect_query':'查询运行时',
    'cordis_inspect_self':'检查动态插件',
    'session_event_read':'读取事件',
    'session_event_search':'搜索事件',
    'session_event_trace':'追踪事件',
    'session_search':'搜索会话',
    'session_trace':'追踪会话',
    'list_subagent_models':'查看可用模型',
    'subagent':'创建子智能体',
    'subagent_fork':'分叉子智能体',
    'list_agents':'查看子智能体',
    'send_message':'发送消息',
    'session_send_message':'发送消息',
    'interrupt_agent':'中断智能体',
    'job_list':'查看后台任务',
    'job_output':'读取任务输出',
    'job_kill':'取消后台任务',
    'terminal_open':'创建终端',
    'terminal_read':'读取终端',
    'terminal_list':'查看终端',
    'terminal_signal':'发送终端信号',
    'terminal_close':'关闭终端',
    'lsp':'查询代码符号',
    'spawn_teammate':'创建队友',
    'team_task_create':'创建团队任务',
    'team_task_get':'读取团队任务',
    'team_task_update':'更新团队任务',
    'team_task_list':'查看团队任务',
    'wait_agent':'等待子智能体',
    'document_render':'渲染文档',
    'document_convert':'转换文档',
    'document_recalculate':'重算表格',
    'office_render':'渲染文档',
    'office_convert':'转换文档',
    'office_recalculate':'重算表格',
    'run_code':'运行程序',
    'cua_run_code':'运行程序',
    'skill':'调用技能',
    'present':'呈现产出',
    'plugin_manager':'管理插件',
    'timeline_pull':'拉取时间线',
    'timeline_read':'读取时间线',
    'timeline_reply':'回复时间线',
    'timeline_tasks':'查看时间线任务',
    'timeline_tree':'查看时间线结构',
    'list_session':'查看会话',
    'list_workspace':'查看工作区',
})

#网页获取的传输失败码到一句人话。展开后的输出仍保留码与细节
网页抓取失败=frozendict({
    'WEB_FETCH_DNS_FAILED':'打不开这个域名',
    'WEB_FETCH_CONNECTION_REFUSED':'对方拒绝连接',
    'WEB_FETCH_CONNECTION_TIMEOUT':'连接超时',
    'WEB_FETCH_CERTIFICATE_INVALID':'对方证书无效',
    'WEB_FETCH_CONNECTION_INTERRUPTED':'连接被中断',
    'WEB_FETCH_NETWORK_UNREACHABLE':'网络不可达',
    'WEB_FETCH_NETWORK_ERROR':'网络错误',
})

#摘要按键优先取，键名是上游协议原文
摘要键=frozendict({
    行变体.命令:('description','command'),
    行变体.读取:('path','file_path','url'),
    行变体.搜索:('query','pattern','url'),
    行变体.写入:('path','file_path'),
    行变体.编辑:('path','file_path'),
    行变体.代码:('description',),
    行变体.其他:(),
})

文件路径键=('path','file_path')
文件路径变体=(行变体.读取,行变体.写入,行变体.编辑)
补丁文件分隔='，'
补丁移动箭头=' → '
停止标记键='stopped'
内容字段=('content','old_string','new_string')
千字节=1024
#这几个工具的行尾要报已解码的输入大小
文件变更工具名=('write','edit','apply_patch')
文件变更后缀='KB'


@数据类(frozen=True)
class 文件目标:
    '补丁行里的一个文件。来源只在移动时出现，删除的文件打不开'
    序号:int
    来源:str|None
    标签:str
    文件路径:str|None


@数据类(frozen=True)
class 摘要材料:
    '摘要是从哪份参数派生的。文件路径只在文件工具上出现'
    文本:str
    文件路径:str|None


@数据类(frozen=True)
class 补丁材料:
    '补丁点名的文件与整体可打开的路径'
    文本:str
    文件路径:str|None
    目标列:tuple


@数据类(frozen=True)
class 工具行材料:
    '''一行工具摘要的全部材料。

    摘要后缀是接在摘要尾部、不进省略号的短段，文件变更行用它报已解码大小。
    拒绝原因非 None 表示这一次被自动审查拒绝，空串表示拒了但没给原因。'''
    变体:行变体
    标题:str
    摘要:str
    摘要后缀:str|None
    文件路径:str|None
    文件目标列:tuple|None
    输入原文:str|None
    输出:str|None
    错误摘要:str|None
    拒绝原因:str|None
    状态:行状态


class 工具行材料读取:
    '把外部工具块读成一行材料。这一层只读，不碰页面'

    @staticmethod
    def 分类工具(工具名:str)->行变体:
        '匹配的变体。未知给 其他'
        return 工具变体.get(工具名,行变体.其他)

    @classmethod
    def 计算标题(类,工具名:str)->str:
        '工具自有标题，否则用变体标题'
        if 工具名 in 工具标题表:
            return 工具标题表[工具名]
        return 变体标题[类.分类工具(工具名)]

    @classmethod
    def 是通用标题(类,工具名:str)->bool:
        '这个工具没有自己的标题，行上要补出工具名'
        return 工具名 not in 工具标题表 and 类.分类工具(工具名) is 行变体.其他

    @staticmethod
    def 计算文本行数(文:object)->int:
        '去掉作为终止符的末尾换行后按行切开'
        if type(文) is not str or 文=='':
            return 0
        体=文[:-1] if 文.endswith('\n') else 文
        return len(体.split('\n'))

    @staticmethod
    def 选第一个文本(参数:dict,键列:tuple)->str|None:
        '按顺序取第一个非空字符串'
        for 键 in 键列:
            值=参数.get(键)
            if type(值) is str and 值!='':
                return 值
        return None

    @classmethod
    def 派生摘要(类,变体:行变体,参数原文:str)->str:
        '非对象则用原文首行。搜索的 queries 用顿号接首行'
        已解析=工具块读取.解析JSON(参数原文)
        if type(已解析) is not dict:
            return 工具块读取.计算首行文本(参数原文)
        if 变体 is 行变体.搜索 and type(已解析.get('queries')) is list:
            查询=[]
            for 项 in 已解析['queries']:
                if type(项) is str and 项!='':
                    查询.append(工具块读取.计算首行文本(项))
            if len(查询)>0:
                return '，'.join(查询)
        选中=类.选第一个文本(已解析,摘要键[变体])
        if 选中 is not None:
            return 工具块读取.计算首行文本(选中)
        for 值 in 已解析.values():
            if type(值) is str and 值!='':
                return 工具块读取.计算首行文本(值)
        return 工具块读取.计算首行文本(参数原文)

    @staticmethod
    def 读参数摘要(变体:行变体,参数视图:部分参数,工作区:str|None,主目录:str|None)->摘要材料:
        '''文件工具取完整 file_path，其余取 description 首行。

        参数视图读的是还在增长的流，所以完成性要在取文本之后再确认一次。'''
        if 变体 not in 文件路径变体:
            描述=参数视图.文本('description')
            return 摘要材料(
                文本='' if 描述 is None else 工具块读取.计算首行文本(描述),文件路径=None)
        路径=参数视图.文本('file_path') if 参数视图.完成('file_path') else None
        文件路径=None
        if type(路径) is str and 路径!='' and 参数视图.完成('file_path'):
            文件路径=工具块读取.计算首行文本(路径)
        文本=''
        if 文件路径 is not None:
            文本=工作区路径.工作区路径工具.缩写家目录路径(
                工作区路径.工作区路径工具.相对化到工作目录(文件路径,工作区),主目录)
        return 摘要材料(文本=文本,文件路径=文件路径)

    @classmethod
    def 派生文件路径(类,变体:行变体,参数原文:str)->str|None:
        '非文件工具变体则无路径'
        if 变体 not in 文件路径变体:
            return None
        已解析=工具块读取.解析JSON(参数原文)
        if type(已解析) is not dict:
            return None
        选中=类.选第一个文本(已解析,文件路径键)
        return None if 选中 is None else 工具块读取.计算首行文本(选中)

    @staticmethod
    def 读补丁材料(参数视图:部分参数,工作区:str|None,主目录:str|None)->补丁材料:
        '按执行器同一份解析器读出补丁里的文件操作，再摊成摘要'
        #输入还没写完就没有操作；写完再按补丁解析
        if not 参数视图.完成('input'):
            操作表=[]
        else:
            补丁=参数视图.文本('input')
            操作表=[]
            if type(补丁) is str:
                try:
                    操作表=文件补丁.解析.补丁解析器.解析(补丁)
                except 文件补丁.异常.补丁解析错误:
                    操作表=[]

        def 显示(路径:str)->str:
            '摘要里的短路径'
            return 工作区路径.工作区路径工具.缩写家目录路径(
                工作区路径.工作区路径工具.相对化到工作目录(路径,工作区),主目录)

        目标列=[]
        for 操作 in 操作表:
            移动到了=操作.种类=='更新' and 操作.移动到 is not None
            if 移动到了:
                目标列.append(文件目标(
                    序号=操作.行号,
                    来源=显示(操作.路径),
                    标签=显示(操作.移动到),
                    文件路径=操作.移动到,
                ))
            else:
                目标列.append(文件目标(
                    序号=操作.行号,
                    来源=None,
                    标签=显示(操作.路径),
                    文件路径=None if 操作.种类=='删除' else 操作.路径,
                ))
        段=[]
        for 目标 in 目标列:
            if 目标.来源 is None:
                段.append(目标.标签)
            else:
                段.append(目标.来源+补丁移动箭头+目标.标签)
        整体路径=None
        if len(操作表)==1:
            单=操作表[0]
            if 单.种类=='新增':
                整体路径=单.路径
            elif 单.种类=='更新' and 单.移动到 is None:
                整体路径=单.路径
        return 补丁材料(
            文本=补丁文件分隔.join(段),文件路径=整体路径,目标列=tuple(目标列))

    @staticmethod
    def 计算图像文字(附件:object)->str|None:
        '结果里一张图的显示文字。畸形附件给 None，让调用方保留 JSON'
        if type(附件) is not dict:
            return None
        标识=附件.get('attachmentId')
        名称=附件.get('name')
        if type(标识) is not str or 标识=='':
            return None
        if 名称 is not None and type(名称) is not str:
            return None
        宽=附件.get('width')
        高=附件.get('height')
        字节=附件.get('bytes')
        for 值 in (宽,高,字节):
            if type(值) is not int or 值<=0:
                return None
        return (标识 if 名称 is None else 名称)+f'（{宽}x{高}，{字节} 字节）'

    @staticmethod
    def 读拒绝原因(块:dict)->str|None:
        '错误名为 AutoReviewDeniedError 且码为 AUTO_REVIEW_DENIED 时取出原因'
        if 'kind' not in 块 or not 块.get('isError'):
            return None
        错误=块.get('error')
        if type(错误) is not dict:
            return None
        if 错误.get('name')!='AutoReviewDeniedError' or 错误.get('code')!='AUTO_REVIEW_DENIED':
            return None
        原因=错误.get('reason')
        return 原因 if type(原因) is str else ''

    @staticmethod
    def 是已停止(块:dict)->bool:
        '结果元数据标了 stopped 就算停过'
        元数据=块.get('meta')
        return type(元数据) is dict and 元数据.get(停止标记键) is True

    @classmethod
    def 读状态(类,块:dict,已结算:bool)->行状态:
        '准备中、运行中、已停止、失败、成功'
        if not 已结算:
            return 行状态.准备中 if 块.get('phase')=='preparing' else 行状态.运行中
        错误=块.get('error')
        错误码=错误.get('code') if type(错误) is dict else None
        if 错误码=='interrupted':
            return 行状态.已停止
        if 块.get('isError') or 类.是已停止(块):
            return 行状态.失败
        return 行状态.成功

    @staticmethod
    def 读参数原文(块:dict,已结算:bool)->str|None:
        '已结算读调用头，已开始读块上的原文，准备中没有原文'
        if 已结算:
            调用=块.get('call')
            if type(调用) is dict and type(调用.get('argsRaw')) is str:
                return 调用['argsRaw']
            return ''
        if 块.get('phase')=='start' and type(块.get('argsRaw')) is str:
            return 块['argsRaw']
        return None

    @staticmethod
    def 计算内容千字节(参数视图:部分参数)->int|None:
        '''各阶段已解码的输入，向上取整到千字节。

        还没到齐的那个字段按已到达的部分补上，一个内容字段都没有时给 None。'''
        未完成=None
        for 键 in 内容字段:
            if 参数视图.有(键) and not 参数视图.完成(键):
                未完成=键
                break
        已完成=0
        for 键 in 内容字段:
            if 键==未完成 or not 参数视图.完成(键):
                continue
            长度=参数视图.串长度(键,步=千字节)
            if 长度 is not None:
                已完成=已完成+长度
        if 未完成 is None:
            有字段=False
            for 键 in 内容字段:
                if 参数视图.有(键):
                    有字段=True
                    break
            if 有字段 is False:
                return None
            return (已完成+千字节-1)//千字节
        增量=参数视图.串长度(未完成,步=千字节,偏移=已完成)
        if 增量 is not None:
            已完成=已完成+增量
        return (已完成+千字节-1)//千字节

    @classmethod
    def 读取(类,工具名:str,块:dict,工作区:str|None=None,主目录:str|None=None)->工具行材料:
        '从冻结的调用块派生一行工具的材料。参数视图优先，补丁行不用原文兜底'
        #先分出变体、是否已结算，以及补丁和主要参数
        变体=类.分类工具(工具名)
        已结算='kind' in 块
        参数原文=类.读参数原文(块,已结算)
        补丁=None
        主要=None
        #补丁走补丁材料，其余走参数摘要
        if 工具名=='apply_patch':
            补丁=类.读补丁材料(块['args'],工作区,主目录)
        else:
            主要=类.读参数摘要(变体,块['args'],工作区,主目录)

        def 可当路径(路径:str)->bool:
            '参数路径要够绝对，或者已结算且不是失败的嵌套调用'
            return 工作区路径.工作区路径工具.是否绝对工作区路径(路径) or (
                已结算 and not 块.get('isError') and 块.get('parentCallId') is None)

        #路径优先用补丁或摘要，已记录的绝对路径盖过参数
        参数路径=None
        if 补丁 is not None:
            参数路径=补丁.文件路径
        elif 主要.文件路径 is not None:
            参数路径=主要.文件路径
        elif 参数原文 is not None:
            参数路径=类.派生文件路径(变体,参数原文)
        记录路径=工具块读取.计算已记录路径(块.get('meta'),'path') if 已结算 else None
        if 参数路径 is None:
            文件路径=None
        elif 记录路径 is not None:
            文件路径=记录路径
        elif 可当路径(参数路径):
            文件路径=参数路径
        else:
            文件路径=None

        文件目标列=None
        if 补丁 is not None and (
                len(补丁.目标列)>1 or any(目标.来源 is not None for 目标 in 补丁.目标列)):
            收窄=[]
            for 目标 in 补丁.目标列:
                if 目标.文件路径 is None or 可当路径(目标.文件路径):
                    收窄.append(目标)
                else:
                    收窄.append(文件目标(
                        序号=目标.序号,来源=目标.来源,标签=目标.标签,文件路径=None))
            文件目标列=tuple(收窄)

        状态=类.读状态(块,已结算)
        基文=''
        if 补丁 is not None:
            基文=补丁.文本
        elif 主要.文本!='' or 参数原文 is None:
            基文=主要.文本
        elif 参数原文=='':
            基文=块['callId']
        else:
            基文=工作区路径.工作区路径工具.缩写家目录路径(
                工作区路径.工作区路径工具.相对化到工作目录(类.派生摘要(变体,参数原文),工作区),主目录)
        段=[]
        if 类.是通用标题(工具名) and 工具名!='':
            段.append(工具名)
        if 基文!='':
            段.append(基文)

        输出=None
        if 已结算:
            展平=工具块读取.计算结果文本(块,类.计算图像文字)
            if 展平!='':
                输出=展平
        摘要后缀=None
        if 工具名 in 文件变更工具名:
            千字=类.计算内容千字节(块['args'])
            if 千字 is not None and 基文!='':
                摘要后缀=str(千字)+文件变更后缀
        拒绝原因=类.读拒绝原因(块)
        return 工具行材料(
            变体=变体,
            标题=类.计算标题(工具名),
            摘要=' · '.join(段),
            摘要后缀=摘要后缀,
            文件路径=文件路径,
            文件目标列=文件目标列,
            输入原文=None if 参数原文=='' else 参数原文,
            输出=输出,
            错误摘要=工具块读取.计算首行文本(输出) if 状态 is 行状态.失败 and 输出 is not None else None,
            拒绝原因=拒绝原因,
            状态=状态,
        )

    @classmethod
    def 格式化输入(类,变体:行变体,参数原文:str|None)->str|None:
        '空参数没有输入段。代码变体的输入就是程序本身'
        if 参数原文=='':
            return None
        已解析=工具块读取.解析JSON(参数原文)
        if 已解析 is None:
            return 参数原文
        if 变体 is 行变体.代码 and type(已解析) is dict:
            代码=已解析.get('code')
            if type(代码) is str and 代码!='':
                return 代码
        return json.dumps(已解析,ensure_ascii=False,indent=2)

'检视类工具的结果卡。检索结果、事件阅读、追踪与工作流报告都从这里读'
from __future__ import annotations
import re
from dataclasses import replace as 替换
from ....工具输出 import 溢出策略
from ....工具 import 时间
from .工具块 import 工具块读取
from .详情形状 import (
    详情字段,详情徽章,详情分组,详情项,代码段,详情卡,
)

__all__=['检视详情']

工作流完成=re.compile(r'^workflow "([\s\S]*?)" completed \(([0-9]+) agents?\)\.\nReturn value:\n([\s\S]*)$')
回合计数=re.compile(r'\b([0-9]+) rounds?\b')
检索块切=re.compile(r'\n(?=[0-9]+\. )')
检索块头=re.compile(r'^[0-9]+\. ')
片段形=re.compile(r'\n\s*Snippet: ([\s\S]*?)(?:\n\nResult cap reached\.|$)')
会话检索头=re.compile(r'^[0-9]+\. Session (\S+) — (.*)')
事件检索头=re.compile(r'^[0-9]+\. seq ([0-9]+) \| ([^|]+) \| ([^|]+) \| ([^\n]+)')
事件阅读=re.compile(r'^Session (\S+) — ([^\n]*)\nTarget event seq ([0-9]+):\n```json\n([\s\S]*?)\n```([\s\S]*)$')
追踪头=re.compile(r'^Session (\S+) — ([^\n]*)\n([\s\S]*)$')
字段行=re.compile(r'^\s*([^:]+): (.+)$')
列表前缀=re.compile(r'^(\s*)- ')
追踪字段={
    'Created':'时间',
    'Availability':'可用状态',
    'Parent':'父级',
    'Best match':'最相关事件',
    'Target':'目标事件',
    'Replaced by':'被替换为',
    'Replacement chain':'替换链',
    'Events replaced by target':'替换的事件',
    'Events cited directly as sources':'引用来源',
    'Direct derived events':'派生事件',
}
终结报告分隔='\nFinal report:\n'
工作流脚本语言='javascript'
会话无匹配='No prior session matches found.'
事件无匹配尾='\n\nNo prior event matches found.'
结果上限提示='已达到结果上限，可缩小搜索范围'
祖先标题='祖先会话'
后代标题='后代会话'
无此项='无'
空追踪='- none'
空追踪根='- none (target is a root session)'
完成标签='已完成'
受阻标签='智能体报告受阻'
上限标签='已达到轮次上限'
完成前缀='Ralph worker reported completion '
受阻前缀='Ralph worker reported a blocker '
上限前缀='Ralph reached its '
工作流脚本标签='工作流脚本'
待完成标签='待完成事项'
启动智能体数标签='启动智能体数'
轮次标签='执行轮次'
受阻原因标签='受阻原因'
时间标签='时间'
记录状态标签='记录状态'
事件序号标签='事件序号'
前后事件标签='前后事件'
任务内容标签='任务内容'
报告完成标签='智能体报告完成'
上限命中文本='Result cap reached.'
祖先前缀='Ancestors (nearest first):'
后代前缀='Descendants:'
序列号前缀=' · #'


class 检视详情:
    '成功的检视、查询与工作流的结果卡'

    ################################ 共用 ################################

    @staticmethod
    def 日期文本(值:object)->str:
        '把纪元毫秒或 ISO 文本格式化成当地短日期。认不出则原文'
        毫秒=值 if type(值) is int or type(值) is float else 时间.解析瞬间(值)
        if 毫秒 is None:
            return str(值)
        try:
            return 时间.年月日时分秒文本(int(毫秒))
        except (OverflowError,OSError,ValueError):
            return str(值)

    @classmethod
    def 文本字段(类,文本:str)->tuple:
        '追踪报告里已识别的字段行'
        字段列=[]
        for 行 in 文本.split('\n'):
            匹配=字段行.search(行)
            if 匹配 is None:
                continue
            名=匹配.group(1)
            if 名 not in 追踪字段:
                continue
            内容=匹配.group(2)
            if 名=='Created':
                值=类.日期文本(内容)
            elif 内容=='none':
                值=无此项
            else:
                值=内容
            字段列.append(详情字段(标签=追踪字段[名],值文本=值))
        return tuple(字段列)

    ################################ cordis ################################

    @staticmethod
    def 解析cordis(名称:str,参数:dict,值:object)->详情卡|None:
        '运行时检视的 JSON'
        if not 工具块读取.是记录(值):
            return None
        if 名称=='cordis_inspect_list':
            if type(值.get('providers')) is not list:
                return None
            return 详情卡.从空态(
                详情项.从开放值(值['providers']),str(len(值['providers']))+' 个检查提供方')
        if 名称=='cordis_inspect_query':
            if 'data' not in 值 or type(值.get('provider')) is not str:
                return None
            if type(值.get('method')) is not str:
                return None
            return 详情卡.从空态(
                详情项.从开放值(值['data']),值['provider']+'.'+值['method'])
        if 名称=='cordis_inspect_self':
            if type(值.get('plugins')) is list:
                return 详情卡.从空态(
                    详情项.从开放值(值['plugins']),str(len(值['plugins']))+' 个动态插件')
            摘要=参数.get('pluginId')
            if 摘要 is None:
                摘要=参数.get('packageId')
            if 摘要 is None:
                摘要=值.get('mode')
            return 详情卡.从空态(详情项.从开放值(值),str(摘要))
        return None

    ################################ 工作流 ################################

    @staticmethod
    def 解析工作流(名称:str,参数:dict,文本:str)->详情卡|None:
        'workflow 或 ralph 的文本报告'
        #workflow 从完成行取标题和启动数
        if 名称=='workflow':
            匹配=工作流完成.search(文本)
            if 匹配 is None:
                return None
            值=工具块读取.解析JSON(匹配.group(3))
            if 值 is None:
                return None
            头=详情项(
                标题=匹配.group(1),
                徽章=详情徽章(标签=完成标签,色调='success'),
                字段列=(详情字段(标签=启动智能体数标签,值文本=匹配.group(2)),),
            )
            if type(参数.get('code')) is str:
                头=替换(头,分组列=(详情分组(
                    标签=工作流脚本标签,
                    条目列=(详情项(代码=代码段(
                        文本=参数['code'],语言=工作流脚本语言)),),
                ),))
            return 详情卡.从空态((头,)+详情项.从开放值(值),匹配.group(1))
        切开=文本.find(终结报告分隔)
        if 切开<0:
            return None
        头文=文本[:切开]
        轮次=回合计数.search(头文)
        轮次数=None if 轮次 is None else 轮次.group(1)
        报告=工具块读取.解析JSON(文本[切开+len(终结报告分隔):])
        if not 工具块读取.是记录(报告) or type(报告.get('summary')) is not str:
            return None
        if type(报告.get('evidence')) is not list:
            return None
        if not all(type(项) is str for 项 in 报告['evidence']):
            return None
        if type(报告.get('nextSteps')) is not list:
            return None
        if not all(type(项) is str for 项 in 报告['nextSteps']):
            return None
        if type(报告.get('blocker')) is not str:
            return None
        if 头文.startswith(完成前缀):
            徽章=详情徽章(标签=报告完成标签,色调='success')
        elif 头文.startswith(受阻前缀):
            徽章=详情徽章(标签=受阻标签,色调='warning')
        elif 头文.startswith(上限前缀):
            徽章=详情徽章(标签=上限标签,色调='warning')
        else:
            return None
        分组列=[]
        if len(报告['nextSteps'])>0:
            分组列.append(详情分组(
                标签=待完成标签,
                条目列=(详情项(行文列=tuple(报告['nextSteps'])),),
            ))
        if type(参数.get('objective')) is str:
            分组列.append(详情分组(
                标签=任务内容标签,
                条目列=(详情项(描述=参数['objective']),),
            ))
        字段列=[]
        if 轮次数 is not None:
            字段列.append(详情字段(标签=轮次标签,值文本=轮次数))
        if 报告['blocker']!='':
            字段列.append(详情字段(标签=受阻原因标签,值文本=报告['blocker']))
        条目=详情项(
            标题=报告['summary'],
            徽章=徽章,
            字段列=tuple(字段列),
            分组列=tuple(分组列),
            行文列=tuple(报告['evidence']) if len(报告['evidence'])>0 else None,
        )
        return 详情卡.从空态((条目,),报告['summary'])

    ################################ 检索 ################################

    @classmethod
    def 解析检索(类,名称:str,文本:str)->详情卡|None:
        '会话或事件检索结果'
        if 文本==会话无匹配 or 文本.endswith(事件无匹配尾):
            return 详情卡.从空态((),'0 条匹配')
        #按块切开。一块都对不上检索头，就不是检索结果
        块表=[]
        for 块 in 检索块切.split(文本):
            if 检索块头.search(块) is not None:
                块表.append(块)
        if len(块表)==0:
            return None
        #会话用字段标题，事件检索用片段当标题
        条目列=[]
        for 块 in 块表:
            片段=片段形.search(块)
            片段文=None if 片段 is None else 片段.group(1)
            if 名称=='session_search':
                匹配=会话检索头.search(块)
                if 匹配 is None:
                    return None
                条目列.append(详情项(
                    标题=匹配.group(2),
                    副标题=匹配.group(1),
                    字段列=类.文本字段(块),
                    描述=None if 片段文 is None else 片段文.rstrip(),
                ))
            else:
                匹配=事件检索头.search(块)
                if 匹配 is None:
                    return None
                条目列.append(详情项(
                    标题=匹配.group(2) if 片段文 is None else 片段文.rstrip(),
                    副标题=匹配.group(2).strip()+序列号前缀+匹配.group(1),
                    字段列=(
                        详情字段(标签=时间标签,值文本=类.日期文本(匹配.group(4))),
                        详情字段(标签=记录状态标签,值文本=匹配.group(3).strip()),
                    ),
                ))
        卡=详情卡.从空态(条目列,str(len(条目列))+' 条匹配')
        if 上限命中文本 in 文本:
            return 替换(卡,说明=结果上限提示)
        return 卡

    ################################ 事件与追踪 ################################

    @classmethod
    def 解析事件阅读(类,文本:str)->详情卡|None:
        'session_event_read 的文本'
        匹配=事件阅读.search(文本)
        if 匹配 is None:
            return None
        事件=工具块读取.解析JSON(匹配.group(4))
        if not 工具块读取.是记录(事件) or type(事件.get('type')) is not str:
            return None
        if not 工具块读取.是记录(事件.get('data')):
            return None
        字段列=[详情字段(标签=事件序号标签,值文本=匹配.group(3))]
        时间值=事件.get('time')
        if type(时间值) is int or type(时间值) is float:
            字段列.append(详情字段(标签=时间标签,值文本=类.日期文本(时间值)))
        分组列=[]
        相邻=匹配.group(5)
        if type(相邻) is str and 相邻.strip()!='':
            分组列.append(详情分组(
                标签=前后事件标签,
                条目列=(详情项(描述=相邻.strip()),),
            ))
        条目列=[详情项(
            标题=事件['type'],
            副标题=匹配.group(2)+' · '+匹配.group(1),
            字段列=tuple(字段列),
        )]
        条目列.extend(详情项.从开放值(事件['data']))
        if len(分组列)>0:
            条目列.append(详情项(分组列=tuple(分组列)))
        return 详情卡.从空态(条目列,事件['type']+序列号前缀+匹配.group(3))

    @classmethod
    def 解析追踪(类,名称:str,文本:str)->详情卡|None:
        'session_trace 或 session_event_trace'
        匹配=追踪头.search(文本)
        if 匹配 is None:
            return None
        #单事件追踪只有头；整段会话再拆祖先和后代
        if 名称=='session_event_trace':
            return 详情卡.从空态((详情项(
                标题=匹配.group(2),
                副标题=匹配.group(1),
                字段列=类.文本字段(匹配.group(3)),
            ),),匹配.group(2))
        节=匹配.group(3).split('\n\n')
        条目列=[详情项(
            标题=匹配.group(2),
            副标题=匹配.group(1),
            字段列=类.文本字段(节[0] if len(节)>0 else ''),
        )]
        #空的祖先或后代写成无此项，其余去掉列表前缀
        for 段 in 节[1:]:
            断=段.find('\n')
            if 段.startswith(祖先前缀):
                标签=祖先标题
            elif 段.startswith(后代前缀):
                标签=后代标题
            else:
                return None
            if 断<0:
                return None
            体=段[断+1:]
            if 体==空追踪 or 体==空追踪根:
                条目列.append(详情项(标题=标签,描述=无此项))
            else:
                行表=[]
                for 行 in 体.split('\n'):
                    行表.append(列表前缀.sub(r'\1',行))
                条目列.append(详情项(标题=标签,行文列=tuple(行表)))
        return 详情卡.从空态(条目列,匹配.group(2))

    ################################ 入口 ################################

    @classmethod
    def 解析(类,名称:str,参数:dict,文本:str,JSON值:object)->详情卡|None:
        '成功的检视、查询与工作流。带溢出须知则不认'
        if 溢出策略.含溢出须知(文本):
            return None
        if (名称=='cordis_inspect_list' or 名称=='cordis_inspect_query'
                or 名称=='cordis_inspect_self'):
            return 类.解析cordis(名称,参数,JSON值)
        if 名称=='workflow' or 名称=='ralph':
            return 类.解析工作流(名称,参数,文本)
        if 名称=='session_search' or 名称=='session_event_search':
            return 类.解析检索(名称,文本)
        if 名称=='session_event_read':
            return 类.解析事件阅读(文本)
        if 名称=='session_trace' or 名称=='session_event_trace':
            return 类.解析追踪(名称,文本)
        return None

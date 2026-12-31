'''采集器。按节流把每个面板要的数据采成只读结构，绘制层拿不到服务'''
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import os,time
from ..模型.块 import 写类工具
from ..组件.面板.采集 import (
    文件条目,文件数据,任务行,任务数据,子智能体行,子智能体数据,
    计划数据,目标视图,目标数据,统计数据,轨迹事件,轨迹数据,变更行,变更数据,面板数据,
)
if 仅类型检查:
    from ..模型.转录 import 转录

__all__=['采集器','采集环境','采集频率','预览行数']

采集频率=2.0
预览行数=40

class 采集环境:
    '采集器读外界的那一层。采集器只认这个形状，不 import 应用'
    def __init__(自身,应用:object):
        '记下应用'
        自身.应用=应用

    @property
    def 智能体(自身)->object:
        '当前会话的智能体'
        return 自身.应用.活动.智能体

    @property
    def 会话号(自身)->str:
        '当前会话号'
        return 自身.应用.活动.智能体.session.id

    @property
    def 转录(自身)->转录:
        '当前转录'
        return 自身.应用.活动.转录

    @property
    def 现在(自身)->float:
        '单调时钟'
        return time.monotonic()

    def 服务(自身,名:str)->object|None:
        '从树上取服务，没有就 None'
        return 自身.应用.服务(名)

    def 通知(自身,文本:str,级别:str='信息'):
        '把一条消息送进状态栏与转录'
        自身.应用.通知(文本,级别)

class 采集器:
    '面板数据的唯一来源。它取服务、读盘、折日志，绘制层只读它的产物'
    @staticmethod
    def 目录序(项:object)->tuple:
        '目录在前，同类按名字'
        return (not 项.is_dir(),项.name)

    def __init__(自身):
        '建空缓存'
        自身.文件路径=None
        自身.文件项=()
        自身.文件选中=0
        自身.预览=None
        自身.任务选中=0
        自身.子体选中=0
        自身.轨迹偏移=0
        自身.变更选中=0
        自身._任务行=()
        自身._子体行=()
        自身._计划=计划数据(False,False,None,'')
        自身._目标=目标数据(False,None)
        自身._统计=统计数据(False,0,0,None,None,0)
        自身._轨迹行=()
        自身._变更行=()
        自身._轨迹会话=None
        自身._变更会话=None
        自身._上次=0.0
        自身._失败过=set()

    def _安全(自身,环境:采集环境,名:str,函数:可调用,*参数:object):
        '一次采集失败就报一条并保留上一轮数据，绝不让异常穿回主循环'
        try:
            函数(*参数)
        except Exception as 错误:
            if 名 not in 自身._失败过:
                自身._失败过.add(名)
                环境.通知(f'采集{名}失败：{type(错误).__name__}: {错误}','错误')
            return
        自身._失败过.discard(名)

    def 刷新(自身,环境:采集环境,强制:bool=False):
        '到点采一轮；强制用于用户动作后的立即重读'
        现在=环境.现在
        if not 强制 and 现在-自身._上次<采集频率:
            return
        自身._上次=现在
        if 自身.文件路径 is None:
            自身._安全(环境,'文件',自身.读目录,环境,None)
        自身._安全(环境,'任务',自身._采任务,环境)
        自身._安全(环境,'子智能体',自身._采子体,环境)
        自身._安全(环境,'计划',自身._采计划,环境)
        自身._安全(环境,'目标',自身._采目标,环境)
        自身._安全(环境,'统计',自身._采统计,环境)

    def _采轨迹(自身,环境:采集环境):
        '折一次事件表。键带条数，回灌把表缩短时也能失效，重画时不再折一遍'
        事件=环境.转录.事件列表
        键=(环境.会话号,len(事件),事件[-1].序号 if len(事件)>0 else None)
        if 键==自身._轨迹会话:
            return
        自身._轨迹会话=键
        自身._轨迹行=tuple(
            轨迹事件(事件项.序号,str(事件项.类型)) for 事件项 in 事件)

    def _采变更(自身,环境:采集环境):
        '扫一次块列表挑写类工具。键带块数，回灌后块列表缩短也能失效'
        事件=环境.转录.事件列表
        块列表=环境.转录.块列表
        键=(环境.会话号,len(块列表),事件[-1].序号 if len(事件)>0 else None)
        if 键==自身._变更会话:
            return
        自身._变更会话=键
        行=[]
        for 块 in 块列表:
            if 块.种类=='工具' and 块.名字 in 写类工具:
                状态='失败' if 块.失败 else ('成功' if 块.结束 else '进行')
                行.append(变更行(块.名字,块.摘要,状态))
        自身._变更行=tuple(行)

    def 读目录(自身,环境:采集环境,路径:str|None):
        '进一个目录；路径为 None 时回到会话工作目录'
        目标=路径 if 路径 is not None else (环境.智能体.session.header.get('cwd') or os.getcwd())
        try:
            with os.scandir(目标) as 条目源:
                条目=sorted(条目源,key=采集器.目录序)
        except OSError as 错误:
            环境.通知(f'读目录失败：{错误}','错误')
            return
        自身.文件路径=目标
        自身.文件项=tuple(文件条目(项.name,项.is_dir(),项.path) for 项 in 条目)
        自身.文件选中=0
        自身.预览=None

    def 上级目录(自身,环境:采集环境):
        '回到上一级'
        if 自身.文件路径 is None:
            return
        上级=os.path.dirname(自身.文件路径)
        if 上级!=自身.文件路径:
            自身.读目录(环境,上级)

    def 预览文件(自身,环境:采集环境):
        '读选中文件的前若干行；目录不预览'
        项=自身.当前文件()
        if 项 is None or 项.是目录:
            return
        try:
            with open(项.路径,'r',encoding='utf-8',errors='replace') as 文件:
                自身.预览=tuple(行.rstrip('\n') for 序,行 in zip(range(预览行数),文件))
        except OSError as 错误:
            环境.通知(f'读文件失败：{错误}','错误')

    def 收起预览(自身):
        '关掉预览'
        自身.预览=None

    def 当前文件(自身)->文件条目|None:
        '选中的目录项'
        if len(自身.文件项)==0:
            return None
        return 自身.文件项[max(0,min(自身.文件选中,len(自身.文件项)-1))]

    def 移动文件选中(自身,步:int):
        '文件列表上移或下移'
        if len(自身.文件项)==0:
            return
        自身.文件选中=max(0,min(自身.文件选中+步,len(自身.文件项)-1))

    def 移动任务选中(自身,步:int):
        '任务列表上移或下移'
        自身.任务选中=max(0,min(自身.任务选中+步,max(0,len(自身._任务行)-1)))

    def 移动子体选中(自身,步:int):
        '子体列表上移或下移'
        自身.子体选中=max(0,min(自身.子体选中+步,max(0,len(自身._子体行)-1)))

    def 移动变更选中(自身,步:int):
        '变更列表上移或下移'
        自身.变更选中=max(0,min(自身.变更选中+步,max(0,len(自身._变更行)-1)))

    def 滚轨迹(自身,步:int):
        '轨迹偏移；负值往新，正值往旧'
        自身.轨迹偏移=max(0,自身.轨迹偏移+步)

    def _采任务(自身,环境:采集环境):
        '读一次任务列表'
        服务=环境.服务('jobs')
        if 服务 is None:
            自身._任务行=()
            return
        自身._任务行=tuple(
            任务行(任务.标识,任务.标签,任务.状态名)
            for 任务 in 服务.列出(调用方=环境.会话号))

    def _采子体(自身,环境:采集环境):
        '读一次子智能体后代树'
        服务=环境.服务('subagents')
        if 服务 is None:
            自身._子体行=()
            return
        try:
            条目列表=服务.列出后代(环境.会话号)
        except Exception as 错误:
            自身._子体行=(子智能体行(0,'诊断','-','','','',f'读取失败：{错误}'),)
            return
        行=[]
        for 条目 in 条目列表:
            if 条目.种类=='diagnostic':
                行.append(子智能体行(条目.深度,'诊断',条目.标识,'','','',条目.原因))
            else:
                标签=条目.标签 if 条目.标签 is not None else 条目.标识
                行.append(子智能体行(条目.深度,'子',条目.标识,str(标签),条目.模式,条目.活动,''))
        自身._子体行=tuple(行)

    def _采计划(自身,环境:采集环境):
        '读一次计划状态；计划正文随审阅浮层走，不进转录'
        服务=环境.服务('planMode')
        if 服务 is None:
            自身._计划=计划数据(False,False,None,'')
            return
        自身._计划=计划数据.从读数(服务.获取计划状态(环境.智能体))

    def _采目标(自身,环境:采集环境):
        '读一次当前目标'
        服务=环境.服务('goals')
        if 服务 is None:
            自身._目标=目标数据(False,None)
            return
        当前=服务.获取(环境.智能体)
        if 当前 is None:
            自身._目标=目标数据(True,None)
            return
        阻塞=当前.阻塞原因
        原始={
            'phase':当前.阶段.线上值,
            'roundsStarted':当前.已接纳轮次,
            'maxGoalRounds':当前.轮次上限,
            'objective':当前.陈述,
        }
        if 阻塞 is not None:
            原始['blockedReason']={'code':阻塞.码,'message':阻塞.说明}
        自身._目标=目标数据(True,目标视图.从原始(原始))

    def _采统计(自身,环境:采集环境):
        '量一次上下文压力与模型容量'
        服务=环境.服务('tokenMeter')
        if 服务 is None:
            自身._统计=统计数据(False,0,0,None,环境.转录.用量,len(环境.转录.事件列表))
            return
        测量=服务.测量(环境.智能体.session)
        容量=None
        细节=环境.服务('llm')
        选=None
        投影=环境.服务('sessionProjections')
        if 投影 is not None:
            状态=投影.状态(环境.智能体.session,'modelSelection')
            if isinstance(状态,dict):
                选=状态.get('pending') or 状态.get('lastUsed')
                if not isinstance(选,dict):
                    选=None
        if 选 is None:
            模型=环境.服务('agentDefaultModel')
            if 模型 is not None:
                选=模型.当前选择()
        if 细节 is not None and isinstance(选,dict):
            信息=细节.解析模型信息(选['provider'],选['model'])
        elif 细节 is not None and 选 is not None:
            信息=细节.解析模型信息(选.提供方,选.模型)
            上下文=信息.上下文
            if 上下文 is not None:
                容量=上下文.上下文窗口
        自身._统计=统计数据(True,int(测量.合计令牌),int(测量.表面令牌),
            容量,环境.转录.用量,len(环境.转录.事件列表))

    def 终止选中任务(自身,环境:采集环境):
        '终止当前选中的任务'
        if len(自身._任务行)==0:
            return
        标识=自身._任务行[max(0,min(自身.任务选中,len(自身._任务行)-1))].标识
        服务=环境.服务('jobs')
        if 服务 is None:
            return
        try:
            结局=服务.终止(标识,调用方=环境.会话号)
        except Exception as 错误:
            环境.通知(f'终止任务失败：{type(错误).__name__}: {错误}','错误')
            return
        环境.通知(f'任务 {标识}：{结局}','信息')
        自身._上次=0.0

    def 数据(自身,环境:采集环境)->面板数据:
        '''把当前选中与内存态拼成一份面板数据。
        轨迹与变更在这里按事件末尾序号惰性重算：序号没变是 O(1) 比较，
        变了才折一次。放在这里而不是刷新节拍上，是为了让两块面板保持逐帧新鲜。'''
        自身._安全(环境,'轨迹',自身._采轨迹,环境)
        自身._安全(环境,'变更',自身._采变更,环境)
        return 面板数据(
            文件=文件数据(自身.文件路径 or '',自身.文件项,自身.预览,自身.文件选中),
            任务=任务数据(自身._任务行,自身.任务选中),
            子智能体=子智能体数据(自身._子体行,自身.子体选中),
            计划=自身._计划,
            目标=自身._目标,
            统计=统计数据(自身._统计.有服务,自身._统计.总量,自身._统计.表面,
                自身._统计.容量,环境.转录.用量,len(环境.转录.事件列表)),
            轨迹=轨迹数据(自身._轨迹行,自身.轨迹偏移),
            变更=变更数据(自身._变更行,自身.变更选中),
        )

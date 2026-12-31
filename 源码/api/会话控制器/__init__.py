'会话远程宿主拥有者入口'
from __future__ import annotations
lazy import os
lazy import socket
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...依赖.cordis import 服务
lazy from ...模型后端.llm import 异常工具
lazy from ...会话检索.会话查询 import 会话不存在
lazy from ...工具.原生命令 import 路径打开工具,原生文件应用程序,打开原生文件应用程序
lazy from . import (异常,请求面,会话读取,智能体与模型)
lazy from .异常 import 错误文案工具,远程错误
lazy from .请求面.命令 import 会话命令控制器
lazy from .请求面.控制 import 会话控制控制器
lazy from .请求面.文件引用 import 会话文件引用
lazy from .请求面.媒体引用 import 会话媒体引用插件
lazy from .智能体与模型.模型名录 import 模型名录工具
lazy from .智能体与模型.模型选择投影 import 模型选择投影工具,模型选择
lazy from .智能体与模型.技能名录 import 会话技能名录
lazy from .智能体与模型.智能体 import 会话智能体控制器
lazy from .会话读取 import 已归档会话闸门
lazy from .会话读取.历史 import 会话历史控制器
lazy from .会话读取.列表 import 会话列表
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件
    from ...会话检索.会话查询 import 会话观测

__all__=['包名','会话控制器配置','会话控制器','会话控制器入口插件','模型名录工具','会话文件引用','会话媒体引用插件','会话技能名录','远程错误']

包名='@deepseek-ai/dsh-api-session-controller'


class 会话控制器配置(BaseModel):
    '会话控制器的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    列表工作切片毫秒:int=Field(16,alias='listWorkSliceMs',ge=1,description='列会话时一片工作多久')
    原生打开:bool|None=Field(None,alias='nativeOpen',description='是否用原生命令打开路径，省略则按平台探测')


class 会话控制器入口插件:
    '挂载会话拥有者'
    依赖=[
        'agentDefaultModel','agents','attachments','fileUploads','fs','llm','sessions',
        'sessionProjections','sessionQuery','workspaceRegistry',
    ]
    Config=会话控制器配置

    def __init__(自身,上下文:上下文,配置值:会话控制器配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '构造会话控制器，构造时即登记'
        会话控制器(自身.上下文,自身.配置值)

class 会话控制器(服务):
    'session 命名空间的拥有者'
    依赖=[
        'agentDefaultModel','agents','attachments','fileUploads','fs','llm','sessions',
        'sessionProjections','sessionQuery','workspaceRegistry',
    ]
    Config=会话控制器配置

    def __init__(自身,上下文:上下文,配置值:会话控制器配置,内部:dict|None=None):
        '组装智能体、命令、控制与历史子控制器'
        super().__init__(上下文,'sessionController')
        if 内部 is None:
            内部={}
        模型选择投影工具.安装(上下文)
        自身._智能体控制器=会话智能体控制器(上下文)
        自身._命令=会话命令控制器(上下文,自身._智能体控制器,os.getcwd())
        自身._控制=会话控制控制器(上下文)
        自身._历史=会话历史控制器(上下文,自身._晋升)
        自身._列表=会话列表(上下文,配置值.列表工作切片毫秒)
        自身._打开路径=内部['openPath'] if 'openPath' in 内部 else None
        自身._揭示路径=内部['revealPath'] if 'revealPath' in 内部 else None
        自身._能否打开=内部['canOpenPath'] if 'canOpenPath' in 内部 else None

        #没有注入打开、揭示或能否打开时，用原生命令
        if 自身._打开路径 is None:
            自身._打开路径=路径打开工具.打开原生路径
        if 自身._揭示路径 is None:
            自身._揭示路径=路径打开工具.揭示原生路径
        if 自身._能否打开 is None:
            def 探测()->bool:
                '配置或集成或平台'
                if 配置值.原生打开 is not None:
                    return 配置值.原生打开
                if 'openPath' in 内部:
                    return True
                return bool(路径打开工具.可打开原生路径())
            自身._能否打开=探测
        自身._晋升任务集合=set()
        def 文件上传解析(会话标识:str)->object:
            '给文件上传解析出会话智能体，失败直接抛'
            结果=自身._智能体控制器.解析智能体(会话标识)
            if 'error' in 结果:
                raise 结果['error']
            return 结果['agent']

        #文件上传解析、子插件和会话事件都挂在这份上下文上
        def 登记文件上传解析()->可调用:
            '登记文件上传用的智能体解析器'
            return 上下文.fileUploads.登记智能体解析器(文件上传解析)
        上下文.副作用(登记文件上传解析,'session-controller: file-upload Agent resolver')
        上下文.启动插件(会话文件引用)
        上下文.启动插件(会话媒体引用插件)
        上下文.启动插件(会话技能名录)
        上下文.启动插件(已归档会话闸门)
        def 会话创建(派发对象:object,会话:会话):
            '会话创建时广播摘要'
            上下文.广播('api-session/added',自身._列表.构建会话摘要(会话))
        def 会话销毁(派发对象:object,会话:会话):
            '会话销毁时广播标识'
            上下文.广播('api-session/removed',会话.id)
        def 智能体状态(派发对象:object,载荷:dict):
            '状态变化时广播该智能体是否在跑。第一参是作用域载体'
            上下文.广播('api-session/status',载荷['agent'].id,载荷['status']=='running')
        def 智能体错误(派发对象:object,载荷:dict):
            '出错时广播该智能体的异常文本'
            上下文.广播('api-session/error',载荷['agent'].id,str(载荷['error']))
        def 会话事件(派发对象:object,会话:会话,事件:会话事件):
            '请求头里的模型选择交给智能体，用户消息记成活动'
            if 事件.类型=='request/header':
                智能体=上下文.agents.获取(会话.id)
                if 智能体 is not None and 智能体.session is 会话:
                    头=事件.数据['header']
                    配置块=头['config']
                    选择字段=配置块
                    if isinstance(配置块,dict):
                        选择字段={键:配置块[键] for 键 in ('provider','model','reasoningEffort') if 键 in 配置块}
                    自身._智能体控制器.消费选择(智能体,模型选择.解析(选择字段))
            源=None
            if isinstance(事件.数据,dict) and 'source' in 事件.数据:
                源=事件.数据['source']
            种类=源['kind'] if isinstance(源,dict) and 'kind' in 源 else None
            if 事件.类型=='user/message' and 种类=='user':
                上下文.广播('api-session/activity',会话.id,事件.时间戳)
        def 等待晋升():
            '拆除副作用：等到后台晋升结束'
            自身._等待晋升()
        上下文.监听('session/created',会话创建)
        上下文.监听('session/disposed',会话销毁)
        上下文.监听('agent/status',智能体状态)
        上下文.监听('agent/error',智能体错误)
        上下文.监听('session/event',会话事件)
        上下文.副作用(等待晋升,'session-controller.promotions')

    def _等待晋升(自身):
        '拆除时等待每一份后台晋升'
        for 任务 in list(自身._晋升任务集合):
            任务.wait()

    def _晋升(自身,观测:会话观测):
        '快照交付后晋升普通会话'
        任务=threading.Event()
        def 执行晋升():
            '在工作线程解析并激活观测到的会话，失败记日志'
            try:
                结果=自身._智能体控制器.解析观测智能体(观测)
                if 'error' in 结果:
                    信封=结果['error']
                    自身.ctx.广播('api-session/error',观测.会话头['id'],信封.message)
            except BaseException as 错误:
                自身.ctx.日志.错误(
                    f'session-controller: 会话 "{观测.会话头["id"]}" 的后台激活失败: {错误文案工具.失败说明(异常工具.错误链(错误))}',
                )#日志留原因链，路径已去掉
            finally:
                自身._晋升任务集合.discard(任务)
                任务.set()
        自身._晋升任务集合.add(任务)#先登记再开工，拆除才能等这次
        threading.Thread(target=执行晋升,daemon=True).start()

    def 解析智能体(自身,会话标识:str)->dict:
        '为其它域解析或恢复普通会话'
        return 自身._智能体控制器.解析智能体(会话标识)

    def 检视会话(自身,会话标识:str,信号:object=None)->dict:
        '不激活智能体地检视会话'
        附着=自身.ctx.sessions.获取(会话标识)
        if 附着 is not None:
            return {'meta':附着.header,'inheritedEventCount':附着.inheritedEventCount,'events':[事件.转字典() for 事件 in 附着.events]}
        检视=会话智能体控制器.检视会话(自身.ctx,会话标识,信号)
        return {'meta':检视['meta'],'inheritedEventCount':检视['inheritedEventCount'],'events':[事件.转字典() for 事件 in 检视['events']]}

    def 列出会话(自身,_请求:object=None,信号:object=None)->dict:
        '冷安全列出可见会话'
        会话项列表=自身._列表.读取会话列表(信号)
        return {'items':list(会话项列表)}

    def 搜索消息(自身,请求:dict,信号:object=None)->dict:
        '搜索消息内容。请求为 dict'
        结果=自身._列表.搜索消息(请求['query'],信号)
        return 结果

    def 创建会话(自身,请求:dict)->dict:
        '创建或幂等采用会话'
        return 自身._命令.创建会话(请求)

    def 选择模型(自身,请求:dict)->dict:
        '显式恢复后选择会话本地模型'
        return 自身._命令.选择模型(请求)

    def 模型名录(自身)->dict:
        '描述当前可路由模型'
        return 模型名录工具.构建(自身.ctx)

    def 能否打开工作区路径(自身)->bool:
        '报告能否原生打开工作区路径'
        return bool(自身._能否打开())

    def 工作区桌面(自身)->dict:
        '描述认证文件操作路由所用的服务桌面'
        管理器=路径打开工具.原生文件管理器()
        return {'name':socket.gethostname(),'available':管理器 is not None and bool(自身._能否打开()),'fileManager':管理器}

    def 打开工作区路径(自身,请求:object,信号:object=None)->dict:
        '原生打开或揭示工作区路径。请求为 dict'
        try:
            路径=自身._核验桌面路径(请求.get('path') if isinstance(请求,dict) else '')
            if isinstance(请求,dict) and 请求.get('action')=='reveal':
                自身._揭示路径(路径,None)
            elif isinstance(请求,dict) and 请求.get('application') is not None:
                打开原生文件应用程序(路径,请求['application'],None)
            else:
                自身._打开路径(路径,None)
            return {'opened':True}
        except 远程错误:
            raise#原样
        except (OSError,ValueError,TypeError) as 错误:
            raise 远程错误('gateway/internal','path open failed: '+错误文案工具.失败说明(错误),{},原因=错误)

    def 工作区路径应用(自身,请求:object,信号:object=None)->list:
        '查询当前桌面能打开该路径的应用程序'
        if not 自身._能否打开():
            return []
        try:
            路径=自身._核验桌面路径(请求.get('path') if isinstance(请求,dict) else '')
            return 原生文件应用程序(路径,None)
        except 远程错误:
            raise#原样
        except (OSError,ValueError,TypeError) as 错误:
            raise 远程错误('gateway/internal','查询文件应用失败：'+错误文案工具.失败说明(错误),{},原因=错误)

    def _核验桌面路径(自身,路径:object)->str:
        '经文件系统确认宿主路径'
        if 路径 is None or len(路径)==0:
            raise 远程错误('gateway/bad-request','必须提供非空文件路径',{})
        宿主路径=os.path.abspath(路径)
        文件系统=自身.ctx.fs
        映射=文件系统.宿主路径转进程路径(宿主路径)
        解析后=文件系统.解析(映射) if 映射 is not None else None
        if 映射 is None or 文件系统.进程路径(解析后)!=宿主路径:
            raise 远程错误('gateway/bad-request','路径没有已核验的宿主路径',{})
        return 宿主路径

    def 重命名会话(自身,请求:dict)->dict:
        '重命名会话'
        return 自身._命令.重命名会话(请求)

    def 分叉会话(自身,请求:dict)->dict:
        '分叉已完成回合前缀'
        return 自身._命令.分叉会话(请求)

    def 投入提示(自身,请求:dict,信号:object=None)->dict:
        '显式恢复后投入提示'
        return 自身._命令.投入提示(请求)

    def 读取附件(自身,请求:dict)->dict:
        '读取会话日志引用的图像'
        return 自身._命令.读取附件(请求)

    def 更新队列(自身,请求:dict)->dict:
        '变更待处理队列项'
        return 自身._命令.更新队列(请求)

    def 读取历史页(自身,请求:dict,信号:object=None)->dict:
        '读冷安全历史页'
        return 自身._历史.读取历史页(请求,信号)

    def 跟随会话(自身,请求:dict,信号:object=None):
        '跟随会话事件流'
        yield from 自身._历史.跟随会话(请求,信号)

    def 读取投影(自身,请求:dict,信号:object=None)->dict|None:
        '读精确投影。待迁移时只返回缓存提示，缺席为 None'
        会话标识=请求['sessionId'] if 'sessionId' in 请求 else ''
        if 会话标识 is None or len(str(会话标识))==0:
            raise 远程错误('gateway/bad-request','sessionId 不得为空',{})
        try:
            #已经附着，或观察期间变成附着，都用活切面
            活=自身._活投影(会话标识)
            if 活 is not None:
                return 活
            持久=自身.ctx.获取服务('sessionPersistence')
            存储=持久.观察(会话标识) if 持久 is not None else None
            附着=自身._活投影(会话标识)
            if 附着 is not None:
                return 附着
            if 存储 is None:
                return None

            #待迁移只交缓存里的提示，其它冷读精确投影
            if 'formatStatus' in 存储 and 存储['formatStatus']=='migration-required':
                缓存=自身.ctx.获取服务('sessionProjectionCache')
                头=存储['header'] if 'header' in 存储 else None
                缓存快照=缓存.缓存快照(头) if 缓存 is not None and isinstance(头,dict) else None
                投影值=缓存快照['values'] if 缓存快照 is not None and 'values' in 缓存快照 else {}
                return {'kind':'migration-required','values':dict(投影值)}
            观测=自身.ctx.sessionQuery.observeSession(会话标识,{})
            try:
                投影=观测.投影
                if 投影 is None:
                    raise 远程错误('session/projections-unavailable','会话投影不可用',{})
                return {'kind':'sequenced','asOfSeq':投影['asOfSeq'],'values':投影['values']}
            finally:
                观测.关闭()
        except 远程错误:
            raise#原样
        except 会话不存在:
            return 自身._活投影(会话标识)#查询说没有时，会话可能刚附着
        except Exception as 错误:
            raise 远程错误('gateway/internal','读取会话投影失败',{},原因=错误)

    def _活投影(自身,会话标识:str)->dict|None:
        '已附着会话的当前投影切面'
        会话=自身.ctx.sessions.获取(会话标识)
        if 会话 is None:
            return None
        快照=自身.ctx.sessionProjections.快照(会话)
        return {'kind':'sequenced','asOfSeq':快照['asOfSeq'],'values':快照['values']}

    def 跟随控制(自身,信号:object=None):
        '流式会话控制基线与增量。基线和投影帧都按会话准入过滤'
        yield from 自身._控制.跟随控制(信号)

default=会话控制器入口插件

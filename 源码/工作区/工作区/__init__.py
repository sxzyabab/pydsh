'''工作区是一份会话账本，每条记录拥有一个环境。实体只由注册表构造。挂起变更是创建或删除写到一半的标记，下次启动由注册表收尾。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os,re,threading,uuid
lazy from dataclasses import dataclass as 数据类
lazy from datetime import datetime,timedelta,timezone
lazy from zoneinfo import ZoneInfo
lazy from ...依赖.cordis import 服务
lazy from ...基础设施.通用工具 import 重载运算符
lazy from . import 异常,实体,路径,规格
lazy from .实体 import 工作区实体,工作区列表工具,工作区列表变了,工作区行,工作区列表
lazy from .异常 import 工作区错误,工作区移动无效错误,工作区未知会话错误,工作区顺序无效错误,工作区活动会话错误,工作区已归档会话钉住错误
lazy from .路径 import 路径规范化工具
lazy from .规格 import 工作区域规格,工作区记录,目录工作区记录,工作区域状态,挂起变更,环境记录,环境资源
if 仅类型检查:
    from ...依赖.cordis import 上下文

_创建时刻=re.compile(
    r'^([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.([0-9]+))?(Z|([+-])([0-9]{2}):([0-9]{2}))\Z',
    re.ASCII,
)#写死轮廓，不用 fromisoformat

class 标识列表工具:
    '比较两份工作区或会话 id 列表是否同序同值'

    @staticmethod
    def 同标识列表(左标识列:object,右标识列:object)->bool:
        '两份 id 列表是否同序同值'
        return list(左标识列)==list(右标识列)


默认工作区目录名='default-workspace'#语言中立的叶目录名

@数据类(frozen=True)
class 路径组项:
    '引导时归到同一目录的会话头。最新时刻决定组间先后'
    路径:str
    会话头列:tuple
    最新时刻:float


@数据类(frozen=True)
class 归档选项:
    '归档会话时是否先停掉活动'
    停止活动:bool=False

    @classmethod
    def 从原始(类,选项:object)->归档选项:
        '调用方给的选项字典。缺席当成不停活动'
        if 选项 is None:
            return 类()
        if type(选项) is not dict:
            raise 工作区错误('归档选项必须是对象')
        停止=False
        if 'stopActivity' in 选项 and 选项['stopActivity'] is True:
            停止=True
        return 类(停止)


class 默认工作区工具:
    '首次使用工作区的候选路径'

    @staticmethod
    def 解析默认工作区目录()->str|None:
        '首次使用工作区的候选路径：系统文档目录下的 deepseek-harness/default-workspace。问不到就空'
        import sys
        from ....工具.原生命令 import 原生命令工具
        平台=sys.platform
        if 平台=='darwin':
            输出=原生命令工具.运行原生命令('osascript',[
                '-e','POSIX path of (path to documents folder from user domain without folder creation)',
            ],None)
        elif 平台=='win32':
            输出=原生命令工具.运行原生命令('powershell.exe',[
                '-NoLogo','-NoProfile','-NonInteractive','-Command',
                '[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); '
                +'[Environment]::GetFolderPath([Environment+SpecialFolder]::MyDocuments, '
                +'[Environment+SpecialFolderOption]::DoNotVerify)',
            ],None)
        elif 平台=='linux':
            输出=原生命令工具.运行原生命令('xdg-user-dir',['DOCUMENTS'],None)
        else:
            return None
        文档=输出['stdout']
        while 文档.endswith('\n') or 文档.endswith('\r'):
            文档=文档[:-1]
        家=os.path.expanduser('~')
        if 文档=='' or os.path.normpath(文档)==os.path.normpath(家):
            return None
        return os.path.join(文档,'deepseek-harness',默认工作区目录名)

class 会话头工具:
    '从会话头读取排序要用的时刻'

    @staticmethod
    def 读取会话头时间(会话头:dict)->object:
        '会话头 createdAt，缺键当 0。会话头是落盘或会话服务交来的字典'
        return 会话头['createdAt'] if 'createdAt' in 会话头 else 0#纪元毫秒或秒

class 工作区注册表(服务):
    '耐久工作区注册表。启动等待 sessionPersistence 并完成一次性历史引导'
    依赖=['storageDomain','sessionPersistence']
    可选依赖=['sessions']#活会话索引用；没有就退回持久化列出的头

    def __init__(自身,上下文:上下文):
        '登记服务并接线实体宿主机械'
        super().__init__(上下文,'workspaceRegistry')
        自身._域表=None
        自身._环境表=None
        自身._全局=None
        自身._状态=None
        自身._实体={}
        自身._会话头={}
        自身._会话路径={}
        自身._无效会话路径={}
        自身._写锁=threading.Lock()
        自身.__dict__[服务.初始化]=自身._初始化

    def 读列表(自身)->工作区列表:
        '界面的工作区列表视图。注册表就是权威，读发生在渲染提交时'
        return 工作区列表工具.投影工作区列表(自身)

    def 通知列表(自身):
        '注册表变了就广播。订阅方醒来用 读列表 取'
        自身.ctx.广播(工作区列表变了)

    def 工作区表(自身)->object:
        '实体写链用的工作区表'
        return 自身._要求表()

    def 环境表(自身)->object:
        '环境记录表'
        return 自身._要求环境表()

    def 环境主目录(自身,环境标识:str)->str:
        '读环境的主目录。环境不见了就大声失败'
        记录=自身._要求环境表().get(环境标识)
        if 记录 is None:
            raise 工作区错误(f'工作区引用的环境 {环境标识!r} 不存在')
        return 环境记录.从原始(记录).主目录()

    def 会话路径(自身,会话号:object)->str|None:
        '已记住的会话目录。还没记过则是 None'
        return 自身._会话路径[会话号] if 会话号 in 自身._会话路径 else None

    def 会话归属(自身,会话号:object)->str|None:
        '会话被哪个工作区记账。没有则为 None'
        for 标识 in 自身._要求状态().工作区标识:
            记录=工作区记录.从原始(自身._要求表().get(标识))
            if 会话号 in 记录.会话标识:
                return 标识
        return None

    def 记住会话路径(自身,会话号:object,路径:str):
        '记下有效目录，并清掉先前的无效记录'
        自身._会话路径[会话号]=路径
        自身._无效会话路径.pop(会话号,None)

    def 读取会话头(自身,会话号:object)->dict:
        '读会话头'
        return 自身._读取会话头(会话号)

    def _初始化(自身):
        '打开域、改写旧记录、恢复挂起、引导历史并重建实体缓存'
        域=自身.所属上下文.storageDomain.open(工作区域规格)
        def 关域():
            '卸载关域'
            域.close()
        yield 关域
        自身._域表=域.workspaces
        自身._环境表=域.environments
        自身._全局=getattr(域,'global')#global 是关键字，存储域把槽挂在这个名字上
        自身._状态=工作区域状态.从原始(自身._全局.get())
        自身._改写目录记录()
        自身._恢复挂起变更()
        自身._校验已存状态(自身._状态)
        if 自身._状态.已引导 is not True:
            会话头列表=自身.所属上下文.sessionPersistence.列出()
            自身._替换头索引(会话头列表)
            自身._引导(会话头列表)
        elif 自身._域表.size>0:
            自身._替换头索引(自身.所属上下文.sessionPersistence.列出())
        自身._索引活会话()
        自身._校验已存状态(自身._要求状态())
        自身._重建实体()
        自身._报告过滤候选()

    def 创建(自身,路径:str,标题:str|None=None)->工作区实体:
        '创建或复用工作区'
        规范=路径规范化工具.规范化真实路径(路径)
        if not os.path.isdir(规范):
            raise 工作区错误('无法创建工作区：路径不是目录')
        def 创建作业()->工作区实体:
            '串行创建'
            return 自身._按规范创建(规范,标题)
        return 自身._入队写操作(创建作业)

    @重载运算符('[]')
    def 获取(自身,标识:object)->工作区实体|None:
        '按 id 取实体'
        return 自身._实体[标识] if 标识 in 自身._实体 else None

    def 列出(自身)->list:
        '按耐久顺序列出'
        结果=[]
        for 标识 in 自身._要求状态().工作区标识:
            if 标识 not in 自身._实体:
                raise 工作区错误('工作区登记顺序引用了不存在的工作区')
            结果.append(自身._实体[标识])
        return 结果

    def 删除(自身,标识:object)->bool:
        '删除登记，连同它拥有的环境'
        def 删除作业()->bool:
            '串行删除'
            return 自身._删除已知(标识)
        return 自身._入队写操作(删除作业)

    def 插入到前面(自身,标识:object,锚标识:object=None)->tuple:
        '按锚重排工作区顺序'
        def 操作()->tuple:
            '写操作'
            状态=自身._要求状态()
            if 标识 not in 状态.工作区标识:
                raise 工作区顺序无效错误(标识)
            if 锚标识 is not None and 锚标识 not in 状态.工作区标识:
                raise 工作区顺序无效错误(锚标识)
            if 锚标识==标识:
                return 状态.工作区标识
            去掉=[顺序项 for 顺序项 in 状态.工作区标识 if 顺序项!=标识]
            位置=len(去掉) if 锚标识 is None else 去掉.index(锚标识)
            新顺序=tuple(去掉[:位置]+[标识]+去掉[位置:])
            if 标识列表工具.同标识列表(新顺序,状态.工作区标识):
                return 状态.工作区标识
            自身._写入状态(状态.换(工作区标识=新顺序))
            return 新顺序
        return 自身._入队写操作(操作)

    @property
    def 归档会话标识列(自身)->tuple:
        '已归档会话'
        return 自身._要求状态().归档会话标识

    def 归档会话(自身,会话号:object,选项:object=None):
        '''归档会话。不带停止活动时先问活动瀑布，有活动就拒绝；
        带停止活动时不问，写完归档集再请提供方停掉工作。
        归档与钉住互斥：同一次写入里把钉去掉'''
        选项对象=归档选项.从原始(选项)
        def 操作():
            '写操作'
            状态=自身._要求状态()
            if 会话号 in 状态.归档会话标识:
                return#已归档，不写不广播
            if 自身._会话已知(会话号) is not True:
                raise 工作区未知会话错误(会话号)
            if 选项对象.停止活动 is not True:
                def 无活动(*忽略位置参数:object)->list:
                    '活动瀑布的最内层：没人报告活动就是没有活动'
                    return []
                活动=自身.所属上下文.链式拦截(
                    'workspace/session-activity',{'sessionId':会话号},无活动)
                if len(活动)>0:
                    raise 工作区活动会话错误(活动)
            自身._写入状态(状态.换(
                归档会话标识=状态.归档会话标识+(会话号,),
                钉住会话标识=tuple(会话项 for 会话项 in 状态.钉住会话标识 if 会话项!=会话号),
            ))
            if 选项对象.停止活动 is True:
                自身.所属上下文.并发广播('workspace/session-stop',{'sessionId':会话号})
        return 自身._入队写操作(操作)

    def 取消归档会话(自身,会话号:object):
        '取消归档'
        def 操作():
            '写操作'
            状态=自身._要求状态()
            if 会话号 not in 状态.归档会话标识:
                return
            自身._写入状态(状态.换(
                归档会话标识=tuple(会话项 for 会话项 in 状态.归档会话标识 if 会话项!=会话号),
            ))
        return 自身._入队写操作(操作)

    @property
    def 钉住会话标识列(自身)->tuple:
        '已钉住的会话'
        return 自身._要求状态().钉住会话标识

    def 钉住会话(自身,会话号:object):
        '钉住会话。已归档的会话拒绝钉住'
        def 操作():
            '写操作'
            状态=自身._要求状态()
            if 会话号 in 状态.钉住会话标识:
                return
            if 自身._会话已知(会话号) is not True:
                raise 工作区未知会话错误(会话号)
            if 会话号 in 状态.归档会话标识:
                raise 工作区已归档会话钉住错误(会话号)
            自身._写入状态(状态.换(钉住会话标识=状态.钉住会话标识+(会话号,)))
        return 自身._入队写操作(操作)

    def 取消钉住会话(自身,会话号:object):
        '取消钉住'
        def 操作():
            '写操作'
            状态=自身._要求状态()
            if 会话号 not in 状态.钉住会话标识:
                return
            自身._写入状态(状态.换(
                钉住会话标识=tuple(会话项 for 会话项 in 状态.钉住会话标识 if 会话项!=会话号),
            ))
        return 自身._入队写操作(操作)

    def 按路径解析(自身,路径:str)->工作区实体|None:
        '按默认环境的主目录解析工作区。多个同名时取登记顺序第一个'
        规范=路径规范化工具.规范化真实路径(路径)
        for 实体 in 自身.列出():
            if 实体.路径==规范:
                return 实体
        return None

    def 按会话解析(自身,会话号:object)->工作区实体|None:
        '按会话归属解析工作区。归属只看账本，不看目录'
        标识=自身.会话归属(会话号)
        return None if 标识 is None else 自身.获取(标识)

    def _按规范创建(自身,规范:str,标题:str|None=None)->工作区实体:
        '内部创建或复用'
        #同一规范路径已有实体就直接复用
        for 实体 in 自身.列出():
            if 实体.路径==规范:
                return 实体
        #先放入缓存并写下创建挂起，记录写失败就撤掉
        域表=自身._要求表()
        状态=自身._要求状态()
        标识=str(uuid.uuid4())
        环境标识=str(uuid.uuid4())
        现在=datetime.now(ZoneInfo('UTC')).isoformat()
        展示=标题 if 标题 is not None and 标题!='' else os.path.basename(规范)#空串标题回落基名
        环境=环境记录(环境标识,(环境资源('dir',规范),))
        记录=工作区记录(展示,环境标识,(),现在,现在)
        实体=工作区实体(自身,标识,记录)
        自身._实体[标识]=实体#先发布缓存
        挂起状态=状态.换(挂起=挂起变更('create',标识))
        try:
            自身._写入状态(挂起状态)
        except BaseException as 错误:
            del 自身._实体[标识]
            raise 错误
        #环境先落地，工作区记录才能指向它
        try:
            自身._要求环境表()[环境标识]=环境.转字典()
        except BaseException as 错误:
            del 自身._实体[标识]
            try:
                自身._写入状态(状态)
            except BaseException as 回滚错误:
                raise 工作区错误('环境写入与挂起标记回滚都失败') from 回滚错误
            raise 错误
        try:
            域表[标识]=记录.转字典()
        except BaseException as 错误:
            del 自身._实体[标识]
            try:
                自身._要求环境表().pop(环境标识,None)
            except BaseException as 回滚错误:
                raise 工作区错误('工作区记录写入与环境回滚都失败') from 回滚错误
            try:
                自身._写入状态(状态)
            except BaseException as 回滚错误:
                raise 工作区错误('工作区记录写入与挂起标记回滚都失败') from 回滚错误
            raise 错误
        #顺序写失败时撤记录，再尽量清掉挂起
        try:
            自身._写入状态(工作区域状态(True,(标识,)+状态.工作区标识,状态.归档会话标识,状态.钉住会话标识))
        except BaseException as 错误:
            del 自身._实体[标识]
            try:
                域表.pop(标识,None)
                自身._要求环境表().pop(环境标识,None)
            except BaseException as 回滚错误:
                raise 工作区错误('工作区顺序写入与记录回滚都失败；挂起标记仍可恢复') from 回滚错误
            try:
                自身._写入状态(状态)
            except BaseException as 回滚错误:
                raise 工作区错误('工作区顺序写入与挂起标记回滚都失败') from 回滚错误
            raise 错误
        return 实体

    def _删除已知(自身,标识:object)->bool:
        '删除已知工作区，连同它拥有的环境'
        if 标识 not in 自身._实体:
            return False#幂等空操作
        实体=自身._实体[标识]
        状态=自身._要求状态()
        下一状态=工作区域状态(
            True,
            tuple(顺序项 for 顺序项 in 状态.工作区标识 if 顺序项!=标识),
            状态.归档会话标识,
            状态.钉住会话标识,
        )
        自身._写入状态(下一状态.换(挂起=挂起变更('delete',标识)))
        del 自身._实体[标识]
        try:
            自身._要求表().pop(标识,None)
            自身._要求环境表().pop(实体.默认环境标识,None)
        except BaseException as 错误:
            自身._实体[标识]=实体
            try:
                自身._写入状态(状态)
            except BaseException as 回滚错误:
                del 自身._实体[标识]
                raise 工作区错误('工作区记录删除与登记顺序回滚都失败') from 回滚错误
            raise 错误
        try:
            自身._写入状态(下一状态)
        except BaseException as 错误:
            自身.所属上下文.日志.警告('工作区已删除，但挂起标记未能清除：'+str(错误))
        return True

    def _改写目录记录(自身):
        '把版本 2 的目录记录改写成拥有环境的记录。已经是新形态就跳过'
        域表=自身._要求表()
        环境表=自身._要求环境表()
        改了=False
        for 标识,记录字典 in list(域表.entries()):
            if 'defaultEnvironmentId' in 记录字典:
                continue
            旧记录=目录工作区记录.从原始(记录字典)
            环境标识=标识+'/env'
            环境表[环境标识]=环境记录(
                环境标识,(环境资源('dir',旧记录.路径),),
            ).转字典()
            域表[标识]=旧记录.升级(环境标识).转字典()
            改了=True
        if 改了:
            自身.所属上下文.日志.信息('工作区：已把目录记录改写成拥有环境的记录')

    def _恢复挂起变更(自身):
        '完成中断的删除挂起'
        状态=自身._要求状态()
        if 状态.挂起 is None:
            return
        挂起=状态.挂起
        if 挂起.工作区标识 in 状态.工作区标识:
            raise 工作区错误('工作区域不一致：登记顺序里仍有挂起变更')
        自身._要求表().pop(挂起.工作区标识,None)
        自身._写入状态(状态.换(清挂起=True))

    def _引导(自身,会话头列表:list):
        '按历史头一次性引导工作区表。头是会话服务交来的字典'
        域表=自身._要求表()
        环境表=自身._要求环境表()
        状态=自身._要求状态()
        #按 cwd 把历史会话头分成目录组
        按路径={}
        for 原始项 in 会话头列表:
            会话头=原始项
            if isinstance(原始项,dict) and 'id' not in 原始项 and 'header' in 原始项 and isinstance(原始项['header'],dict):
                会话头=原始项['header']#持久化列出的是带头的快照
            会话号=会话头['id']
            if 会话号 not in 自身._会话路径:
                continue
            路径=自身._会话路径[会话号]
            if 路径 not in 按路径:
                按路径[路径]=[]
            按路径[路径].append(会话头)
        路径组=[]
        for 路径,组头 in 按路径.items():
            def 会话头排序键(会话头:dict)->tuple:
                '会话头排序：新者优先，再按 id'
                return (-会话头工具.读取会话头时间(会话头),str(会话头['id'] if 'id' in 会话头 else ''))
            排序后头=sorted(组头,key=会话头排序键)
            路径组.append(路径组项(路径,tuple(排序后头),会话头工具.读取会话头时间(排序后头[0])))
        def 组间排序键(一项:路径组项)->tuple:
            '组间：新者优先，再按路径'
            return (-一项.最新时刻,一项.路径)
        路径组.sort(key=组间排序键)
        #先记住表里已有记录的主目录和会话归属
        路径到id={}
        会话记账={}
        for 标识,记录字典 in 域表.entries():
            记录=工作区记录.从原始(记录字典)
            环境=环境记录.从原始(环境表.get(记录.默认环境标识))
            路径到id[环境.主目录()]=标识
            for 会话 in 记录.会话标识:
                会话记账[会话]=标识
        #没有记录就新建，有记录就把还没入账的历史会话并进去
        for 组项 in 路径组:
            标识=路径到id[组项.路径] if 组项.路径 in 路径到id else None
            if 标识 is None:
                会话列表=tuple(会话头['id'] for 会话头 in 组项.会话头列 if 会话头['id'] not in 会话记账)
                if len(会话列表)==0:
                    continue
                标识=str(uuid.uuid4())
                环境标识=str(uuid.uuid4())
                最新=组项.最新时刻
                if 最新>1e12:#纪元毫秒
                    创建时刻=datetime.fromtimestamp(最新/1000.0,tz=ZoneInfo('UTC')).isoformat()
                else:#纪元秒
                    创建时刻=datetime.fromtimestamp(最新,tz=ZoneInfo('UTC')).isoformat()
                环境表[环境标识]=环境记录(环境标识,(环境资源('dir',组项.路径),)).转字典()
                记录=工作区记录(os.path.basename(组项.路径),环境标识,会话列表,创建时刻,创建时刻)
                域表[标识]=记录.转字典()
                路径到id[组项.路径]=标识
                for 会话 in 会话列表:
                    会话记账[会话]=标识
                continue
            当前=工作区记录.从原始(域表.get(标识))
            历史=[会话头['id'] for 会话头 in 组项.会话头列 if (会话头['id'] not in 会话记账) or 会话记账[会话头['id']]==标识]
            历史会话号集=set(历史)
            会话列表=tuple(历史+[会话 for 会话 in 当前.会话标识 if 会话 not in 历史会话号集 and (会话 not in 会话记账 or 会话记账[会话]==标识)])
            if 标识列表工具.同标识列表(当前.会话标识,会话列表):
                continue
            def 合并会话(记录字典:dict,成员:tuple=会话列表)->dict:
                '写链合并会话账本'
                记录=工作区记录.从原始(记录字典)
                return 记录.换(会话标识=成员,最近变更=datetime.now(ZoneInfo('UTC')).isoformat()).转字典()
            域表.更新(标识,合并会话)
            for 会话 in 历史:
                会话记账[会话]=标识
        #按组的新旧和原先顺序重排，再标成已引导
        组排名={组项.路径:组项.最新时刻 for 组项 in 路径组}
        先前排名={标识:索引 for 索引,标识 in enumerate(状态.工作区标识)}
        环境表快照=环境表
        def 工作区排序键(工作区项:tuple)->tuple:
            '按组新近度、先前顺序、id 排序'
            标识,记录字典=工作区项
            记录=工作区记录.从原始(记录字典)
            目录=环境记录.从原始(环境表快照.get(记录.默认环境标识)).主目录()
            if 目录 in 组排名:
                新近=组排名[目录]
            else:
                匹配=_创建时刻.match(记录.创建时刻)
                if 匹配 is None:
                    raise ValueError('非法的 createdAt')
                年,月,日=int(匹配.group(1)),int(匹配.group(2)),int(匹配.group(3))
                时,分,秒=int(匹配.group(4)),int(匹配.group(5)),int(匹配.group(6))
                小数=匹配.group(7) if 匹配.group(7) is not None else ''
                微秒=int((小数+'000000')[:6]) if 小数!='' else 0
                if 匹配.group(8)=='Z':
                    时区=ZoneInfo('UTC')
                else:
                    偏移=timedelta(hours=int(匹配.group(10)),minutes=int(匹配.group(11)))
                    if 匹配.group(9)=='-':
                        偏移=-偏移
                    时区=timezone(偏移)
                新近=datetime(年,月,日,时,分,秒,微秒,tzinfo=时区).timestamp()
            if 标识 in 先前排名:
                return (-新近,0,先前排名[标识],str(标识))
            return (-新近,1,0,str(标识))
        工作区列表=sorted(域表.entries(),key=工作区排序键)
        工作区标识列表=tuple(标识 for 标识,未用记录 in 工作区列表)
        if not 标识列表工具.同标识列表(状态.工作区标识,工作区标识列表):
            自身._写入状态(工作区域状态(False,工作区标识列表,状态.归档会话标识,状态.钉住会话标识))
        自身._写入状态(工作区域状态(True,工作区标识列表,状态.归档会话标识,状态.钉住会话标识))

    def _校验已存状态(自身,状态:工作区域状态):
        '校验域顺序与表一致，并清掉跨工作区重复记账的会话'
        域表=自身._要求表()
        顺序=set()
        for 标识 in 状态.工作区标识:
            if 标识 in 顺序:
                raise 工作区错误('工作区域不一致：登记顺序重复了同一个工作区')
            if 标识 not in 域表:
                raise 工作区错误('工作区域不一致：登记顺序引用了不存在的工作区')
            顺序.add(标识)
        if 状态.已引导 is True and len(顺序)!=域表.size:
            raise 工作区错误('工作区域不一致：有工作区不在登记顺序里')
        会话占用={}
        for 标识,记录字典 in 域表.entries():
            记录=工作区记录.从原始(记录字典)
            留下=[]
            改了=False
            for 会话 in 记录.会话标识:
                if 会话 in 会话占用:
                    改了=True
                    continue
                会话占用[会话]=标识
                留下.append(会话)
            if 改了:
                def 去掉重复(原记录字典:dict,成员:tuple=tuple(留下))->dict:
                    '后出现的工作区不再重复记账这场会话'
                    原记录=工作区记录.从原始(原记录字典)
                    return 原记录.换(会话标识=成员,最近变更=datetime.now(ZoneInfo('UTC')).isoformat()).转字典()
                域表.更新(标识,去掉重复)

    def _重建实体(自身):
        '按顺序重建实体缓存'
        自身._实体.clear()
        for 标识 in 自身._要求状态().工作区标识:
            记录=工作区记录.从原始(自身._要求表().get(标识))
            自身._实体[标识]=工作区实体(自身,标识,记录)

    def _替换头索引(自身,会话头列表:list):
        '重建头索引'
        自身._会话头.clear()
        自身._会话路径.clear()
        自身._无效会话路径.clear()
        自身.索引会话头列表(会话头列表)

    def 索引会话头列表(自身,会话头列表:list):
        '索引一批头。持久化列出的是带头的快照，活会话给出的是头本身'
        for 项 in 会话头列表:
            if isinstance(项,dict) and 'id' not in 项 and 'header' in 项 and isinstance(项['header'],dict):
                项=项['header']
            自身._索引会话头(项)

    def _索引会话头(自身,会话头:dict):
        '索引一条会话头。会话头是会话服务交来的字典'
        自身._会话头[会话头['id']]=会话头
        自身._会话路径.pop(会话头['id'],None)
        if 'cwd' not in 会话头 or 会话头['cwd'] is None:
            自身._无效会话路径[会话头['id']]='头里没有 cwd'
            return
        try:
            路径=路径规范化工具.规范化真实路径(会话头['cwd'])
            if not os.path.isdir(路径):
                自身._无效会话路径[会话头['id']]='cwd 不是目录'#不夹路径
                return
            自身._会话路径[会话头['id']]=路径
            自身._无效会话路径.pop(会话头['id'],None)
        except OSError:
            自身._无效会话路径[会话头['id']]='cwd 无法解析'

    def _索引活会话(自身):
        '索引活会话存储里的头'
        会话存储=自身.所属上下文.获取服务('sessions',False)#可选
        if 会话存储 is None:
            自身.所属上下文.日志.警告('缺 sessions，活会话索引未注册')
            return
        自身.索引会话头列表([会话.header for 会话 in 会话存储.列出()])

    def _报告过滤候选(自身):
        '报告账本成员缺少可用目录的原因。归属不再看目录，只提示索引缺口'
        for 实体 in 自身._实体.values():
            记录=工作区记录.从原始(自身._要求表().get(实体.标识))
            for 会话 in 记录.会话标识:
                if 会话 in 自身._会话路径:
                    continue
                if 会话 in 自身._无效会话路径:
                    原因=自身._无效会话路径[会话]
                elif 会话 in 自身._会话头:
                    原因='会话头没有可用的规范 cwd'
                else:
                    原因='缺少会话头'
                自身.所属上下文.日志.警告('工作区会话缺少可用目录：'+原因)

    def _读取会话头(自身,会话号:object)->dict:
        '读会话头'
        活=自身.所属上下文.获取服务('sessions',False)
        if 活 is not None:
            会话=活.获取(会话号)
            if 会话 is not None:
                自身._会话头[会话号]=会话.header
                return 会话.header
        if 会话号 in 自身._会话头:
            return 自身._会话头[会话号]
        会话头列表=自身.所属上下文.sessionPersistence.列出()
        自身.索引会话头列表(会话头列表)
        if 会话号 not in 自身._会话头:
            raise 工作区错误('无法校验会话：会话持久化里没有这个会话')
        return 自身._会话头[会话号]

    def _要求表(自身)->object:
        '要求表已启动'
        if 自身._域表 is None:
            raise 工作区错误('工作区注册表尚未启动')
        return 自身._域表

    def _要求环境表(自身)->object:
        '要求环境表已启动'
        if 自身._环境表 is None:
            raise 工作区错误('工作区注册表尚未启动')
        return 自身._环境表

    def _要求状态(自身)->工作区域状态:
        '要求状态已启动'
        if 自身._状态 is None:
            raise 工作区错误('工作区注册表尚未启动')
        return 自身._状态

    def _写入状态(自身,状态:工作区域状态)->object:
        '写全局状态'
        结果=状态.转字典() >> 自身._全局
        自身._状态=状态
        return 结果

    def _会话已知(自身,会话号:object)->bool:
        '会话是否已知'
        活=自身.所属上下文.获取服务('sessions',False)
        if 活 is not None and 活.获取(会话号) is not None:
            return True
        if 会话号 in 自身._会话头:
            return True
        自身.索引会话头列表(自身.所属上下文.sessionPersistence.列出())
        return 会话号 in 自身._会话头

    def _入队写操作(自身,操作:可调用)->object:
        '串行写'
        with 自身._写锁:
            自身._恢复挂起变更()
            try:
                return 操作()
            finally:
                自身.通知列表()

    def 初始化默认(自身,候选目录:str|None=None)->工作区实体|None:
        '首次使用时准备默认工作区。登记表与会话历史都非空时返回空，不建任何东西'
        状态=自身._要求状态()
        if len(状态.工作区标识)>0 or 自身.要求表项数()>0:
            return None
        if 自身._会话头 or len(自身._实体)>0:
            return None
        路径=候选目录 if 候选目录 is not None else 默认工作区工具.解析默认工作区目录()
        if not isinstance(路径,str) or 路径=='':
            return None
        def 创建作业()->工作区实体:
            '串行创建默认工作区'
            return 自身._按规范创建(路径规范化工具.规范化真实路径(路径),None)
        return 自身._入队写操作(创建作业)

    def 要求表项数(自身)->int:
        '域表当前的记录条数'
        return 自身._要求表().size

    def 改名(自身,标识:object,标题:object)->工作区实体:
        '改一份工作区的展示标题。返回改名后的实体'
        实体=自身._实体[标识] if 标识 in 自身._实体 else None
        if 实体 is None:
            raise 工作区错误('工作区注册表里没有这个工作区')
        if not isinstance(标题,str) or 标题.strip()=='':
            raise 工作区错误('工作区标题必须是非空字符串')
        def 改名作业()->工作区实体:
            '串行改名'
            return 实体.设标题(标题.strip())
        return 自身._入队写操作(改名作业)

class 工作区插件:
    '在宿主组合上挂载工作区注册表'
    依赖=['storageDomain','sessionPersistence']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身)->object:
        '注册表的初始化是生成器，原样交回由框架逐项收集拆除器'
        return 工作区注册表(自身.上下文).初始化()

__all__=[
    '工作区插件',
    '工作区错误','工作区未知会话错误','工作区顺序无效错误',
    '工作区活动会话错误','工作区已归档会话钉住错误','工作区移动无效错误',
    '工作区注册表','工作区域规格','工作区记录','目录工作区记录','工作区域状态',
    '环境记录','环境资源','路径规范化工具',
    '工作区行','工作区列表','工作区列表变了','默认工作区工具','默认工作区目录名',
]

default=工作区插件

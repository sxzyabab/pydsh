'jobs 服务的进程内提供方'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import math,threading
lazy from dataclasses import dataclass as 数据类
lazy from dataclasses import field as 字段默认
lazy from ...工具.线程调度 import 线程调度器
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...基础设施.通用工具 import 是否整值数
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...子进程.子进程 import 一次读取
lazy from ...内核.作用域 import 作用域层集,上下文作用域标签
lazy from ..后台任务 import (
    任务注册表,终态,任务投影,任务输出摘要,任务输出分块,
    任务读取结果,任务偏移读取,任务事件,任务事件入口,
)
lazy from . import (
    异常,
    事件,
    泵送,
    环,
)
lazy from .事件 import 任务层,任务事件枢纽
lazy from .泵送 import 守护输出源,泵送器,泵送汇
lazy from .环 import 追加选项,输出环
lazy from .异常 import 本地任务错误,本地任务参数非法,本地任务不存在,本地任务状态不允许,本地任务依赖缺席
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...子进程.子进程 import 一次读取

任务等待超时='TASK_WAIT_TIMEOUT'
默认每所有者并发=10
默认保留字节=256*1024
默认结算保留字节=16*1024
默认泵送轮询毫秒=150

class 任务配置(BaseModel):
    '注册表的四个字节与节拍上限。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    每所有者并发上限:int=Field(默认每所有者并发,alias='maxConcurrentJobsPerOwner',ge=1,description='同一所有者最多几个在跑任务')
    保留字节:int=Field(默认保留字节,alias='retainBytes',ge=1,description='在跑任务保留的输出字节')
    结算保留字节:int=Field(默认结算保留字节,alias='settledRetainBytes',ge=1,description='已结算任务保留的输出字节')
    泵送轮询毫秒:int=Field(默认泵送轮询毫秒,alias='pumpPollMs',ge=1,description='泵送输出的轮询间隔')

@数据类(frozen=True)
class 任务结局:
    '生产者交回的结局。status 是三种终态之一，detail 与 result 可缺席'
    状态名:str
    细节:str|None=None
    结果:object=None

    @classmethod
    def 从原始(类,结局:dict)->任务结局:
        '生产者给的字典；detail 与 result 缺键即没有'
        return 类(
            状态名=结局['status'],
            细节=结局['detail'] if 'detail' in 结局 else None,
            结果=结局['result'] if 'result' in 结局 else None,
        )

@数据类
class 任务状态:
    '一条任务在注册表里的进度行，以及指向任务记录的回指'
    进度:object=None
    任务:object=None

class 任务规格:
    '一次启动请求里已校验的部分。运行与输出源是回调，不做值包装'
    def __init__(自身,种类:str,标签:str,输出上限字节:int|None,运行:可调用,输出源:tuple,附着:bool=False):
        '记下已校验的字段'
        自身.种类=种类
        自身.标签=标签
        自身.输出上限字节=输出上限字节
        自身.运行=运行
        自身.输出源=输出源
        自身.附着=附着

    @classmethod
    def 从原始(类,规格:dict)->任务规格:
        '校验种类、标签、输出上限与附着标记；输出源可缺席'
        种类=规格['kind'] if 'kind' in 规格 else None
        if 种类 is None or len(种类)==0:
            raise 本地任务参数非法('非法的任务种类：需要非空字符串')
        标签=规格['label'] if 'label' in 规格 else None
        if 标签 is None or len(标签)==0:
            raise 本地任务参数非法('非法的任务标签：需要非空字符串')
        输出上限=规格['outputLimitBytes'] if 'outputLimitBytes' in 规格 else None
        if 输出上限 is not None:
            if not 是否整值数(输出上限) or 输出上限<=0:
                raise 本地任务参数非法('非法的 outputLimitBytes：需要正整数，实际得到 '+紧凑json编码(输出上限))
            输出上限=int(输出上限)
        附着=规格['attached'] if 'attached' in 规格 else None
        if 附着 is not None and not isinstance(附着,bool):
            raise 本地任务参数非法('非法的 attached：需要布尔，实际得到 '+紧凑json编码(附着))
        输出源=规格['output'] if 'output' in 规格 else None
        return 类(
            种类=种类,
            标签=标签,
            输出上限字节=输出上限,
            运行=规格['run'],
            输出源=() if 输出源 is None else tuple(输出源),
            附着=True if 附着 else False,
        )

class 生产者钩子:
    '生产者交回的完成与取消。两者都是回调，不做值包装'
    def __init__(自身,完成:object,取消:可调用|None=None):
        '完成必填，取消可缺席'
        自身.完成=完成
        自身.取消=取消

    @classmethod
    def 从原始(类,钩子:dict)->生产者钩子:
        'run 的返回值：done 必填，cancel 可缺席'
        return 类(完成=钩子['done'],取消=钩子['cancel'] if 'cancel' in 钩子 else None)

@数据类
class 任务句柄:
    '交给规格 run 的句柄。标识、追加、更新进度是生产者看到的名字'
    标识:str
    追加:object
    更新进度:object

@数据类
class 任务记录:
    '注册表里的一条可变任务。出包走转字典，事件仍用英文键'
    标识:str
    种类:str
    标签:str
    所有者:object
    状态名:str
    输出环:object
    进度状态:object
    已结算:object
    标记已结算:object
    取消:object
    输出上限字节:object=None
    模型游标:int=0
    结果已交付:bool=False
    细节:object=None
    结果:object=None
    开始毫秒:int=0
    结束毫秒:object=None
    终止原因:object=None
    结算原因:object=None
    泵送器:object=None
    等待方:set=字段默认(default_factory=set)
    溢出路径:list=字段默认(default_factory=list)
    附着:bool=False#前台调用方仍在等待时为真，脱离后转进后台名册

    def 是否终态(自身)->bool:
        'completed、killed、failed 三种结局'
        return 自身.状态名 in 终态

    def 属于(自身,调用方:object)->bool:
        '有主任务只对会话 id 匹配的调用方开放；无主任务对任何人开放'
        return 自身.所有者 is None or 自身.所有者.id==调用方

    def 记录溢出路径(自身,下标:int,路径:object):
        '按下标记下该源当前的溢出文件；源数增长时补空位'
        while len(自身.溢出路径)<=下标:
            自身.溢出路径.append(None)
        自身.溢出路径[下标]=路径

    def 转快照(自身)->任务投影:
        '出包快照。进程内只传这份对象'
        #源下标上的空位和重复路径不进快照
        所有者会话=None if 自身.所有者 is None else 自身.所有者.id
        溢出路径=[]
        见过的路径=set()
        for 路径 in 自身.溢出路径:
            if 路径 is None or 路径 in 见过的路径:
                continue
            见过的路径.add(路径)
            溢出路径.append(路径)
        return 任务投影(
            自身.标识,自身.种类,自身.标签,自身.状态名,自身.开始毫秒,
            任务输出摘要(自身.输出环.总量,自身.输出环.最早,tuple(溢出路径)),
            所有者会话,自身.输出上限字节,自身.进度状态.进度,自身.细节,自身.结束毫秒,
            自身.附着,
        )

class 本地任务插件(任务注册表):
    '内存里的 jobs 注册表'
    可选依赖=['agents']#解析所有者要在线智能体；没有注册表就当场报错
    Config=任务配置

    def __init__(自身,上下文:上下文,配置值:任务配置):
        '构造进程内注册表'
        super().__init__(上下文)
        自身.配置项=配置值
        自身.存储={}
        自身.计数器={}
        def 建层(作用域:object)->任务层:
            return 任务层(作用域)
        def 空变更():
            return
        自身.层集=作用域层集(建层,空变更)
        def 记录警告(消息:str):
            上下文.日志.警告(消息)
        自身.枢纽=任务事件枢纽(自身.层集,记录警告)
        自身.所有者清理={}
        自身.自用上下文=上下文
        def 拆除体()->可调用:
            def 拆除()->object:
                return 自身.拆除全部()
            return 拆除
        上下文.副作用(拆除体,'jobs teardown')

    @property
    def 事件(自身)->任务事件入口:
        '包外用 subscribe 登记。过滤和监听器交给枢纽'
        登记方=自身.ctx
        def 订阅(过滤:dict,监听器:可调用)->object:
            return 自身.枢纽.订阅(登记方,过滤,监听器)
        return 任务事件入口(订阅)

    def 启动(自身,规格:dict)->str:
        '启动并原子登记任务，返回签发的 id'
        #先解析所有者与控制器，再校验种类、标签、输出上限和并发
        所有者=自身.解析所有者(规格['owner'] if 'owner' in 规格 else None)
        if not 自身.服务所有者(所有者):
            raise 本地任务依赖缺席('后台任务不可用：没有任务控制器服务此智能体（请在其组合中加载 @deepseek-ai/dsh-tool-jobs）')
        已校验=任务规格.从原始(规格)
        if 所有者 is not None:
            自身.确保所有者清理(所有者)
        if 自身.活跃任务数(所有者)>=自身.配置项.每所有者并发上限:
            raise 本地任务状态不允许('此所有者的后台任务已达上限（上限：'+str(自身.配置项.每所有者并发上限)+'）；请用 job_kill 停掉不需要的任务，等它结束后再重试')
        #签发标识并跑生产者；终态时停泵并放开拆除等待
        种类=已校验.种类
        序号=自身.计数器[种类]+1 if 种类 in 自身.计数器 else 1
        自身.计数器[种类]=序号
        标识=种类+'-'+str(序号)
        环=输出环()
        状态=任务状态()
        def 追加(文本:str,选项:dict|None=None):
            自身.追加环(状态,环,文本,追加选项.从选项(选项),'producer')
        def 更新进度(行:str):
            自身.更新进度(状态,行)
        钩子=生产者钩子.从原始(已校验.运行(任务句柄(标识,追加,更新进度)))
        结算事件=threading.Event()#终态已写下
        停止泵=threading.Event()#置位后泵做最后一次抽干
        def 标记已结算():
            停止泵.set()#终态也结束轮询
            结算事件.set()#放开拆除等待
        #写入运行中记录并宣布 registered；有输出源就按轮询抽进环
        任务=任务记录(
            标识=标识,种类=种类,标签=已校验.标签,所有者=所有者,状态名='running',
            输出环=环,进度状态=状态,已结算=结算事件,标记已结算=标记已结算,
            取消=钩子.取消,输出上限字节=已校验.输出上限字节,开始毫秒=当前毫秒(),
            附着=已校验.附着,
        )
        状态.任务=任务
        自身.存储[标识]=任务
        自身.发出(任务事件('registered',任务.转快照()),所有者)
        if len(已校验.输出源)>0:
            def 泵追加(文本:str,选项:追加选项):
                自身.追加环(状态,环,文本,选项,'pump')
            任务.泵送器=泵送器.启动(
                [自身.守护源(任务,源) for 源 in 已校验.输出源],
                泵送汇(泵追加,任务.记录溢出路径),
                自身.配置项.泵送轮询毫秒,
                停止泵,
            )
        #生产者结束后停泵、抽干最后一次，再按结局结算
        def 监视生产者():
            try:
                值=钩子.完成.get()#阻塞到结局；失败由 get 抛出
            except BaseException as 错误:
                自身.自用上下文.日志.警告('jobs：任务 '+str(任务.标识)+' 的生产者完成承诺被拒绝（违反生产者约定）：'+str(错误))
                值={'status':'failed','detail':str(错误)}
            停止泵.set()
            抽干队列=任务.泵送器
            if 抽干队列 is not None:
                try:
                    泵结果=抽干队列.get()#阻塞到最后一次抽干
                    if isinstance(泵结果,BaseException):
                        raise 泵结果#抽干失败在本线程抛出
                except BaseException as 泵错误:
                    自身.自用上下文.日志.警告('jobs：任务 '+str(任务.标识)+' 的泵送失败：'+str(泵错误))
            自身.结算(任务,任务结局.从原始(值),任务.结算原因 if 任务.结算原因 is not None else 'producer')
        threading.Thread(target=监视生产者,daemon=True).start()
        return 标识

    def 列出(自身,调用方:object=None)->list:
        '列出调用方可见任务的新鲜快照。仍附着的前台任务不进名册'
        结果=[]
        for 任务 in list(自身.存储.values()):
            if 任务.附着:
                continue
            if 任务.属于(调用方):
                结果.append(任务.转快照())
        return 结果

    def 获取(自身,标识:object,调用方:object=None)->任务投影:
        '取非消费快照'
        return 自身.期望(标识,调用方).转快照()

    def 读取(自身,标识:object,调用方:object=None)->任务读取结果:
        '从模型游标消费输出环'
        return 自身.读取任务(自身.期望(标识,调用方))

    def 按偏移读取(自身,标识:object,起点:object,调用方:object=None)->任务偏移读取:
        '不移动模型游标的保留输出读取'
        任务=自身.期望(标识,调用方)
        if not 是否整值数(起点) or 起点<0:
            raise 本地任务参数非法('非法的输出读取偏移：需要非负整数，实际得到 '+紧凑json编码(起点))
        读=任务.输出环.从偏移读取(int(起点))
        分块=[]
        for 块 in 读.分块:
            分块.append(任务输出分块(块.偏移,块.文本,块.通道,块.缺口在前))
        return 任务偏移读取(tuple(分块),读.下一,读.有损)

    def 终止(自身,标识:object,调用方:object=None,原因:object=None)->str:
        '只标记并等生产者自己跑完'
        return 自身.终止任务(自身.期望(标识,调用方),原因)

    def 脱离(自身,标识:object,调用方:object=None):
        '把前台附着的任务转入后台名册。已脱离时无操作'
        任务=自身.期望(标识,调用方)
        if not 任务.附着:
            return
        任务.附着=False
        自身.发出(任务事件('detached',任务.转快照()),任务.所有者)

    def 等待(自身,标识:object,超时毫秒:object,调用方:object=None,信号:object=None)->任务投影:
        '阻塞到结算或超时，返回任务快照'
        return 自身.等待任务(自身.期望(标识,调用方),超时毫秒,信号)

    def 移除(自身,标识:object,调用方:object=None):
        '丢掉一条已结算记录'
        任务=自身.期望(标识,调用方)
        if not 任务.是否终态():
            raise 本地任务状态不允许('任务 '+str(标识)+' 仍是 '+str(任务.状态名)+'；请先终止并等待结算后再移除')
        自身.丢掉([任务])

    def 挂接控制器(自身,名称:object)->可调用:
        '挂接控制器，返回拆除器'
        令牌=object()
        def 追加(作用域层:任务层)->object:
            return 作用域层.控制器.追加(令牌)
        return 自身.层集.副作用(自身.ctx,追加,{'标签':'jobs.attachController()'})

    def 解析所有者(自身,会话:object)->object:
        '把规格的所有者会话解析成在线智能体'
        if 会话 is None:
            return None
        智能体表=自身.自用上下文.获取服务('agents',False)
        if 智能体表 is None:
            raise 本地任务依赖缺席('后台任务所有权需要智能体登记表（请加载 @deepseek-ai/dsh-agent）')
        所有者=智能体表.获取(会话)
        if 所有者 is None:
            raise 本地任务状态不允许('会话「'+str(会话)+'」没有活动智能体（后台任务所有者必须处于活动状态）')
        return 所有者

    def 服务所有者(自身,所有者:object=None)->bool:
        '已挂接的任务控制器能否收集并停止 owner 拥有的工作'
        if 自身.层集.全局.控制器:
            return True
        作用域=None if 所有者 is None else 上下文作用域标签.读取(所有者.ctx)
        for 作用域层 in 自身.层集.链上层(作用域):
            if 作用域层.控制器:
                return True
        return False

    def 活跃任务数(自身,所有者:object)->int:
        '统计一个精确所有者或共享无主桶里的权威活跃记录'
        计数=0
        for 任务 in 自身.存储.values():
            if 任务.所有者 is 所有者 and (任务.状态名=='running' or 任务.状态名=='stopping'):
                计数+=1
        return 计数

    def 期望(自身,标识:object,调用方:object=None)->任务记录:
        '查找并检查访问'
        if 标识 not in 自身.存储:
            raise 本地任务不存在('未知任务 '+str(标识))
        任务=自身.存储[标识]
        自身.断言访问(任务,调用方)
        return 任务

    def 断言访问(自身,任务:任务记录,调用方:object=None):
        '有主任务只对会话 id 匹配的调用方可达'
        if not 任务.属于(调用方):
            raise 本地任务不存在('任务 '+str(任务.标识)+' 属于另一个会话')

    def 发出(自身,事件:任务事件,所有者:object):
        '投递一次事件'
        自身.枢纽.发出(事件,所有者)

    def 读取任务(自身,任务:任务记录)->任务读取结果:
        '从模型游标消费环'
        读=任务.输出环.从偏移读取(任务.模型游标)
        任务.模型游标=任务.输出环.总量
        结果=None
        if 任务.是否终态() and (not 任务.结果已交付):
            结果=任务.结果
        if 结果 is not None:
            任务.结果已交付=True
        if 任务.是否终态():
            任务.输出环.修剪(自身.配置项.结算保留字节)
        分块=[]
        for 块 in 读.分块:
            分块.append(任务输出分块(块.偏移,块.文本,块.通道,块.缺口在前))
        return 任务读取结果(tuple(分块),读.有损,任务.转快照(),结果)

    def 终止任务(自身,任务:任务记录,原因:object=None)->str:
        '先调生产者取消再标 stopping；取消抛错时状态保持原样'
        if 任务.是否终态():
            return 'already-finished'
        #先写终止原因与结局起因，让取消期间已完成的结算仍能合入原因；取消抛错则恢复
        旧终止原因=任务.终止原因
        旧结算原因=任务.结算原因
        if 原因 is not None:
            任务.终止原因=原因
        任务.结算原因='kill'
        取消=任务.取消
        if 取消 is not None:
            try:
                取消(原因)
            except BaseException:
                任务.终止原因=旧终止原因
                任务.结算原因=旧结算原因
                raise
        if 任务.已结算.is_set() or 任务.是否终态():
            return 'requested'
        任务.状态名='stopping'
        自身.发出(任务事件('stopping',任务.转快照()),任务.所有者)
        return 'requested'

    def 等待任务(自身,任务:任务记录,超时毫秒:object,信号:object=None)->任务投影:
        '阻塞到结算或超时，返回任务快照'
        if (isinstance(超时毫秒,bool) or not isinstance(超时毫秒,(int,float))
            or not math.isfinite(超时毫秒) or 超时毫秒<=0):
            raise 本地任务参数非法('非法的等待超时：需要正的毫秒数，实际得到 '+紧凑json编码(超时毫秒))
        if 任务.是否终态():
            return 任务.转快照()
        唤醒事件=threading.Event()#结算或到时
        def 已结算时():
            任务.等待方.discard(已结算时)
            唤醒事件.set()
        def 到期():
            if 唤醒事件.is_set():
                return
            任务.等待方.discard(已结算时)
            唤醒事件.set()
        取消=None
        任务.等待方.add(已结算时)
        if 任务.是否终态():
            已结算时()#登记后已终态则不再等
        else:
            取消=线程调度器.排期(超时毫秒,到期)
        唤醒事件.wait()
        if 取消 is not None:
            取消()
        return 任务.转快照()

    def 追加环(自身,状态:任务状态,环:输出环,文本:str,选项:追加选项,写方:str):
        '追加一块。已结算的生产者写入记日志并丢掉'
        任务=状态.任务
        if 任务 is not None and 任务.是否终态():
            if 写方=='producer':
                自身.自用上下文.日志.警告('jobs：向已结算任务 '+str(任务.标识)+' 追加的输出已丢弃')
            return
        if not 环.追加(文本,选项,自身.配置项.保留字节):
            return
        if 任务 is not None:
            自身.发出输出(任务)

    def 守护源(自身,任务:任务记录,源:dict)->守护输出源:
        '包含失败的拉取源：首次抛错后读作已耗尽。源是规格里的字典，只有 read 与可选 channel'
        失败=False
        通道=源['channel'] if 'channel' in 源 else None
        def 读取(起点:int)->一次读取:
            nonlocal 失败
            if 失败:
                return 一次读取('',起点,False)
            try:
                return 源['read'](起点)
            except BaseException as 错误:
                失败=True
                自身.自用上下文.日志.警告('jobs：任务 '+str(任务.标识)+' 的输出来源失败，流在此停止：'+str(错误))
                return 一次读取('',起点,False)
        return 守护输出源(读取,通道)

    def 发出输出(自身,任务:任务记录):
        '宣布环前进'
        所有者会话=None if 任务.所有者 is None else 任务.所有者.id
        自身.发出(任务事件('output',标识=任务.标识,总量=任务.输出环.总量,所有者=所有者会话),任务.所有者)

    def 更新进度(自身,状态:任务状态,行:str):
        '替换进度行'
        任务=状态.任务
        if 任务 is not None and 任务.是否终态():
            自身.自用上下文.日志.警告('jobs：已结算任务 '+str(任务.标识)+' 的进度更新已丢弃')
            return
        状态.进度=行
        if 任务 is not None:
            自身.发出(任务事件('progress',任务.转快照()),任务.所有者)

    def 结算(自身,任务:任务记录,结局:任务结局,起因:str):
        '记录第一次终态结局，释放等待者，然后宣布完成'
        if 任务.是否终态():
            return
        任务.状态名=结局.状态名
        if 结局.状态名=='killed' and 任务.终止原因 is not None:
            任务.细节=(结局.细节+'; '+任务.终止原因) if 结局.细节 is not None else 任务.终止原因
        elif 结局.细节 is not None:
            任务.细节=结局.细节
        任务.进度状态.进度=None
        任务.结果=结局.结果
        任务.结束毫秒=当前毫秒()
        未消费=任务.输出环.总量-任务.模型游标
        任务.输出环.修剪(max(自身.配置项.结算保留字节,未消费))
        等待决议器=list(任务.等待方)
        任务.等待方.clear()
        for 决议 in 等待决议器:
            决议()
        任务.标记已结算()
        自身.发出(
            任务事件('settled',任务.转快照(),起因=起因,已等待=len(等待决议器)>0),
            任务.所有者,
        )
        自身.发出输出(任务)

    def 确保所有者清理(自身,所有者:object):
        '经精确所有者的作用域挂接一次被等待的清理'
        if 所有者 in 自身.所有者清理:
            return
        def 执行体()->可调用:
            def 拆除()->object:
                自身.所有者清理.pop(所有者,None)
                return 自身.拆除所属(所有者)
            return 拆除
        拆下=所有者.ctx.副作用(执行体,'jobs.ownerCleanup()')
        自身.所有者清理[所有者]=拆下

    def 取消未结算任务(自身,任务列表:list,原因:str):
        '拆除前取消未结算任务；取消抛错则强制失败，避免拆除卡死'
        for 任务 in 任务列表:
            if 任务.是否终态():
                continue
            任务.结算原因='teardown'
            try:
                if 任务.取消 is not None:
                    任务.取消(原因)
                任务.状态名='stopping'
                自身.发出(任务事件('stopping',任务.转快照()),任务.所有者)
            except BaseException as 错误:
                细节='拆除时取消失败，工作可能成为孤儿：'+str(错误)
                自身.自用上下文.日志.警告('jobs：拆除时取消 '+str(任务.标识)+' 抛错；任务记录强制失败，工作可能成为孤儿：'+str(错误))
                自身.结算(任务,任务结局('failed',细节),'teardown')

    def 拆除所属(自身,所有者:object):
        '阻塞到终态记录，并丢掉一个精确智能体生命周期拥有的每一条任务'
        拥有的任务=[任务 for 任务 in list(自身.存储.values()) if 任务.所有者 is 所有者]
        自身.取消未结算任务(拥有的任务,'所有者已拆除')
        for 任务 in 拥有的任务:
            任务.已结算.wait()
        自身.丢掉(拥有的任务)

    def 丢掉(自身,任务列表:list):
        '丢掉已结算记录并宣布每条 removed'
        for 任务 in 任务列表:
            自身.存储.pop(任务.标识,None)
            自身.发出(任务事件('removed',任务.转快照()),任务.所有者)

    def 拆除全部(自身):
        '取消在线任务并等其结算，再拆掉所有者效果'
        全部=list(自身.存储.values())
        自身.取消未结算任务(全部,'任务服务已拆除')
        for 任务 in 全部:
            任务.已结算.wait()
        自身.丢掉(全部)
        所有者清理列表=list(自身.所有者清理.values())
        自身.所有者清理.clear()
        for 清理 in 所有者清理列表:
            清理()

__all__=[
    '任务等待超时','默认每所有者并发','默认保留字节','默认结算保留字节',
    '默认泵送轮询毫秒','配置',
    '本地任务错误','本地任务插件',
]
default=本地任务插件

'恢复被上一次宿主进程中断的会话，并把进度留给界面读。标记表示回合打开过或被拆除取消；启动按稳定标志套策略，真正恢复时才看投影'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import threading
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件
import uuid
from concurrent.futures import Future as 完成凭证
from dataclasses import dataclass as 数据类
from enum import Enum as 枚举
from ...依赖.cordis import 服务
from ...依赖.schemastery import 未传参
from ...工具.线程调度 import 线程调度器
from ...存储.存储域 import 域错误
from ...存储.存储 import 存储错误
from ...模型后端.llm import 消息工具
from ...基础设施.通用工具 import 当前毫秒
from ...工具.超时 import 定时器延迟上限毫秒
from ...api.会话控制器 import 远程错误
from .异常 import 会话自动恢复错误,会话已不存在,写者占用
from .类型 import 可报告状态表,策略表,构造候选,构造报告条目,生成初始视图,恢复视图,运行报告
from .领域 import 未落盘码,继续文本,自动恢复域,轮次投影定义,是否被打断

__all__=[
    '会话自动恢复服务','恢复结局','配置模式','配置值校验','配置','恢复等待毫秒',
]

#等一条在途恢复结束的上限。Python 线程不能被强杀，超时只表示没等到
恢复等待毫秒=60000

#一次恢复可以抛出来的失败。解析智能体走远程错误，落盘走存储错误，域操作走域错误
恢复失败类型=(远程错误,存储错误,域错误,会话自动恢复错误)

class 恢复结局(枚举):
    '一次恢复尝试的五种落点。只有已送达与未落盘算真的继续了会话'
    被取代='被取代'
    已结束='已结束'
    未武装='未武装'
    已送达='已送达'
    未落盘='未落盘'

def 读取策略(数据:dict,字段名:str,缺省:str)->str:
    '策略字段只接受三个取值之一。缺席才算缺省，写出非法值一律拒绝'
    if 字段名 not in 数据 or 数据[字段名] is None:
        取值=缺省
    else:
        取值=数据[字段名]
    if 取值 not in 策略表:
        raise 会话自动恢复错误(
            f'会话自动恢复：{字段名} 必须是 resume、ask 或 off，收到的是 {取值!r}',
        )
    return 取值

def 读取整数(数据:dict,字段名:str,缺省:int,最小:int,最大:int|None=None)->int:
    '整数配置项。布尔不是整数，超出上下限一律拒绝'
    if 字段名 not in 数据 or 数据[字段名] is None:
        取值=缺省
    else:
        取值=数据[字段名]
    if isinstance(取值,bool) or not isinstance(取值,int):
        raise 会话自动恢复错误(f'会话自动恢复：{字段名} 必须是整数，收到的是 {取值!r}')
    上界='无上限' if 最大 is None else str(最大)
    if 取值<最小 or (最大 is not None and 取值>最大):
        raise 会话自动恢复错误(
            f'会话自动恢复：{字段名} 必须在 {最小} 到 {上界} 之间，收到的是 {取值}',
        )
    return 取值

@数据类(frozen=True)
class 自动恢复配置:
    '校验后的会话自动恢复部署设置'
    策略:str
    未稳定策略:str
    稳定毫秒:int
    并发:int
    选择上限:int

def 配置值校验(数据:object)->自动恢复配置:
    '五个字段的缺省与上游一致：正常重启续跑、反复崩溃先问、稳定一分钟、并发两条、卡片列十条'
    if not isinstance(数据,dict):
        raise 会话自动恢复错误('会话自动恢复：配置必须是对象')
    return 自动恢复配置(
        读取策略(数据,'policy','resume'),
        读取策略(数据,'unsettledPolicy','ask'),
        读取整数(数据,'settleMs',60000,0,定时器延迟上限毫秒),
        读取整数(数据,'concurrency',2,1),
        读取整数(数据,'selectionLimit',10,0),
    )

class 配置模式:
    '供加载器在启动前调用的配置校验'
    def 校验数据(自身,数据:object=未传参)->自动恢复配置:
        '缺省当空对象，补齐后返回完整配置字典'
        if 数据 is 未传参 or 数据 is None:
            数据={}
        return 配置值校验(数据)

配置=配置模式()

def 收成控制器失败(错误:object)->object:
    '会话控制器的远程错误按码收成恢复处置。码是线协议字段，只在这里读'
    if isinstance(错误,远程错误) and 错误.code=='session/not-found':
        收成=会话已不存在(str(错误))
        收成.__cause__=错误
        return 收成
    if isinstance(错误,远程错误) and 错误.code=='session/writer-held':
        收成=写者占用(str(错误))
        收成.__cause__=错误
        return 收成
    return 错误

def 取错误码(错误:object)->str|None:
    '卡片要显示的线上码。没有就不写。不拿它做分支'
    if 'code' in 错误.__dict__ and isinstance(错误.code,str) and len(错误.code)>0:
        return 错误.code
    return None

def 取全局槽(域:object)->object:
    '域实现把全局槽挂在 global 这个名字下。global 是 Python 关键字，点号写不出来，只能按名字取'
    return getattr(域,'global')

def 带标题标记(标题:object)->dict:
    '有标题就带标题，没有就是空标记。标记是跨包 dict，键保持上游原文'
    if 标题 is None:
        return {}
    return {'title':标题}

def 清除标记(当前:object):
    '下一标记为空，写入时就是删掉这一行'
    return None

@数据类
class 在途恢复:
    '一条正在跑的恢复：候选标识与跑它的完成凭证'
    会话标识:str
    完成:object

class 会话自动恢复服务(服务):
    '启动时续跑被打断的会话，并把进度与结果留给界面读'
    依赖=['agents','sessions','storageDomain','sessionController','sessionProjections']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与已校验配置，建好候选表、队列、订阅者与视图'
        super().__init__(上下文,'sessionAutoResume')
        自身.上下文=上下文
        自身.配置=配置.校验数据(配置值)
        自身.开始时刻=当前毫秒()
        自身.运行标识=f'{自身.开始时刻}-{uuid.uuid4().hex[:6]}'
        自身.锁=threading.RLock()
        自身.条目={}
        自身.队列=[]
        自身.在途=[]
        自身.订阅者=set()
        自身.已继续=set()
        自身.前次报告={}
        自身.视图=生成初始视图(自身.配置.选择上限)
        自身.稳定取消=None
        自身.停止中=False
        自身.域=None

    def 初始化(自身):
        '登记投影与存储域，读回上一次运行的痕迹，再套用启动策略'
        上下文=自身.上下文
        #先把寿命挂上：后面任何一步失败，拆除器都能把已经打开的东西关掉
        自身.登记寿命()
        上下文.sessionProjections.登记(轮次投影定义)
        自身.域=上下文.storageDomain.open(自动恢复域)
        前次运行='settled' if 取全局槽(自身.域).get()['settled'] else 'unsettled'
        #先写下未稳定再开始任何恢复：这之后进程若停掉，下一次启动看到的就是未稳定
        {'settled':False} >> 取全局槽(自身.域)
        for 运行标识,报告 in 自身.域.runs.entries():
            自身.前次报告[运行标识]=运行报告.从原始(报告)
        自身.视图=恢复视图(前次运行,自身.视图.选择上限,自身.视图.条目,自身.视图.较早运行)
        上下文.监听('session/event',自身.观察)
        #第一次武装不写盘：启动时已经存过未稳定
        自身.武装稳定()
        try:
            自身.扫描(前次运行)
        except (存储错误,域错误) as 错误:
            #扫描失败只让这一次启动少续几个会话，标记留着给下一次启动
            上下文.日志.警告('会话自动恢复：启动扫描中断，被中断的会话仍带着标记留给下一次启动')
            上下文.日志.调试(错误)
        自身.发布()
        自身.泵()

    def 登记寿命(自身):
        '拆除时停牌、退掉定时、通知订阅者、等在途恢复结束，最后关域'
        上下文=自身.上下文
        def 拆除():
            自身.停止中=True
            if 自身.稳定取消 is not None:
                自身.稳定取消()
                自身.稳定取消=None
            with 自身.锁:
                订阅者=list(自身.订阅者)
                在途=list(自身.在途)
            for 通知 in 订阅者:
                通知()
            for 一条 in 在途:
                自身.等一条恢复(一条)
            if 自身.域 is not None:
                自身.域.close()
                自身.域=None
        上下文.副作用(拆除,'sessionAutoResume.storage')

    def 等一条恢复(自身,一条:在途恢复):
        '拆除路径上等一条恢复。线程无法强杀，没等到就必须如实报出来，不许当成已停止'
        try:
            一条.完成.result(timeout=恢复等待毫秒/1000.0)
        except TimeoutError:
            自身.上下文.日志.警告(
                f'会话自动恢复：拆除时仍有一条恢复没有结束（会话 {一条.会话标识}）',
            )

    def 读取视图(自身)->dict:
        '当前这一帧。界面每次拿到通知后读它，拿到的是整份而不是增量'
        with 自身.锁:
            return 自身.视图.转字典()

    def 订阅(自身,通知:可调用)->可调用:
        '登记一个变更通知，返回退订器。通知都在状态已经落定之后发出'
        with 自身.锁:
            自身.订阅者.add(通知)
        def 退订():
            with 自身.锁:
                自身.订阅者.discard(通知)
        return 退订

    def 决定(自身,决定:object):
        '''套用一次用户决定。

        选中的待决定会话进恢复队列；放弃的待决定会话连标记一起忘掉；放弃的已结束条目从
        本次运行的报告里移除；确认的较早运行报告被删掉。其他状态的标识一律忽略
        '''
        if not isinstance(决定,dict):
            raise 会话自动恢复错误('会话自动恢复：决定必须是对象')
        #确认过的较早运行报告删掉
        确认=决定.get('acknowledge')
        if 确认 is not None:
            for 运行标识 in 确认:
                if 运行标识 not in 自身.前次报告:
                    continue
                del 自身.前次报告[运行标识]
                自身.删除较早报告(运行标识)
        #待决定的进恢复队列
        续跑=决定.get('resume')
        if 续跑 is not None:
            for 会话标识 in 续跑:
                with 自身.锁:
                    条目=自身.条目.get(会话标识)
                    if 条目 is None or 条目.状态!='awaiting-decision':
                        continue
                    自身.条目[会话标识]=构造候选(会话标识,条目.标题,'queued')
                    自身.队列.append(会话标识)
                自身.标记(会话标识,保留当前标题)
        #待决定的连标记忘掉，已结束的从本次报告拿掉
        放弃=决定.get('dismiss')
        if 放弃 is not None:
            for 会话标识 in 放弃:
                with 自身.锁:
                    条目=自身.条目.get(会话标识)
                    状态=None if 条目 is None else 条目.状态
                if 状态=='awaiting-decision':
                    自身.忘记(会话标识)
                elif 状态 in 可报告状态表:
                    with 自身.锁:
                        自身.条目.pop(会话标识,None)
        自身.保存报告()
        自身.发布()
        自身.泵()

    def 观察(自身,派发对象:object,会话:会话,事件:会话事件):
        '子智能体的会话不标记；回合开始、结束与改标题都刷新标记'
        if 会话.header.get('origin')=='subagent':
            return
        类型名=事件.类型
        if 类型名=='turn/start':
            自身.回合开始(会话)
        elif 类型名=='turn/end':
            #被智能体拆除取消的回合保留标记，那是下一条启动要续跑的
            原因=事件.数据.get('reason')
            if not isinstance(原因,dict):
                自身.标记(会话.id,清除标记)
                return
            已放弃=原因.get('kind')=='aborted' and 原因.get('reason',{}).get('kind')=='disposed'
            if not 已放弃:
                自身.标记(会话.id,清除标记)
        elif 类型名=='session/title':
            自身.标记为标题(会话.id,事件.数据['title'])

    def 回合开始(自身,会话:会话):
        '别人接着跑的会话不再需要本服务；随后把最新标题落成标记'
        with 自身.锁:
            条目=自身.条目.get(会话.id)
            状态=None if 条目 is None else 条目.状态
            if 状态 in ('awaiting-decision','queued'):
                自身.条目.pop(会话.id,None)
                要发布=True
            else:
                要发布=False
                if 状态=='resuming':
                    自身.已继续.add(会话.id)
        if 要发布:
            自身.发布()
        #回合开始的标记一定要落下来：没有标题时写一份空标记，也是这一回合打开过的凭据
        投影=自身.上下文.sessionProjections.状态(会话,'sessionAutoResumeTurn')
        标题=None if 投影 is None else 投影['title']
        def 回合标记(当前:object)->dict:
            return 带标题标记(标题)
        自身.标记(会话.id,回合标记)

    def 标记为标题(自身,会话标识:str,标题:str):
        '改标题只刷新已经存在的标记，其它键一律照旧。标记本来就没有时不留痕'
        def 换标题(当前:object)->dict|None:
            if 当前 is None:
                return None
            换过标题=dict(当前)
            换过标题['title']=标题
            return 换过标题
        自身.标记(会话标识,换标题)

    def 扫描(自身,前次运行:str):
        '''只凭标记套用启动策略。

        本进程里还在跑的会话（例如插件重新加载）保留标记并跳过；策略为 off 就忘掉；ask 列成
        待决定；resume 直接排队。是否被打断留到真正恢复时再判断，不在这里读日志
        '''
        标记表=自身.域.running
        选中=自身.配置.策略 if 前次运行=='settled' else 自身.配置.未稳定策略
        for 会话标识,标记 in 标记表.entries():
            智能体=自身.上下文.agents.获取(会话标识)
            if 智能体 is not None and 智能体.状态=='running':
                continue
            策略=选中
            #ask 下没定的会话，下一次启动仍要问，即使这一次运行已经稳住了
            if 标记.get('awaitingDecision') is True and 选中=='resume':
                策略='ask'
            if 策略=='off':
                自身.标记(会话标识,清除标记)
                continue
            状态='awaiting-decision' if 策略=='ask' else 'queued'
            with 自身.锁:
                自身.条目[会话标识]=构造候选(会话标识,标记.get('title'),状态)
                if 策略=='resume':
                    自身.队列.append(会话标识)
            if 策略=='ask':
                自身.标记(会话标识,标记等人决定)

    def 泵(自身):
        '有空位就从队列里取一条交给恢复线程'
        while True:
            with 自身.锁:
                if 自身.停止中 or len(自身.在途)>=自身.配置.并发:
                    return
                if len(自身.队列)==0:
                    return
                会话标识=自身.队列.pop(0)
                一条=在途恢复(会话标识,完成凭证())
                自身.在途.append(一条)
            自身.起恢复线程(一条)

    def 起恢复线程(自身,一条:在途恢复):
        '每一条恢复一条工作线程。线程入口自己结算完成凭证，拆除才不会等空'
        def 线程体():
            自身.跑一条恢复(一条)
        线程调度器.启动线程('D4',线程体,'session-auto-resume')

    def 跑一条恢复(自身,一条:在途恢复):
        '工作线程主体：恢复一次，结算凭证，再放开空位。失败已经在恢复里记成候选状态'
        try:
            自身.恢复一个(一条.会话标识)
        except BaseException as 错误:
            #线程入口是唯一允许收全量异常的位置：没人接住它，凭证就永远不结算
            自身.上下文.日志.警告(f'会话自动恢复：恢复线程异常退出（会话 {一条.会话标识}）')
            自身.记录失败(一条.会话标识,收成控制器失败(错误))
        finally:
            if not 一条.完成.done():
                一条.完成.set_result(None)
            with 自身.锁:
                if 一条 in 自身.在途:
                    自身.在途.remove(一条)
            自身.泵()

    def 恢复一个(自身,会话标识:str):
        '''加载会话并继续它。

        停止中、别人已经开始回合、或智能体正忙时跳过；最近一个回合没有被中断就忘掉标记、
        不发送消息。继续消息只在未稳定状态确实存下去之后才发送
        '''
        with 自身.锁:
            条目=自身.条目.get(会话标识)
            if 条目 is None or 条目.状态!='queued':
                return
            自身.条目[会话标识]=构造候选(会话标识,条目.标题,'resuming')
        自身.发布()
        def 一次恢复()->恢复结局:
            return 自身.执行一次恢复(会话标识)
        try:
            结局=自身.上下文.agents.无发起方(一次恢复)
        except 恢复失败类型 as 错误:
            自身.记录失败(会话标识,收成控制器失败(错误))
            return
        finally:
            #这一轮已经结束，下一轮恢复不该再看见上一轮留下的痕迹
            with 自身.锁:
                自身.已继续.discard(会话标识)
        自身.按结局处理(会话标识,结局)

    def 执行一次恢复(自身,会话标识:str)->恢复结局:
        '解析会话、判断是否被打断、发送继续消息，再等持久化确认'
        解析结果=自身.上下文.sessionController.解析智能体(会话标识)
        if isinstance(解析结果,dict) and 'error' in 解析结果:
            raise 解析结果['error']
        智能体=解析结果['agent']
        if 自身.被取代(会话标识,智能体):
            return 恢复结局.被取代
        状态=自身.上下文.sessionProjections.状态(智能体.session,'sessionAutoResumeTurn')
        if not 是否被打断(状态):
            return 恢复结局.已结束
        #继续消息若把宿主搞崩，下一次启动必须看到未稳定，所以先把这个状态存下去
        已武装=自身.武装稳定()
        if 自身.被取代(会话标识,智能体):
            return 恢复结局.被取代
        if not 已武装:
            return 恢复结局.未武装
        智能体.后续(消息工具.创建用户消息({
            'content':[{'type':'text','text':继续文本}],
            'source':{'kind':'session-auto-resume'},
        }))
        try:
            return 恢复结局.已送达 if 自身.上下文.sessions.落盘(智能体.session) else 恢复结局.未落盘
        except 存储错误 as 错误:
            #消息已经排队、回合照常开跑，落盘失败不算恢复失败
            自身.上下文.日志.警告(f'会话自动恢复：继续消息没能落盘（会话 {会话标识}）')
            自身.上下文.日志.调试(错误)
            return 恢复结局.未落盘

    def 被取代(自身,会话标识:str,智能体:object)->bool:
        '停止中、别人已经开始回合、或智能体仍在跑，都说明这一次恢复不该继续'
        with 自身.锁:
            if 自身.停止中 or 会话标识 in 自身.已继续:
                return True
        return 智能体.状态=='running'

    def 按结局处理(自身,会话标识:str,结局:恢复结局):
        '把一次恢复的落点翻成候选状态与报告'
        if 结局 is 恢复结局.被取代:
            with 自身.锁:
                自身.条目.pop(会话标识,None)
            自身.发布()
            return
        if 结局 is 恢复结局.已结束:
            自身.忘记(会话标识)
            自身.发布()
            return
        if 结局 is 恢复结局.未武装:
            自身.更新条目(会话标识,'failed','恢复开始前的未稳定状态没能存进存储',None)
            return
        if 结局 is 恢复结局.已送达:
            自身.更新条目(会话标识,'resumed',None,None)
            return
        错误='会话持久化没有确认继续消息，它可能不在已存日志里'
        自身.上下文.日志.警告(f'会话自动恢复：{错误}（会话 {会话标识}）')
        自身.更新条目(会话标识,'resumed',错误,未落盘码)

    def 记录失败(自身,会话标识:str,错误:object):
        '失败留在卡片与报告里，不重试'
        if isinstance(错误,会话已不存在):
            #标记可以活得比会话久，没有东西可继续，也没有东西可报告
            自身.上下文.日志.调试(f'会话自动恢复：会话已不存在，忘掉它的标记（会话 {会话标识}）')
            自身.忘记(会话标识)
            自身.发布()
            return
        自身.上下文.日志.警告(f'会话自动恢复：恢复会话失败（会话 {会话标识}）')
        自身.上下文.日志.调试(错误)
        if isinstance(错误,写者占用):
            #另一个进程持有该会话的写入权，标记留给它
            错误码='session/writer-held'
        else:
            自身.标记(会话标识,清除标记)
            错误码=取错误码(错误)
        说明=str(错误) if len(str(错误))>0 else type(错误).__name__
        自身.更新条目(会话标识,'failed',说明,错误码)

    def 武装稳定(自身)->bool:
        '''重开稳定计时；在它到点前停掉的进程会留下未稳定。

        已经有计时器时先把状态写回未稳定，因此每次恢复开始都会留下痕迹
        '''
        def 写未稳定(域:object):
            '这一次运行还没稳住'
            {'settled':False} >> 取全局槽(域)
        存储结果=True
        if 自身.稳定取消 is not None:
            自身.稳定取消()
            if 取全局槽(自身.域).get()['settled']:
                存储结果=自身.写入(写未稳定)
        自身.稳定取消=线程调度器.排期(自身.配置.稳定毫秒,自身.标记稳定)
        return 存储结果

    def 标记稳定(自身):
        '稳定时长到点，记下这一次运行已经稳住了'
        自身.稳定取消=None
        def 写稳定(域:object):
            '这一次运行已经稳住了'
            {'settled':True} >> 取全局槽(域)
        自身.写入(写稳定)

    def 更新条目(自身,会话标识:str,状态:str,错误:object,错误码:object):
        '改一个恢复线程独占的候选状态。恢复期间没有别的路径删它'
        with 自身.锁:
            条目=自身.条目.get(会话标识)
            标题=None if 条目 is None else 条目.标题
            自身.条目[会话标识]=构造候选(会话标识,标题,状态,错误,错误码)
        自身.保存报告()
        自身.发布()

    def 保存报告(自身):
        '把本次运行已结束的条目存成报告；一条不剩就把报告删掉'
        with 自身.锁:
            条目列表=[构造报告条目(条目,条目.状态,条目.错误,条目.错误码)
                for 条目 in 自身.条目.values() if 条目.状态 in 可报告状态表]
        def 写报告(域:object):
            表=域.runs
            if len(条目列表)>0:
                表[自身.运行标识]={'startedAt':自身.开始时刻,'items':[项.转字典() for 项 in 条目列表]}
                return
            if 自身.运行标识 in 表:
                del 表[自身.运行标识]
        自身.写入(写报告)

    def 删除较早报告(自身,运行标识:str):
        '删掉被用户确认过的那一份较早报告。键由这一次调用固定下来'
        def 删报告(域:object):
            域.runs.pop(运行标识,None)
        自身.写入(删报告)

    def 忘记(自身,会话标识:str):
        '从视图里摘掉候选，并把它在存储里的标记删掉'
        with 自身.锁:
            自身.条目.pop(会话标识,None)
        自身.标记(会话标识,清除标记)

    def 标记(自身,会话标识:str,下一标记:可调用):
        '按下一标记写入或删除；内容没变的标记不落盘。下一标记在写入时才按当前值算'
        def 写标记(域:object):
            表=域.running
            当前=表.get(会话标识)
            新标记=下一标记(当前)
            if 新标记 is None:
                if 当前 is not None:
                    del 表[会话标识]
                return
            if 当前 is None:
                表[会话标识]=新标记
                return
            标题变了=当前.get('title')!=新标记.get('title')
            决定变了=当前.get('awaitingDecision')!=新标记.get('awaitingDecision')
            if 标题变了 or 决定变了:
                表[会话标识]=新标记
        自身.写入(写标记)

    def 写入(自身,操作:可调用)->bool:
        '同步执行一次存储写入。停止中或域已关就不写，返回是否写成功'
        if 自身.停止中 or 自身.域 is None:
            return False
        try:
            操作(自身.域)
        except (存储错误,域错误) as 错误:
            #丢一次标记最多少续一次或重问一次，服务本身继续跑
            自身.上下文.日志.警告('会话自动恢复：存储写入失败')
            自身.上下文.日志.调试(错误)
            return False
        return True

    def 发布(自身):
        '换一份新视图，再在锁外通知全部订阅者'
        with 自身.锁:
            #开始时刻可能撞在同一毫秒，排序键带上插入序号，免得退化成比较两个视图字典
            待排=[]
            序号=0
            for 运行标识,报告 in 自身.前次报告.items():
                待排.append((报告.开始时刻,序号,{
                    'runId':运行标识,'startedAt':报告.开始时刻,
                    'items':[项.转字典() for 项 in 报告.条目],
                }))
                序号=序号+1
            待排.sort()
            前次列表=[视图 for _,_,视图 in 待排]
            自身.视图=恢复视图(
                自身.视图.前次运行,自身.配置.选择上限,
                tuple(自身.条目.values()),tuple(前次列表),
            )
            订阅者=list(自身.订阅者)
        for 通知 in 订阅者:
            通知()

def 标记等人决定(当前:object)->dict|None:
    '改成等人决定并保留已有标题。本来没有标记时什么都不写'
    if 当前 is None:
        return None
    标记={'awaitingDecision':True}
    if 当前.get('title') is not None:
        标记['title']=当前['title']
    return 标记

def 保留当前标题(当前:object)->dict:
    '把标记重写成只带当前标题的形态，与上游 titled() 一致：没有标记时给空标记'
    if 当前 is None:
        return {}
    return 带标题标记(当前.get('title'))

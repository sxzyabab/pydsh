'界面上的终端状态。直接调用本树终端调用的对象与生成器，不经远程调用'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from threading import Event as 事件#画面确认与刷新汇合
lazy from threading import RLock as 可重入锁#输入记账
lazy from threading import current_thread as 当前线程#重入与拆除
lazy from collections import deque#尚未发出的输入
lazy from threading import Thread as 线程#后台刷新
lazy from ....基础设施.通用工具 import utf8字节数
lazy from ....api.终端控制器 import (
    终端视图错误,
    终端输出非法,
    终端上限错误,
    终端不可用,
    终端控制器错误工具,
)
lazy from .命令解释器偏好 import 偏好工具
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['终端视图','终端状态变了']

终端状态变了='sidebar-terminal/changed'#终端视图模型广播


class 结算工具:
    '造一次可等待的结算'

    @staticmethod
    def 新建结算()->事件:
        '一次可等待的结算。失败写在结算上'
        结算=事件()
        结算.错误=None
        return 结算


class 终端视图:
    '视图活过 DOM 卸挂。只有明确关闭才结束进程'
    def __init__(自身,上下文:上下文,会话标识:str,终端调用:object,标识:str,缺失则创建:bool=True,命令解释器路径:str|None=None,保持:可调用|None=None):
        '记下上下文、会话、终端调用、身份，以及新标签才允许分配'
        自身._上下文=上下文
        自身._会话标识=会话标识
        自身._终端调用=终端调用
        自身.标识=标识
        自身._缺失则创建=缺失则创建#已列出的终端不能悄悄换掉
        自身._命令解释器路径=命令解释器路径
        自身._保持=保持#输出附着前要等的窗口确认
        自身.快照={'phase':'idle','writable':False}
        自身._流=None
        自身._已挂=False#DOM 还在
        自身._附着=None
        自身._待渲染=None#等界面确认的修订
        自身._修订=0
        自身._创建中=None
        自身._加载中=None
        自身._关闭中=None
        自身._跑线程=None
        自身._消费线程=None
        自身._锁=可重入锁()

    def 读状态(自身)->dict:
        '当前终端状态。两次变化之间是同一个对象'
        return 自身.快照

    def 挂载(自身)->可调用:
        '接上 DOM 寿命。返回的卸挂不结束进程'
        自身._已挂=True
        if 自身.读状态().get('info') is None:#还没有进程信息
            线=线程(target=自身.刷新,daemon=True)#不挡住挂载
            线.start()
        else:#已经有进程，重新附着
            自身.连接()

        def 卸挂()->object:
            '卸挂只拆流。失败返回，不抛'
            try:
                自身._已挂=False
                自身._拆除附着()#进程继续
            except Exception:#拆流失败不抛
                return None
            return None

        return 卸挂

    def 刷新(自身):
        '启动或恢复这个标签。同一次刷新不重复跑。重入直接返回'
        with 自身._锁:#补丁回调里又进来就并到同一次
            if 自身._跑线程 is 当前线程():
                return
            if 自身._创建中 is not None:
                等待=自身._创建中
                要跑=False
            elif 自身._加载中 is not None:
                等待=自身._加载中
                要跑=False
            elif 自身._关闭中 is not None or not 自身._已挂:#已关或已拆
                return
            else:
                等待=None
                要跑=True
                自身._加载中=结算工具.新建结算()
                自身._跑线程=当前线程()
        if not 要跑:#已有同一次，等它结束
            if 等待 is not None:
                等待.wait()
            return
        自身._补丁({'phase':'loading','error':None,'issue':None})
        try:#先读环境和已有终端，再创建或收养
            环境=自身._终端调用.读取环境(自身._会话标识,None)
            可用=自身._终端调用.列出终端(自身._会话标识)
            if 自身._已停():
                return
            自身._补丁({'environment':环境})
            信息=None
            for 终端信息 in 可用:
                if 终端信息['id']==自身.标识:
                    信息=终端信息
                    break
            if 信息 is not None:
                自身._收养(信息)
            elif 自身._缺失则创建:#新标签才分配
                路径=自身._命令解释器路径
                if 路径 is None:#没指定就用记住的或第一个
                    解释器列表=自身._终端调用.列出命令解释器(自身._会话标识,None)
                    上次=偏好工具.首选命令解释器()
                    for 候选解释器 in 解释器列表:
                        if 候选解释器['path']==上次:
                            路径=候选解释器['path']
                            break
                    if 路径 is None and len(解释器列表)>0:
                        路径=解释器列表[0]['path']
                if 自身._已停():#查壳期间停了
                    return
                if 路径 is not None:
                    偏好工具.记住命令解释器(路径)
                自身._创建(环境,路径)
            else:#列出的终端不见了
                raise 终端视图错误('missingTerminal')#不能悄悄换一个
        except BaseException as 错误:#失败写进状态，不向外抛
            自身._失败(错误)
        finally:#放开同一次刷新
            with 自身._锁:
                结算=自身._加载中
                自身._加载中=None
                自身._跑线程=None
            if 结算 is not None:
                结算.set()

    def _已停(自身)->bool:
        '寿命尽或正在关闭时不再推进分配'
        return (not 自身._已挂) or 自身._关闭中 is not None

    def _创建(自身,环境:dict,命令解释器路径:str|None=None):
        '用环境限额夹住初始尺寸。失败写进状态'
        自身._补丁({'phase':'creating','error':None,'issue':None})
        结算=结算工具.新建结算()
        with 自身._锁:
            自身._创建中=结算#关闭会等这一次
        try:
            #80 列、24 行是初始尺寸，再被环境限额夹住
            请求={'id':自身.标识,'cols':min(80,环境['maxCols']),'rows':min(24,环境['maxRows'])}
            if 命令解释器路径 is not None:
                请求['shellPath']=命令解释器路径
            信息=自身._终端调用.创建终端(自身._会话标识,请求,None)
            if 自身._已挂:
                自身._收养(信息)
        except BaseException as 错误:#失败可重试
            自身._失败(错误)
        finally:
            with 自身._锁:
                自身._创建中=None
            结算.set()

    def _收养(自身,信息:dict):
        '记下进程。有窗口保持时先等确认再连接'
        自身._补丁({'info':信息,'title':信息['title']})
        if 自身._保持 is None:
            if 自身._已挂 and 自身._关闭中 is None:
                自身.连接()
            return
        def 确认后连接():
            '保持确认后再附着。失败且还没停就发布'
            try:
                自身._保持(None)
                if 自身._已挂 and 自身._关闭中 is None:
                    自身.连接()
            except BaseException as 错误:
                if not 自身._已停():#还要给用户看
                    自身._失败(错误)
        线=线程(target=确认后连接,daemon=True)#不挡住收养
        线.start()

    def 连接(自身):
        '本进程打开一次输入通道并开始读帧。失败写进视图'
        快照=自身.读状态()
        信息=快照.get('info')
        if 信息 is None or not 自身._已挂 or 自身._关闭中 is not None:
            return
        with 自身._锁:#只开一条
            if 自身._附着 is not None:
                return
        try:
            句柄=自身._终端调用.附着终端(自身._会话标识,信息['id'],None)
        except BaseException as 错误:
            自身._失败(错误)
            return
        流=句柄.帧()#先给屏幕基线，再跟输出
        记录={
            '句柄':句柄,
            '排队':deque(),
            '待确认':{},#序号到输入字节
            '命令序号':0,
            '已确认序号':0,
            '未确认字节':0,#还没被确认的原始字节
            '已缓冲字节':0,#还在排队、同样没确认的字节
        }
        消费=线程(target=自身._消费,args=(流,),daemon=True)
        with 自身._锁:
            自身._流=流
            自身._附着=记录
            自身._消费线程=消费
        消费.start()

    def 接管输入(自身):
        '丢掉当前只读或坏掉的附着，重新附着以拿回输入'
        自身._拆除附着()
        自身.连接()

    def 确认(自身,修订:object):
        '界面解析完这一帧之后放开下一条'
        待=自身._待渲染
        if 待 is None or 待['revision']!=修订:#不是这一帧
            return
        待['完成'].set()
        自身._待渲染=None

    def 写入(自身,数据:str):
        '在原始 UTF-8 和缓冲预算内排队。断线后不重放'
        if len(数据)==0:
            return
        自身._送出(数据)

    def _送出(自身,数据:str):
        '在锁里检查预算并尽量发出。输入失败在锁外拆流'
        错误=None
        with 自身._锁:
            状态=自身.读状态()
            附着=自身._附着
            if not 状态.get('writable') or 状态.get('info') is None or 附着 is None:
                return
            环境=状态.get('environment', {})#还没读到限额时按 0
            字节=utf8字节数(数据)
            上限=环境.get('maxInputBytes', 0)
            if 附着['未确认字节']+字节>上限:
                错误=终端视图错误('inputFull')
            else:
                缓冲上限=环境.get('maxBufferedBytes', 0)
                if 附着['已缓冲字节']+字节>缓冲上限:
                    错误=终端视图错误('inputFull')
                else:
                    附着['排队'].append({'数据':数据,'字节':字节})
                    附着['未确认字节']+=字节
                    附着['已缓冲字节']+=字节
                    错误=自身._刷出已锁(附着)
        if 错误 is not None:
            自身._输入失败(错误)

    def _刷出已锁(自身,附着:dict)->object:
        '锁已持有。发出队首，直到不可写或发送失败'
        while 自身._附着 is 附着 and 自身.读状态().get('writable'):
            下一条=附着['排队'].popleft() if 附着['排队'] else None
            if 下一条 is None:
                return None
            try:
                附着['命令序号']+=1#先占等待位，确认可能立刻回来
                附着['待确认'][附着['命令序号']]=下一条['字节']
                附着['句柄'].写入(下一条['数据'])
            except BaseException as 错误:
                附着['待确认'].pop(附着['命令序号'],None)
                附着['命令序号']-=1
                附着['排队'].appendleft(下一条)
                return 错误#交给锁外
        return None

    def _输入失败(自身,错误:object):
        '输入失败后拆掉附着，进程还在'
        自身._失败(错误)
        自身._拆除附着()

    def 重命名(自身,标题:str):
        '改宿主显示名。成功后立刻反映到视图'
        if 标题.strip()==自身.读状态().get('title') or not 自身._已挂:#没变或已拆
            return
        try:
            自身._终端调用.修改标题(自身._会话标识,自身.标识,标题)
            当前=自身.读状态().get('info')
            补丁={'title':标题.strip()}
            if 当前 is not None:
                补丁['info']={**当前,'title':标题.strip()}
            自身._补丁(补丁)
        except BaseException as 错误:#失败留在视图
            自身._失败(错误)

    def 关闭(自身):
        '明确终止这个视图的进程。失败可以再试'
        with 自身._锁:
            进行中的关闭=自身._关闭中
        if 进行中的关闭 is not None:#已经有人在关，等同一次
            进行中的关闭.wait()
            if 进行中的关闭.错误 is not None:
                raise 进行中的关闭.错误
            return
        自身._补丁({'phase':'closing','writable':False,'error':None,'issue':None})
        自身._拆除附着()
        结算=结算工具.新建结算()
        with 自身._锁:
            if 自身._关闭中 is not None:#刚才有人开始了
                别人的关闭=自身._关闭中
            else:
                别人的关闭=None
                自身._关闭中=结算
        if 别人的关闭 is not None:
            别人的关闭.wait()
            if 别人的关闭.错误 is not None:
                raise 别人的关闭.错误
            return
        try:#即使创建被拒绝，也可能留下要关的分配
            创建=自身._创建中
            if 创建 is not None:#等它落定，成败都等
                创建.wait()
            自身._终端调用.关闭宿主终端(自身._会话标识,自身.标识)
            自身._拆除附着()
            自身._补丁({'phase':'closed','writable':False})
        except BaseException as 错误:#失败可重试
            with 自身._锁:
                自身._关闭中=None
            自身._失败(错误)
            结算.错误=错误#加入者看见同一失败
            结算.set()
            raise
        结算.set()

    def 释放(自身)->object:
        '卸下时停掉界面工作，不关宿主终端。失败返回，不抛'
        try:
            自身._已挂=False
            自身._拆除附着()
        except Exception:#拆流失败不抛
            return None
        return None

    def _拆除附着(自身):
        '停掉当前流。正在读这条流的线程不自己等自己'
        记录=自身._附着
        线程=自身._消费线程
        自身._流=None
        自身._附着=None
        自身._消费线程=None
        if 自身._待渲染 is not None:
            自身._待渲染['完成'].set()
            自身._待渲染=None
        if 记录 is not None:
            记录['句柄'].结束()#让帧生成器收尾
        if 线程 is not None and 线程 is not 当前线程():
            线程.join()

    def _消费(自身,流:object):
        '第一帧必须是快照。输出序号要连续。画面要等界面确认'
        序号=0
        有快照=False
        try:
            for 帧 in 流:
                if 自身._流 is not 流:
                    return
                if not isinstance(帧,dict) or 'type' not in 帧:#线协议：宿主附着帧
                    raise 终端输出非法('终端附着送来的不是一帧')
                类型=帧['type']
                if 类型=='snapshot':
                    if 有快照:#一代里不能再来屏幕
                        raise 终端输出非法('意外的终端画面快照')
                    有快照=True
                    序号=帧['sequence']
                    可写=帧['info']['state']=='running' and 帧['writable']
                    自身._补丁({'info':帧['info'],'title':帧['info']['title'],'phase':'connected','writable':可写})
                    自身._等待画面(帧)
                    continue
                if not 有快照:
                    raise 终端输出非法('终端输出缺少画面快照')
                if 类型=='output':
                    if 帧['sequence']!=序号+1:#有缺口
                        raise 终端输出非法('终端输出序号有缺口')
                    序号=帧['sequence']
                    自身._等待画面(帧)
                    continue
                if 类型=='ack':
                    自身._确认输入(帧)
                    continue
                if 类型=='state':
                    可写=帧['info']['state']=='running' and 帧['writable']
                    自身._补丁({'info':帧['info'],'title':帧['info']['title'],'phase':'connected','writable':可写})
                    continue
                raise 终端输出非法('终端附着送来了未知帧')
        except BaseException as 错误:
            if 自身._流 is 流:
                信息=自身.读状态().get('info')
                if 信息 is not None and 信息['state']=='exited':#已经退出就当成关闭
                    自身._补丁({'phase':'closed','writable':False})
                else:
                    自身._失败(错误)
                    自身._拆除附着()#放开旧流，允许重新连接

    def _确认输入(自身,帧:dict):
        '按顺序减掉已确认的输入，再继续发'
        错误=None
        with 自身._锁:
            附着=自身._附着
            if 附着 is None:
                错误=终端输出非法('终端确认没有对应的附着')
            else:
                待定=附着['待确认'].get(帧['sequence'])
                if 帧['sequence']!=附着['已确认序号']+1 or 待定 is None:#乱序
                    错误=终端输出非法('终端输入确认顺序不对')
                else:
                    附着['已确认序号']=帧['sequence']
                    附着['未确认字节']-=待定
                    附着['已缓冲字节']-=待定
                    附着['待确认'].pop(帧['sequence'],None)
                    if 帧.get('refusal') is not None:#控制被拒绝就变成只读
                        自身._补丁({'writable':False})
                    错误=自身._刷出已锁(附着)
        if 错误 is not None:
            if isinstance(错误,终端输出非法):
                raise 错误#线协议失败交给消费循环
            自身._输入失败(错误)

    def _等待画面(自身,帧:dict):
        '把这一帧交给界面，等它确认'
        自身._修订+=1
        修订=自身._修订
        完成=事件()
        自身._待渲染={'revision':修订,'完成':完成}
        自身._补丁({'render':{'revision':修订,'frame':帧}})
        完成.wait()

    def _补丁(自身,补丁:dict):
        '寿命尽则忽略。一次替换整个快照'
        if not 自身._已挂:
            return
        当前=dict(自身.读状态())
        当前.update(补丁)
        自身.快照=当前
        自身._上下文.广播(终端状态变了)

    def _失败(自身,错误:object):
        '失败标成产品键。控制器错误带终端域的码与产品键'
        拒绝=终端控制器错误工具.取终端控制器错误(错误)
        问题=None
        if isinstance(拒绝,终端视图错误):#视图失败沿用原来的产品键
            问题=拒绝.问题
        elif isinstance(拒绝,终端上限错误):#名额
            问题='terminalLimit'
        elif isinstance(拒绝,终端不可用):#没有了
            问题='missingTerminal'
        阶段='failed'
        说明=str(错误)
        自身._补丁({'phase':阶段,'writable':False,'issue':问题,'error':说明})

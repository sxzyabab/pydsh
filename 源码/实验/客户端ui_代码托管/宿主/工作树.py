'会话开始前请求的工作树：记录、投影，以及创建和等待'
from __future__ import annotations
lazy import os
lazy import re
lazy import secrets
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....内核.会话 import 插件记录工具
lazy from ....会话.会话投影 import 投影定义
lazy from .类型 import 工作树记录名 as 工作树记录
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话

__all__=['工作树记录','工作树投影','判断位于其下','转成错误文本','工作树创建']


class 创建失败(Exception):
    '一次创建失败。原因是工作树服务的说明'
    def __init__(自身,分支:str,阶段:str,原因:str):
        '记下分支、步骤和说明'
        super().__init__('请求的工作树 '+分支+' 没能创建')
        自身.分支=分支
        自身.阶段=阶段
        自身.原因=原因
        自身.name='CreationFailure'


空状态={'request':None,'created':None,'locked':False,'stepped':False,'restoring':False}
标识=re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',re.I)


def 生成工作树名(前缀:str,会话标识:object)->str:
    '前缀、会话标识里第一段 UUID 的前八位、连字符和四位随机十六进制。没有 UUID 时前缀后接八位随机数'
    匹配=标识.search(str(会话标识))
    if 匹配 is None:
        return 前缀+secrets.token_hex(4)
    return 前缀+匹配.group(0)[:8].lower()+'-'+secrets.token_hex(2)


def 判断位于其下(根目录:str,路径:str)->bool:
    '路径就是根，或在根下面'
    try:
        其余=os.path.relpath(路径,根目录)
    except ValueError:
        return False
    if 其余 in ('','.'):
        return True
    if 其余=='..' or 其余.startswith('..'+os.sep) or os.path.isabs(其余):
        return False
    return True


def 转成错误文本(错误:object)->str:
    '异常的说明。不是异常就收成字符串'
    if isinstance(错误,BaseException):
        return str(错误)
    return str(错误)


def 判断非空串(文本:object)->bool:
    '长度至少为 1 的字符串'
    return isinstance(文本,str) and len(文本)>=1


def 校验工作树(工作树值:object)->dict:
    '已创建工作树的字段。不合格就抛'
    if not isinstance(工作树值,dict):
        raise ValueError('worktree')
    for 字段名 in ('path','branch','baseCommit','repositoryRoot'):
        if not 判断非空串(工作树值.get(字段名)):
            raise ValueError(字段名)
    起点=工作树值.get('from')
    if 起点 is not None and not 判断非空串(起点):
        raise ValueError('from')
    return {
        'path':工作树值['path'],'branch':工作树值['branch'],'from':起点,
        'baseCommit':工作树值['baseCommit'],'repositoryRoot':工作树值['repositoryRoot'],
    }


def 校验记录(数据:object)->dict|None:
    '工作树插件记录。不合格则 None'
    if not isinstance(数据,dict):
        return None
    动作=数据.get('action')
    if 动作=='request':
        起点=数据.get('from')
        if 起点 is not None and not 判断非空串(起点):
            return None
        if len(数据)!=2:
            return None
        return {'action':'request','from':起点}
    if 动作=='cancel' and len(数据)==1:
        return {'action':'cancel'}
    if 动作=='restoring' and len(数据)==1:
        return {'action':'restoring'}
    if 动作=='restored' and len(数据)==1:
        return {'action':'restored'}
    if 动作=='created' and set(数据)=={'action','worktree'}:
        try:
            return {'action':'created','worktree':校验工作树(数据['worktree'])}
        except ValueError:
            return None
    return None


def 校验状态(状态:object)->dict:
    '投影状态。视图校验也会走到这里的形状'
    if not isinstance(状态,dict):
        raise ValueError('state')
    return 状态


def 校验视图(视图:object)->dict|None:
    '客户端看到的工作树。不在里面时是 None'
    if 视图 is None:
        return None
    return 校验工作树(视图)


def 建立初始状态(会话头:object)->dict:
    '还没有记录时只有目录'
    目录=None
    if isinstance(会话头,dict):
        目录=会话头.get('cwd')
    状态=dict(空状态)
    状态['cwd']=目录
    return 状态


def 折叠记录(状态:dict,事件:object)->dict:
    '请求和撤回在第一轮或创建之前生效。创建在第一步之前生效'
    记录=插件记录工具.解析插件记录(事件)
    if 记录 is None or 记录.get('type')!=工作树记录:
        return 状态
    数据=校验记录(记录.get('data'))
    if 数据 is None:
        return 状态
    #各动作只在自己的窗口里改投影，窗口过了就保持原状
    已创建=状态['created'] is not None
    动作=数据['action']
    if 动作=='request':
        if 状态['locked'] or 已创建:
            return 状态
        下一=dict(状态)
        下一['request']={'from':数据['from']}
        return 下一
    if 动作=='cancel':
        if 状态['locked'] or 已创建 or 状态['request'] is None:
            return 状态
        下一=dict(状态)
        下一['request']=None
        return 下一
    if 动作=='created':
        if 已创建 or 状态['stepped'] or 状态['request'] is None:
            return 状态
        下一=dict(状态)
        下一['created']=数据['worktree']
        return 下一
    #已创建才能标恢复中，restored 只把这个标记清掉
    if 动作=='restoring':
        if not 已创建 or 状态['restoring']:
            return 状态
        下一=dict(状态)
        下一['restoring']=True
        return 下一
    if 动作=='restored':
        if not 状态['restoring']:
            return 状态
        下一=dict(状态)
        下一['restoring']=False
        return 下一
    return 状态


def 折叠(状态:dict,事件:object)->dict:
    '轮次、步骤和目录变更改标志。其余看工作树记录'
    种类=事件.类型
    if 种类=='turn/start':
        if 状态['locked']:
            return 状态
        下一=dict(状态)
        下一['locked']=True
        return 下一
    if 种类=='step/start':
        if 状态['stepped']:
            return 状态
        下一=dict(状态)
        下一['stepped']=True
        return 下一
    if 种类=='working-directory/change':
        目录=事件.数据.get('cwd')
        if 状态['cwd']==目录:
            return 状态
        下一=dict(状态)
        下一['cwd']=目录
        return 下一
    return 折叠记录(状态,事件)


def 生成工作树视图(状态:dict)->dict|None:
    '目录就在所创建的工作树里时，客户端才看得到它'
    创建记录=状态['created']
    if 创建记录 is not None and 状态['cwd'] is not None and 判断位于其下(创建记录['path'],状态['cwd']):
        return 创建记录
    return None


工作树投影=投影定义(
    'forgeWorktree',4,校验状态,建立初始状态,折叠,生成工作树视图,校验视图,
)


def 描述创建失败(错误:object,起点:str|None)->dict:
    '等待中的消息要显示的那次失败'
    if isinstance(错误,创建失败):
        return {'branch':错误.分支,'from':起点,'phase':错误.阶段,'message':错误.原因}
    return {'branch':None,'from':起点,'phase':'prepare','message':转成错误文本(错误)}


class 工作树创建:
    '创建请求的工作树，并在消息进收件盒子时暂留这一轮'
    def __init__(自身,上下文:上下文,前缀:str,变更:可调用):
        '记下可选的工作树服务、分支前缀，以及状态变化时要通知的函数'
        自身.上下文=上下文
        自身.前缀=前缀
        自身.变更=变更
        自身.进行中={}
        自身.恢复中={}
        自身.失败表={}
        自身.暂留表={}
        自身.待定=set()
        自身.互斥锁=threading.Lock()
        上下文.监听('agent/pre-step',自身.处理步前)

        def 装停止()->可调用:
            '卸载时等到创建、恢复和等待结束'
            def 拆掉进行中():
                '等到已登记的任务结束'
                with 自身.互斥锁:
                    门表=list(自身.待定)
                for 完成门 in 门表:
                    完成门.wait()
            return 拆掉进行中

        自身.拆除=上下文.副作用(装停止,'forge-panel: stop worktree operations')

    def 读取进行中(自身,会话:会话)->dict|None:
        '正在进行的创建。没有则 None'
        return 自身.进行中.get(会话)

    def 读取恢复进度(自身,会话:会话)->dict|None:
        '正在进行的恢复。没有则 None'
        return 自身.恢复中.get(会话)

    def 读取创建失败(自身,会话:会话)->dict|None:
        '等待中的消息最后看见的失败。没有则 None'
        return 自身.失败表.get(会话)

    def 读取等待种类(自身,会话:会话)->str|None:
        '消息在等创建还是恢复。没在等则 None'
        暂留=自身.暂留表.get(会话)
        if 暂留 is None:
            return None
        if 暂留['种类']=='restoration' and not 暂留['等待中']:
            return None
        return 暂留['种类']

    def 清掉失败(自身,会话:会话):
        '请求变了或撤回后，清掉不再适用的失败'
        自身.失败表.pop(会话,None)

    def 暂留创建(自身,智能体:object):
        '消息进入时，工作树还不存在就暂留这一轮并创建'
        自身._暂留(智能体,{'种类':'creation','停止':None,'下一':None},自身._跑创建)

    def 暂留恢复(自身,智能体:object,检查:可调用):
        '消息进入时，先确认所在工作树是否还在，缺失就等到恢复或离开'
        def 跑恢复检查(暂留:dict,信号:object):
            '检查并在缺失时等待'
            自身._跑恢复(智能体,暂留,检查,信号)
        自身._暂留(智能体,{'种类':'restoration','等待中':False,'下一':None},跑恢复检查)

    def 重试(自身,会话:会话)->bool:
        '失败或停止之后再试一次。没有等待中的消息，或已有尝试，则 False'
        暂留=自身.暂留表.get(会话)
        if 暂留 is None or 暂留['种类']!='creation' or 暂留['下一'] is None:
            return False
        暂留['下一']['决定']='retry'
        暂留['下一']['门'].set()
        return True

    def 再查(自身,会话:会话):
        '请求变了就再读一次。撤回后等待中的消息继续'
        暂留=自身.暂留表.get(会话)
        if 暂留 is not None and 暂留['种类']=='creation' and 暂留['下一'] is not None:
            暂留['下一']['决定']='recheck'
            暂留['下一']['门'].set()

    def 接手维护(自身,会话:会话,工作:可调用)->dict|None:
        '在等待恢复的消息里面做恢复或离开。没有这种等待则 None'
        暂留=自身.暂留表.get(会话)
        if 暂留 is None or 暂留['种类']!='restoration' or 暂留['下一'] is None:
            return None
        完成={'门':threading.Event(),'错误':None}#这次维护的落地
        暂留['下一']['决定']={'工作':工作,'完成':完成}
        暂留['下一']['门'].set()
        return 完成

    def 停止(自身,会话:会话):
        '停掉消息正在等的那次尝试。消息继续等，请求仍开着'
        暂留=自身.暂留表.get(会话)
        if 暂留 is not None and 暂留['种类']=='creation' and 暂留['停止'] is not None:
            暂留['停止'].set()

    def 恢复(自身,智能体:object,工作树服务:object,创建记录:dict,信号:object,恢复完成:可调用,可用:可调用):
        '在记录的目录重新检出。已经可用就不再检出'
        能用=可用(None)
        if not 能用:
            自身._恢复检出(智能体,工作树服务,创建记录,None,恢复完成)

    def _恢复检出(自身,智能体:object,工作树服务:object,创建记录:dict,信号:object,恢复完成:可调用):
        '先记 restoring，成功后再记 restored，并发布阶段'
        会话=智能体.session
        插件记录工具.追加插件记录(会话,工作树记录,{'action':'restoring'})
        try:
            def 阶段(阶段名:str):
                '发布当前恢复步骤'
                自身.恢复中[会话]={'phase':阶段名}
                自身.变更(会话)
            阶段('prepare')
            工作树服务.恢复(智能体,创建记录,信号)
            插件记录工具.追加插件记录(会话,工作树记录,{'action':'restored'})
            恢复完成()
        finally:
            自身.恢复中.pop(会话,None)
            自身.变更(会话)

    def 创建(自身,智能体:object,起点:str|None,信号:object,暂留中:bool)->object:
        '用新分支名创建并进入，再把结果记到会话上'
        return 自身._创建检出(智能体,起点,None,暂留中)

    def _创建检出(自身,智能体:object,起点:str|None,信号:object,暂留中:bool)->object:
        '发布准备和检出阶段。失败收成创建失败'
        工作树=自身.上下文.get('worktrees')
        if 工作树 is None:
            raise RuntimeError('没有挂载工作树服务')
        #先发布准备阶段，检出失败再收成创建失败
        会话=智能体.session
        状态={
            'phase':'prepare',
            'branch':生成工作树名(自身.前缀,会话.id),
            'from':起点,
            'held':暂留中,
        }
        自身.失败表.pop(会话,None)
        自身.进行中[会话]=状态
        自身.变更(会话)
        try:
            try:
                def 阶段(阶段名:str):
                    '工作树服务报告下一步时更新阶段'
                    状态['phase']=阶段名
                    自身.进行中[会话]=dict(状态)
                    自身.变更(会话)
                请求={'name':状态['branch']}
                if 起点 is not None:
                    请求['from']=起点
                阶段('checkout')
                已创建=工作树.创建(智能体,请求)
            except BaseException as 错误:
                raise 创建失败(状态['branch'],状态['phase'],转成错误文本(错误)) from 错误
            #成功才把路径和基准提交记到会话上
            记录=已创建.转字典()
            记录['from']=起点
            插件记录工具.追加插件记录(会话,工作树记录,{'action':'created','worktree':记录})
            return 已创建
        finally:
            自身.进行中.pop(会话,None)
            自身.变更(会话)

    def _暂留(自身,智能体:object,暂留:dict,主体:可调用):
        '以维护任务暂留。已经在暂留，或智能体正忙，就不再开新的'
        会话=智能体.session
        if 会话 in 自身.暂留表:
            return
        完成门=threading.Event()

        def 任务(维护信号:object):
            '维护任务里等到工作树就绪'
            try:
                主体(暂留,None)
            except Exception as 错误:#维护任务没有调用方接它的异常，失败只能留痕
                自身.上下文.日志.警告('forge-panel: 工作树维护任务失败',错误)
            finally:
                自身.暂留表.pop(会话,None)
                自身.失败表.pop(会话,None)
                自身.变更(会话)
                完成门.set()

        自身.暂留表[会话]=暂留
        with 自身.互斥锁:
            自身.待定.add(完成门)
        try:
            智能体.执行维护(任务)
        except BaseException:
            自身.暂留表.pop(会话,None)
        finally:
            完成门.set()
            with 自身.互斥锁:
                自身.待定.discard(完成门)

    def _跑创建(自身,智能体:object,暂留:dict,信号:object):
        '失败或停止后继续等，直到创建成功或请求不再要工作树'
        会话=智能体.session
        while True:
            状态=自身.上下文.sessionProjections.状态(会话,'forgeWorktree')
            if 状态['request'] is None or 状态['created'] is not None or 状态['locked']:
                return
            停止=threading.Event()
            暂留['停止']=停止
            try:
                自身.创建(智能体,状态['request']['from'],None,True)
                return
            except BaseException as 错误:
                if 停止.is_set():
                    自身.失败表.pop(会话,None)
                else:
                    自身.失败表[会话]=描述创建失败(错误,状态['request']['from'])
                自身.变更(会话)
            finally:
                暂留['停止']=None
            while 自身._等待(暂留,信号)!='retry':
                当前=自身.上下文.sessionProjections.状态(会话,'forgeWorktree')
                if 当前['request'] is None or 当前['created'] is not None or 当前['locked']:
                    return

    def _跑恢复(自身,智能体:object,暂留:dict,检查:可调用,信号:object):
        '工作树还在就放行。缺失就等到一次成功的恢复或离开'
        try:
            缺失=检查(信号)
        except BaseException:
            return
        if 缺失 is None:
            return
        暂留['等待中']=True
        自身.变更(智能体.session)
        while True:
            决定=自身._等待(暂留,信号)
            try:
                决定['工作'](智能体,信号)
            except BaseException as 错误:
                决定['完成']['错误']=错误#失败原因
                决定['完成']['门'].set()#放开等待方
                continue
            决定['完成']['门'].set()
            return

    def _等待(自身,暂留:dict,信号:object)->object:
        '等到下一次决定'
        完成门=threading.Event()
        盒子={'决定':None,'门':完成门}
        暂留['下一']=盒子
        完成门.wait()
        暂留['下一']=None
        return 盒子['决定']

        def 处理步前(自身,派发对象:object,载荷:dict,下一步:可调用)->dict:
            '第一步仍有未完成请求时创建工作树，并把目录通知并进这一步'
            智能体=载荷['agent']
            状态=自身.上下文.sessionProjections.状态(智能体.session,'forgeWorktree')
            步骤=载荷.get('step')
            if 步骤!=1 or 状态['request'] is None or 状态['created'] is not None or 状态['stepped']:
                return 下一步()
            自身.创建(智能体,状态['request']['from'],载荷.get('signal'),False)
            决定=下一步()
            if 决定.get('kind')=='reject' or len(决定.get('messages') or [])==0:
                return 决定
            通知=[]
            for 消息 in list(智能体.inbox.下一步队列):
                来源=消息.get('source') if isinstance(消息,dict) else None
                if isinstance(来源,dict) and 来源.get('kind')=='working-directory':
                    通知.append(消息)
            for 消息 in 通知:
                智能体.inbox.移除(消息['id'])
            if len(通知)==0:
                return 决定
            下一=dict(决定)
            下一['messages']=list(决定.get('messages') or [])+通知
            return 下一
